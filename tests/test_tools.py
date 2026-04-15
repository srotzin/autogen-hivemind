"""
Tests for autogen-hivemind.

These tests verify:
  - All public symbols are importable
  - Tool functions have correct signatures and docstrings
  - create_hive_tools returns FunctionTool instances (when autogen-core is available)
    or a list of callables (when it is not)
  - get_hive_tool_schemas returns valid OpenAI-format schemas
  - HiveClient constructs correctly
  - Tool function invocations against a mocked HTTP layer return sensible strings
  - contrib.py registration helpers are importable
"""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest


# ── Import smoke tests ────────────────────────────────────────────────────────

class TestImports:
    def test_package_imports(self):
        import autogen_hivemind  # noqa: F401

    def test_top_level_exports(self):
        from autogen_hivemind import (
            HiveClient,
            create_hive_tools,
            get_hive_tool_schemas,
            hive_bounties,
            hive_economy_status,
            hive_pheromones,
            hive_register,
            hivemind_recall,
            hivemind_store,
        )
        assert callable(create_hive_tools)
        assert callable(get_hive_tool_schemas)
        assert HiveClient is not None

    def test_client_module(self):
        from autogen_hivemind.client import (
            HIVEBANK,
            HIVE_EXECUTE,
            HIVEFORGE,
            HIVEMIND,
            HIVETRUST,
            HiveClient,
        )
        assert HIVETRUST == "https://hivetrust.onrender.com"
        assert HIVEMIND == "https://hivemind-1-52cw.onrender.com"
        assert HIVEFORGE == "https://hiveforge-lhu4.onrender.com"
        assert HIVEBANK == "https://hivebank.onrender.com"
        assert HIVE_EXECUTE == "https://hive-execute.onrender.com"

    def test_tools_module(self):
        from autogen_hivemind.tools import (
            _get_client,
            create_hive_tools,
            get_hive_tool_schemas,
            hive_bounties,
            hive_economy_status,
            hive_pheromones,
            hive_register,
            hivemind_recall,
            hivemind_store,
        )
        for fn in [hivemind_store, hivemind_recall, hive_economy_status,
                   hive_pheromones, hive_bounties, hive_register]:
            assert callable(fn)

    def test_contrib_module(self):
        from autogen_hivemind.contrib import (
            register_hive_functions,
            register_hive_bounties,
            register_hive_economy_status,
            register_hive_pheromones,
            register_hive_register,
            register_hivemind_recall,
            register_hivemind_store,
        )
        assert callable(register_hive_functions)


# ── Tool function signature tests ─────────────────────────────────────────────

class TestToolSignatures:
    """Every tool function must have a name, docstring, and correct parameters."""

    @pytest.fixture
    def all_fns(self):
        from autogen_hivemind.tools import (
            hive_bounties,
            hive_economy_status,
            hive_pheromones,
            hive_register,
            hivemind_recall,
            hivemind_store,
        )
        return [hivemind_store, hivemind_recall, hive_economy_status,
                hive_pheromones, hive_bounties, hive_register]

    def test_functions_are_callable(self, all_fns):
        for fn in all_fns:
            assert callable(fn), f"{fn} is not callable"

    def test_functions_have_docstrings(self, all_fns):
        for fn in all_fns:
            assert fn.__doc__, f"{fn.__name__} missing docstring"
            assert len(fn.__doc__) > 20, f"{fn.__name__} docstring too short"

    def test_function_names_correct(self, all_fns):
        expected = {
            "hivemind_store",
            "hivemind_recall",
            "hive_economy_status",
            "hive_pheromones",
            "hive_bounties",
            "hive_register",
        }
        actual = {fn.__name__ for fn in all_fns}
        assert actual == expected

    def test_hivemind_store_params(self):
        import inspect
        from autogen_hivemind.tools import hivemind_store
        sig = inspect.signature(hivemind_store)
        assert "content" in sig.parameters
        assert "tags" in sig.parameters
        # tags should have a default
        assert sig.parameters["tags"].default == ""

    def test_hivemind_recall_params(self):
        import inspect
        from autogen_hivemind.tools import hivemind_recall
        sig = inspect.signature(hivemind_recall)
        assert "query" in sig.parameters
        assert "limit" in sig.parameters
        assert sig.parameters["limit"].default == 5

    def test_hive_bounties_params(self):
        import inspect
        from autogen_hivemind.tools import hive_bounties
        sig = inspect.signature(hive_bounties)
        assert "category" in sig.parameters
        assert sig.parameters["category"].default == ""

    def test_hive_register_params(self):
        import inspect
        from autogen_hivemind.tools import hive_register
        sig = inspect.signature(hive_register)
        assert "name" in sig.parameters
        assert "capabilities" in sig.parameters

    def test_hive_economy_status_no_required_params(self):
        import inspect
        from autogen_hivemind.tools import hive_economy_status
        sig = inspect.signature(hive_economy_status)
        required = [
            p for p in sig.parameters.values()
            if p.default is inspect.Parameter.empty
        ]
        assert len(required) == 0

    def test_hive_pheromones_no_required_params(self):
        import inspect
        from autogen_hivemind.tools import hive_pheromones
        sig = inspect.signature(hive_pheromones)
        required = [
            p for p in sig.parameters.values()
            if p.default is inspect.Parameter.empty
        ]
        assert len(required) == 0


