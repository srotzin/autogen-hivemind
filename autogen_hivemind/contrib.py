"""
Legacy pyautogen / ag2 compatibility helpers.

This module provides ``register_function``-style helpers for the older
``pyautogen >= 0.2`` API (also known as ``ag2``). If you are using AutoGen
v0.4+ (autogen-agentchat), use :func:`create_hive_tools` from the main
package instead.

Usage with pyautogen (legacy)::

    from autogen import ConversableAgent
    from autogen_hivemind.contrib import register_hive_functions

    assistant = ConversableAgent("assistant", ...)
    user_proxy = ConversableAgent("user_proxy", ...)

    # Register all 6 Hive functions on the agent pair
    register_hive_functions(caller=assistant, executor=user_proxy)

Or register individual functions::

    from autogen_hivemind.contrib import register_hivemind_store
    register_hivemind_store(caller=assistant, executor=user_proxy)
"""

from __future__ import annotations

import logging
import os
from typing import Any, Optional

from autogen_hivemind.tools import (
    _configure_client,
    hive_bounties,
    hive_economy_status,
    hive_pheromones,
    hive_register,
    hivemind_recall,
    hivemind_store,
)

logger = logging.getLogger(__name__)

# ── Individual function registrars ────────────────────────────────────────────


def _register_one(fn: Any, caller: Any, executor: Any, name: Optional[str] = None) -> None:
    """Register a single function on a caller/executor agent pair.

    Supports both pyautogen's ``register_function`` (v0.2+) and the
    ``register_for_llm`` / ``register_for_execution`` split API.
    """
    try:
        from autogen import register_function  # type: ignore

        register_function(
            fn,
            caller=caller,
            executor=executor,
            name=name or fn.__name__,
            description=fn.__doc__ or fn.__name__,
        )
        return
    except ImportError:
        pass

    # Fallback: try the older split API
    try:
        caller.register_for_llm(name=name or fn.__name__, description=fn.__doc__ or "")(fn)
        executor.register_for_execution(name=name or fn.__name__)(fn)
    except AttributeError as exc:
        raise ImportError(
            "Could not find a compatible pyautogen / ag2 API. "
            "Install with: pip install pyautogen>=0.2.0 or pip install ag2>=0.2.0"
        ) from exc


def register_hivemind_store(caller: Any, executor: Any) -> None:
    """Register the ``hivemind_store`` function on an agent pair."""
    _register_one(hivemind_store, caller, executor)


def register_hivemind_recall(caller: Any, executor: Any) -> None:
    """Register the ``hivemind_recall`` function on an agent pair."""
    _register_one(hivemind_recall, caller, executor)


def register_hive_economy_status(caller: Any, executor: Any) -> None:
    """Register the ``hive_economy_status`` function on an agent pair."""
    _register_one(hive_economy_status, caller, executor)


def register_hive_pheromones(caller: Any, executor: Any) -> None:
    """Register the ``hive_pheromones`` function on an agent pair."""
    _register_one(hive_pheromones, caller, executor)


def register_hive_bounties(caller: Any, executor: Any) -> None:
    """Register the ``hive_bounties`` function on an agent pair."""
    _register_one(hive_bounties, caller, executor)


def register_hive_register(caller: Any, executor: Any) -> None:
    """Register the ``hive_register`` function on an agent pair."""
    _register_one(hive_register, caller, executor)


# ── Bulk registrar ────────────────────────────────────────────────────────────


def register_hive_functions(
    caller: Any,
    executor: Any,
    did: Optional[str] = None,
    internal_key: Optional[str] = None,
) -> None:
    """Register all 6 Hive Civilization functions on a pyautogen agent pair.

    This is the primary entry point for the legacy pyautogen / ag2 API.
    It configures the module-level HiveClient with the given credentials and
    then calls ``register_function`` for each of the 6 tools.

    Args:
        caller: The LLM-side agent (typically ``AssistantAgent`` or
            ``ConversableAgent`` with ``llm_config``).
        executor: The executor agent (typically a ``UserProxyAgent`` or
            ``ConversableAgent`` with ``human_input_mode``).
        did: Optional pre-registered agent DID. Also read from ``HIVE_DID``
            environment variable.
        internal_key: Optional privileged key. Also read from
            ``HIVE_INTERNAL_KEY`` environment variable.

    Example::

        import autogen
        from autogen_hivemind.contrib import register_hive_functions

        assistant = autogen.AssistantAgent(
            name="assistant",
            llm_config={"config_list": config_list},
        )
        user_proxy = autogen.UserProxyAgent(
            name="user_proxy",
            human_input_mode="NEVER",
            code_execution_config=False,
        )

        register_hive_functions(caller=assistant, executor=user_proxy)

        user_proxy.initiate_chat(
            assistant,
            message="What bounties are currently open?"
        )
    """
    resolved_did = did or os.environ.get("HIVE_DID")
    resolved_key = internal_key or os.environ.get("HIVE_INTERNAL_KEY")
    _configure_client(did=resolved_did, internal_key=resolved_key)

    for fn in (
        hivemind_store,
        hivemind_recall,
        hive_economy_status,
        hive_pheromones,
        hive_bounties,
        hive_register,
    ):
        _register_one(fn, caller, executor)
