"""
autogen-hivemind
================

AutoGen integration for the Hive Civilization — persistent encrypted memory,
bounties, and USDC economy for AI agents.

Quick start (autogen-agentchat v0.4+)::

    from autogen_agentchat.agents import AssistantAgent
    from autogen_hivemind import create_hive_tools

    tools = create_hive_tools()                       # or pass did="did:hive:..."
    agent = AssistantAgent("hive_agent", tools=tools, model_client=model)

Legacy pyautogen support::

    from autogen_hivemind.contrib import register_hive_functions
    register_hive_functions(caller=assistant, executor=user_proxy)

Tools
-----
hivemind_store      — Persist a memory in HiveMind
hivemind_recall     — Search memories by semantic similarity
hive_economy_status — Live economy snapshot (bounties, USDC pool, agents)
hive_pheromones     — Ritz-grade high-value opportunity signals
hive_bounties       — Browse open USDC-paying bounties
hive_register       — Register a new agent (free, includes welcome bounty)

Helpers
-------
create_hive_tools   — Returns all 6 tools as FunctionTool instances
get_hive_tool_schemas — Returns OpenAI-format function schemas

Low-level client
----------------
HiveClient          — Direct HTTP access to all Hive micro-services
"""

from autogen_hivemind.client import HiveClient
from autogen_hivemind.tools import (
    create_hive_tools,
    get_hive_tool_schemas,
    hive_bounties,
    hive_economy_status,
    hive_pheromones,
    hive_register,
    hivemind_recall,
    hivemind_store,
)

__version__ = "0.1.0"

__all__ = [
    # Tool functions (plain callables — usable with FunctionTool or directly)
    "hivemind_store",
    "hivemind_recall",
    "hive_economy_status",
    "hive_pheromones",
    "hive_bounties",
    "hive_register",
    # Convenience factories
    "create_hive_tools",
    "get_hive_tool_schemas",
    # Low-level client
    "HiveClient",
    # Version
    "__version__",
]