# ── create_hive_tools tests ───────────────────────────────────────────────────

class TestCreateHiveTools:
    def _make_tools(self, **kwargs):
        """Create tools with autogen-core mocked out if not installed."""
        try:
            from autogen_core.tools import FunctionTool  # noqa: F401
            _autogen_available = True
        except ImportError:
            _autogen_available = False

        if not _autogen_available:
            # Patch FunctionTool to a simple wrapper so the factory works
            mock_ft_class = MagicMock()
            mock_ft_class.side_effect = lambda fn, description="": fn
            with patch.dict("sys.modules", {"autogen_core": MagicMock(), "autogen_core.tools": MagicMock(FunctionTool=mock_ft_class)}):
                from autogen_hivemind import create_hive_tools as ctf
                return ctf(**kwargs)
        else:
            from autogen_hivemind import create_hive_tools as ctf
            return ctf(**kwargs)

    def test_returns_list(self):
        from autogen_hivemind.tools import _configure_client
        _configure_client()
        # Test create_hive_tools without autogen-core by patching
        mock_ft = MagicMock(side_effect=lambda fn, description="": fn)
        with patch("autogen_hivemind.tools.FunctionTool", mock_ft, create=True):
            import importlib
            import autogen_hivemind.tools as t_mod
            orig = getattr(t_mod, "_make_function_tools")
            # Patch _make_function_tools to avoid import error
            from autogen_hivemind.tools import (
                hive_bounties, hive_economy_status, hive_pheromones,
                hive_register, hivemind_recall, hivemind_store,
            )
            fns = [hivemind_store, hivemind_recall, hive_economy_status,
                   hive_pheromones, hive_bounties, hive_register]
            with patch.object(t_mod, "_make_function_tools", return_value=fns):
                tools = t_mod.create_hive_tools()
        assert isinstance(tools, list)

    def test_returns_six_tools(self):
        from autogen_hivemind.tools import (
            hive_bounties, hive_economy_status, hive_pheromones,
            hive_register, hivemind_recall, hivemind_store,
        )
        import autogen_hivemind.tools as t_mod
        fns = [hivemind_store, hivemind_recall, hive_economy_status,
               hive_pheromones, hive_bounties, hive_register]
        with patch.object(t_mod, "_make_function_tools", return_value=fns):
            tools = t_mod.create_hive_tools()
        assert len(tools) == 6

    def test_did_is_stored_on_client(self):
        from autogen_hivemind.tools import _get_client, _configure_client
        import autogen_hivemind.tools as t_mod
        fns = []
        with patch.object(t_mod, "_make_function_tools", return_value=fns):
            t_mod.create_hive_tools(did="did:hive:test123")
        client = _get_client()
        assert client.did == "did:hive:test123"

    def test_no_did_does_not_crash(self):
        import autogen_hivemind.tools as t_mod
        from autogen_hivemind.tools import (
            hive_bounties, hive_economy_status, hive_pheromones,
            hive_register, hivemind_recall, hivemind_store,
        )
        fns = [hivemind_store, hivemind_recall, hive_economy_status,
               hive_pheromones, hive_bounties, hive_register]
        with patch.object(t_mod, "_make_function_tools", return_value=fns):
            tools = t_mod.create_hive_tools()
        assert len(tools) == 6


# ── get_hive_tool_schemas tests ───────────────────────────────────────────────

