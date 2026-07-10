"""Tests for FEAT-013: LLM tool definitions and dispatch map.

Covers AC-150 through AC-157 from ``docs/specs/Layer_2&3.md`` §7, plus §6.7.

TDD red-phase: ``shopbot.tools`` does not exist yet. Target symbols are
imported INSIDE each test (via the ``_tools`` helper) so the missing module
surfaces as a per-test FAILURE (not a collection error, not a skip).
"""

import os
import sys

import pytest

# Ensure config can import
os.environ.setdefault("OPENROUTER_API_KEY", "test-key-for-tests")
if "shopbot.config" in sys.modules:
    del sys.modules["shopbot.config"]


def _tools():
    """Import the tool registry from shopbot.tools (fail loudly if absent)."""
    try:
        from shopbot.tools import TOOL_DEFINITIONS, TOOL_MAP, USER_ID_TOOLS
    except ImportError:
        pytest.fail("shopbot.tools not implemented yet")
    return {
        "TOOL_DEFINITIONS": TOOL_DEFINITIONS,
        "TOOL_MAP": TOOL_MAP,
        "USER_ID_TOOLS": USER_ID_TOOLS,
    }


def _schema_names(tool_definitions):
    """Extract the tool ``name`` from each JSON Schema entry."""
    return [t["function"]["name"] for t in tool_definitions]


def _find_tool(tool_definitions, name):
    """Return the JSON Schema entry with the given tool name."""
    for t in tool_definitions:
        if t["function"]["name"] == name:
            return t
    raise AssertionError(f"tool {name!r} not found in TOOL_DEFINITIONS")


class TestToolDefinitions:
    """AC-150 through AC-157: tool registry structure and dispatch."""

    def test_tool_definitions_count(self):
        # AC-150: exactly 8 tools defined
        # Arrange
        tools = _tools()
        # Act / Assert
        assert len(tools["TOOL_DEFINITIONS"]) == 8

    def test_tool_definitions_unique_names(self):
        # AC-151: no duplicate tool names
        # Arrange
        tools = _tools()
        # Act
        names = _schema_names(tools["TOOL_DEFINITIONS"])
        # Assert
        assert len(names) == len(set(names))

    def test_tool_map_matches_definitions(self):
        # AC-152: TOOL_MAP keys == schema names; both have 8 entries
        # Arrange
        tools = _tools()
        # Act
        names = _schema_names(tools["TOOL_DEFINITIONS"])
        # Assert
        assert len(tools["TOOL_MAP"]) == 8
        assert set(tools["TOOL_MAP"].keys()) == set(names)

    def test_list_products_no_parameters(self):
        # AC-153: list_products declares empty properties
        # Arrange
        tools = _tools()
        # Act
        tool = _find_tool(tools["TOOL_DEFINITIONS"], "list_products")
        # Assert
        assert tool["function"]["parameters"]["properties"] == {}

    def test_place_order_no_user_id_in_schema(self):
        # AC-154: place_order schema does not expose user_id to the LLM
        # Arrange
        tools = _tools()
        # Act
        tool = _find_tool(tools["TOOL_DEFINITIONS"], "place_order")
        # Assert
        assert "user_id" not in tool["function"]["parameters"]["properties"]

    def test_user_id_tools_count(self):
        # AC-155: exactly 5 tools require user_id injection
        # Arrange
        tools = _tools()
        # Act / Assert
        assert len(tools["USER_ID_TOOLS"]) == 5
        assert set(tools["USER_ID_TOOLS"]) == {
            "place_order",
            "get_order",
            "list_my_orders",
            "cancel_order",
            "modify_order",
        }

    def test_unknown_tool_name_handled(self):
        # AC-156: an unknown tool name is not present in TOOL_MAP, so dispatch
        # via TOOL_MAP raises KeyError (the agent loop catches this and returns
        # an "Unknown tool: ..." error dict — see test_agent.py AC-164).
        # Arrange
        tools = _tools()
        tool_map = tools["TOOL_MAP"]
        # Act / Assert
        assert "bad_name" not in tool_map
        with pytest.raises(KeyError):
            tool_map["bad_name"]

    def test_tool_catches_exception(self):
        # AC-157: a tool given invalid params raises Pydantic ValidationError
        # internally, which the wrapper must catch and return as an error dict
        # (never propagate). Invalid types never reach the DB.
        # Arrange
        _tools()  # fail if module missing
        import shopbot.tools as tools_mod

        # Act
        result = tools_mod.place_order(
            product_id="not-an-int", quantity="also-bad", user_id=1
        )
        # Assert
        assert isinstance(result, dict)
        assert result["success"] is False
        assert result["error"] == "validation_error"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