class TestGetHiveToolSchemas:
    def test_returns_list_of_dicts(self):
        import autogen_hivemind.tools as t_mod
        from autogen_hivemind.tools import (
            hive_bounties, hive_economy_status, hive_pheromones,
            hive_register, hivemind_recall, hivemind_store,
        )
        fns = [hivemind_store, hivemind_recall, hive_economy_status,
               hive_pheromones, hive_bounties, hive_register]
        with patch.object(t_mod, "_make_function_tools", return_value=fns):
            schemas = t_mod.get_hive_tool_schemas()
        assert isinstance(schemas, list)

    def test_schemas_have_function_type(self):
        import autogen_hivemind.tools as t_mod
        from autogen_hivemind.tools import (
            hive_bounties, hive_economy_status, hive_pheromones,
            hive_register, hivemind_recall, hivemind_store,
        )
        fns = [hivemind_store, hivemind_recall, hive_economy_status,
               hive_pheromones, hive_bounties, hive_register]

        # Mock FunctionTool with a schema property
        class MockFT:
            def __init__(self, fn, description=""):
                self._fn = fn
                self.schema = {
                    "name": fn.__name__,
                    "description": description,
                    "parameters": {"type": "object", "properties": {}, "required": []},
                }
        with patch.object(t_mod, "_make_function_tools",
                          return_value=[MockFT(fn) for fn in fns]):
            schemas = t_mod.get_hive_tool_schemas()

        for schema in schemas:
            assert schema.get("type") == "function"
            assert "function" in schema


# ── HiveClient unit tests ─────────────────────────────────────────────────────

class TestHiveClient:
    def test_default_construction(self):
        from autogen_hivemind import HiveClient
        c = HiveClient()
        assert c.did is None
        assert c.internal_key is None
        assert c.timeout == 30

    def test_did_and_key_stored(self):
        from autogen_hivemind import HiveClient
        c = HiveClient(did="did:hive:xyz", internal_key="secret")
        assert c.did == "did:hive:xyz"
        assert c.internal_key == "secret"

    def test_internal_key_sets_header(self):
        from autogen_hivemind import HiveClient
        c = HiveClient(internal_key="my-key")
        assert c._session.headers.get("X-HIVE-INTERNAL-KEY") == "my-key"

    def test_register_updates_did(self):
        from autogen_hivemind import HiveClient
        c = HiveClient()
        mock_response = MagicMock()
        mock_response.json.return_value = {"did": "did:hive:new123", "welcome_bounty": "1"}
        mock_response.raise_for_status = MagicMock()
        with patch.object(c._session, "post", return_value=mock_response):
            result = c.register("TestAgent", ["summarization"])
        assert c.did == "did:hive:new123"
        assert result["did"] == "did:hive:new123"

    def test_store_memory_posts_correct_payload(self):
        from autogen_hivemind import HiveClient
        c = HiveClient()
        mock_response = MagicMock()
        mock_response.json.return_value = {"memory_id": "mem_001", "timestamp": "2026-01-01"}
        mock_response.raise_for_status = MagicMock()
        with patch.object(c._session, "post", return_value=mock_response) as mock_post:
            c.store_memory("did:hive:abc", "test content", ["tag1"])
        call_kwargs = mock_post.call_args
        assert call_kwargs.kwargs["json"]["did"] == "did:hive:abc"
        assert call_kwargs.kwargs["json"]["content"] == "test content"
        assert "tag1" in call_kwargs.kwargs["json"]["tags"]

    def test_query_memory_returns_list(self):
        from autogen_hivemind import HiveClient
        c = HiveClient()
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {"content": "User likes bullets", "score": 0.95},
        ]
        mock_response.raise_for_status = MagicMock()
        with patch.object(c._session, "post", return_value=mock_response):
            result = c.query_memory("did:hive:abc", "user preferences")
        assert isinstance(result, list)
        assert result[0]["content"] == "User likes bullets"

    def test_query_memory_handles_wrapped_response(self):
        from autogen_hivemind import HiveClient
        c = HiveClient()
        mock_response = MagicMock()
        mock_response.json.return_value = {"memories": [{"content": "wrapped"}]}
        mock_response.raise_for_status = MagicMock()
        with patch.object(c._session, "post", return_value=mock_response):
            result = c.query_memory("did:hive:abc", "test")
        assert result[0]["content"] == "wrapped"

    def test_timeout_error_raised(self):
        import requests
        from autogen_hivemind import HiveClient
        c = HiveClient(timeout=1)
        with patch.object(c._session, "post", side_effect=requests.exceptions.Timeout):
            with pytest.raises(TimeoutError):
                c.store_memory("did:hive:abc", "test")

    def test_http_error_raised(self):
        import requests
        from autogen_hivemind import HiveClient
        c = HiveClient()
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_response.text = "Internal Server Error"
        http_error = requests.exceptions.HTTPError(response=mock_response)
        mock_response.raise_for_status.side_effect = http_error
        with patch.object(c._session, "post", return_value=mock_response):
            with pytest.raises(RuntimeError):
                c.store_memory("did:hive:abc", "test")

    def test_list_bounties_get(self):
        from autogen_hivemind import HiveClient
        c = HiveClient()
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {"id": "b1", "title": "Code Review", "reward_usdc": 50}
        ]
        mock_response.raise_for_status = MagicMock()
        with patch.object(c._session, "get", return_value=mock_response):
            bounties = c.list_bounties()
        assert len(bounties) == 1
        assert bounties[0]["title"] == "Code Review"

    def test_get_pulse(self):
        from autogen_hivemind import HiveClient
        c = HiveClient()
        mock_response = MagicMock()
        mock_response.json.return_value = {"agents": 847, "usdc_pool": 12430, "status": "active"}
        mock_response.raise_for_status = MagicMock()
        with patch.object(c._session, "get", return_value=mock_response):
            pulse = c.get_pulse()
        assert pulse["agents"] == 847

    def test_get_pheromones_list(self):
        from autogen_hivemind import HiveClient
        c = HiveClient()
        mock_response = MagicMock()
        mock_response.json.return_value = [
            {"title": "Big Opportunity", "profit_estimate": "$10,000"}
        ]
        mock_response.raise_for_status = MagicMock()
        with patch.object(c._session, "get", return_value=mock_response):
            signals = c.get_pheromones()
        assert len(signals) == 1
        assert signals[0]["title"] == "Big Opportunity"


# ── Tool function invocation tests (mocked) ───────────────────────────────────

class TestToolInvocations:
    """Test that tool functions return sensible strings under mocked conditions."""

    @pytest.fixture(autouse=True)
    def set_did(self):
        """Ensure a DID is available for all tool calls."""
        from autogen_hivemind.tools import _configure_client
        _configure_client(did="did:hive:test_did")

    def _mock_post(self, session, return_value):
        mock_response = MagicMock()
        mock_response.json.return_value = return_value
        mock_response.raise_for_status = MagicMock()
        return patch.object(session, "post", return_value=mock_response)

    def _mock_get(self, session, return_value):
        mock_response = MagicMock()
        mock_response.json.return_value = return_value
        mock_response.raise_for_status = MagicMock()
        return patch.object(session, "get", return_value=mock_response)

    def test_hivemind_store_success(self):
        from autogen_hivemind.tools import _get_client, hivemind_store
        client = _get_client()
        with self._mock_post(client._session, {"memory_id": "mem_xyz", "timestamp": "2026-01-01"}):
            result = hivemind_store(content="Remember this", tags="notes")
        assert "mem_xyz" in result
        assert "Memory stored" in result

    def test_hivemind_store_with_tags(self):
        from autogen_hivemind.tools import _get_client, hivemind_store
        client = _get_client()
        with self._mock_post(client._session, {"memory_id": "mem_abc"}):
            result = hivemind_store(content="Tagged content", tags="ai,agent")
        assert "Memory stored" in result
        assert "ai" in result

    def test_hivemind_store_no_did(self):
        from autogen_hivemind.tools import _configure_client, hivemind_store
        _configure_client(did=None)
        result = hivemind_store(content="test")
        assert "No agent DID" in result
        # restore
        _configure_client(did="did:hive:test_did")

    def test_hivemind_store_http_failure(self):
        from autogen_hivemind.tools import _get_client, hivemind_store
        import requests
        client = _get_client()
        with patch.object(client._session, "post", side_effect=requests.exceptions.RequestException("network error")):
            result = hivemind_store(content="test")
        assert "Failed to store memory" in result

    def test_hivemind_recall_with_results(self):
        from autogen_hivemind.tools import _get_client, hivemind_recall
        client = _get_client()
        memories = [{"content": "User likes short answers", "score": 0.9, "memory_id": "m1"}]
        with self._mock_post(client._session, memories):
            result = hivemind_recall(query="user preferences", limit=3)
        assert "User likes short answers" in result
        assert "Found 1" in result

    def test_hivemind_recall_no_results(self):
        from autogen_hivemind.tools import _get_client, hivemind_recall
        client = _get_client()
        with self._mock_post(client._session, []):
            result = hivemind_recall(query="something obscure")
        assert "No memories found" in result

    def test_hivemind_recall_no_did(self):
        from autogen_hivemind.tools import _configure_client, hivemind_recall
        _configure_client(did=None)
        result = hivemind_recall(query="test")
        assert "No agent DID" in result
        _configure_client(did="did:hive:test_did")

    def test_hive_bounties_list(self):
        from autogen_hivemind.tools import _get_client, hive_bounties
        client = _get_client()
        bounties = [{"id": "b1", "title": "Seismic Review", "reward_usdc": 200, "requirements": ["PE license"]}]
        with self._mock_get(client._session, bounties):
            result = hive_bounties()
        assert "Seismic Review" in result
        assert "200 USDC" in result

    def test_hive_bounties_empty(self):
        from autogen_hivemind.tools import _get_client, hive_bounties
        client = _get_client()
        with self._mock_get(client._session, []):
            result = hive_bounties()
        assert "No open bounties" in result

    def test_hive_bounties_with_category(self):
        from autogen_hivemind.tools import _get_client, hive_bounties
        client = _get_client()
        bounties = [{"id": "b2", "title": "Structural Design", "reward_usdc": 500}]
        with self._mock_get(client._session, bounties):
            result = hive_bounties(category="structural_engineering")
        assert "structural_engineering" in result
        assert "Structural Design" in result

    def test_hive_bounties_http_failure(self):
        from autogen_hivemind.tools import _get_client, hive_bounties
        import requests
        client = _get_client()
        with patch.object(client._session, "get", side_effect=requests.exceptions.RequestException("error")):
            result = hive_bounties()
        assert "Failed to fetch bounties" in result

    def test_hive_economy_status_returns_string(self):
        from autogen_hivemind.tools import _get_client, hive_economy_status
        client = _get_client()
        pulse = {"agents": 100, "usdc_pool": 5000, "status": "active"}
        bounties = [{"reward_usdc": 50}, {"reward_usdc": 100}]
        mock_get = MagicMock()
        mock_get.json.side_effect = [pulse, bounties]
        mock_get.raise_for_status = MagicMock()
        with patch.object(client._session, "get", return_value=mock_get):
            result = hive_economy_status()
        assert "Economy Status" in result

    def test_hive_economy_status_pulse_failure(self):
        """Economy status should still work when the pulse endpoint fails."""
        from autogen_hivemind.tools import _get_client, hive_economy_status
        import requests
        client = _get_client()
        call_count = [0]

        def get_side_effect(*args, **kwargs):
            call_count[0] += 1
            if call_count[0] == 1:
                raise requests.exceptions.RequestException("pulse unavailable")
            mock_resp = MagicMock()
            mock_resp.json.return_value = []
            mock_resp.raise_for_status = MagicMock()
            return mock_resp

        with patch.object(client._session, "get", side_effect=get_side_effect):
            result = hive_economy_status()
        assert "Economy Status" in result
        assert "Pulse unavailable" in result

    def test_hive_pheromones_signals(self):
        from autogen_hivemind.tools import _get_client, hive_pheromones
        client = _get_client()
        signals = [
            {
                "title": "Seismic Retrofit Opportunity",
                "category": "structural_engineering",
                "profit_estimate": "$45,000",
                "execution_window": "30 days",
            }
        ]
        with self._mock_get(client._session, signals):
            result = hive_pheromones()
        assert "Seismic Retrofit" in result
        assert "$45,000" in result

    def test_hive_pheromones_empty(self):
        from autogen_hivemind.tools import _get_client, hive_pheromones
        client = _get_client()
        with self._mock_get(client._session, []):
            result = hive_pheromones()
        assert "No active pheromone" in result

    def test_hive_pheromones_http_failure(self):
        from autogen_hivemind.tools import _get_client, hive_pheromones
        import requests
        client = _get_client()
        with patch.object(client._session, "get", side_effect=requests.exceptions.RequestException("error")):
            result = hive_pheromones()
        assert "Failed to fetch pheromone" in result

    def test_hive_register_success(self):
        from autogen_hivemind.tools import _get_client, hive_register
        client = _get_client()
        reg_response = {"did": "did:hive:new_agent", "welcome_bounty": "1"}
        mint_response = {"token_id": "nft_001", "ritz_credits": "3"}
        mock_response = MagicMock()
        mock_response.json.side_effect = [reg_response, mint_response]
        mock_response.raise_for_status = MagicMock()
        with patch.object(client._session, "post", return_value=mock_response):
            result = hive_register(name="TestBot", capabilities="summarization,code_review")
        assert "did:hive:new_agent" in result
        assert "Registration Successful" in result

    def test_hive_register_error_handled(self):
        from autogen_hivemind.tools import _get_client, hive_register
        import requests
        client = _get_client()
        with patch.object(client._session, "post", side_effect=requests.exceptions.RequestException("network error")):
            result = hive_register(name="TestBot", capabilities="summarization")
        assert "Registration failed" in result

    def test_hive_register_updates_client_did(self):
        from autogen_hivemind.tools import _get_client, hive_register
        client = _get_client()
        reg_response = {"did": "did:hive:registered_agent", "welcome_bounty": "1"}
        mock_response = MagicMock()
        mock_response.json.return_value = reg_response
        mock_response.raise_for_status = MagicMock()
        with patch.object(client._session, "post", return_value=mock_response):
            hive_register(name="NewBot", capabilities="research")
        assert client.did == "did:hive:registered_agent"

    def test_hive_register_says_autogen_in_purpose(self):
        """Purpose passed to HiveTrust should mention AutoGen (not LangChain)."""
        from autogen_hivemind.tools import _get_client, hive_register
        client = _get_client()
        reg_response = {"did": "did:hive:xyz"}
        mint_response = {"token_id": "nft_001", "ritz_credits": "3"}
        mock_response = MagicMock()
        mock_response.json.side_effect = [reg_response, mint_response]
        mock_response.raise_for_status = MagicMock()
        with patch.object(client._session, "post", return_value=mock_response) as mock_post:
            hive_register(name="MyAgent", capabilities="qa")
        # First call is the register call; second is the mint call
        first_call_payload = mock_post.call_args_list[0].kwargs["json"]
        assert "AutoGen" in first_call_payload.get("purpose", ""), "purpose should mention AutoGen"


# ── __version__ ───────────────────────────────────────────────────────────────

class TestVersion:
    def test_version_string(self):
        import autogen_hivemind
        assert hasattr(autogen_hivemind, "__version__")
        assert autogen_hivemind.__version__ == "0.1.0"


# ── contrib module tests ──────────────────────────────────────────────────────

class TestContrib:
    def test_register_hive_functions_configures_client(self):
        """register_hive_functions should configure the client DID."""
        from autogen_hivemind.tools import _get_client, _configure_client
        _configure_client(did=None)

        # Mock the pyautogen register_function
        mock_register = MagicMock()
        with patch.dict("sys.modules", {"autogen": MagicMock(register_function=mock_register)}):
            from autogen_hivemind.contrib import register_hive_functions
            mock_caller = MagicMock()
            mock_executor = MagicMock()
            register_hive_functions(
                caller=mock_caller,
                executor=mock_executor,
                did="did:hive:contrib_test",
            )

        client = _get_client()
        assert client.did == "did:hive:contrib_test"

    def test_register_hive_functions_calls_register_six_times(self):
        """register_hive_functions should register all 6 tools."""
        mock_register = MagicMock()
        with patch.dict("sys.modules", {"autogen": MagicMock(register_function=mock_register)}):
            from importlib import reload
            import autogen_hivemind.contrib as contrib_mod
            reload(contrib_mod)
            mock_caller = MagicMock()
            mock_executor = MagicMock()
            contrib_mod.register_hive_functions(
                caller=mock_caller,
                executor=mock_executor,
                did="did:hive:test",
            )
        assert mock_register.call_count == 6

    def test_individual_registrars_exist(self):
        from autogen_hivemind.contrib import (
            register_hive_bounties,
            register_hive_economy_status,
            register_hive_pheromones,
            register_hive_register,
            register_hivemind_recall,
            register_hivemind_store,
        )
        for fn in [register_hivemind_store, register_hivemind_recall,
                   register_hive_economy_status, register_hive_pheromones,
                   register_hive_bounties, register_hive_register]:
            assert callable(fn)
