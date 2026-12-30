import pytest

from aimax.aibahar import ENGINE_SPECS, TOOL_ENGINE, aibahar_status, engine_for_tool
from aimax.catalog import TOOLS


def test_every_catalog_tool_has_exactly_one_aibahar_engine():
    tool_ids = {tool["id"] for tool in TOOLS}
    assert set(TOOL_ENGINE) == tool_ids
    assert len(TOOL_ENGINE) == len(tool_ids)


def test_engine_contracts_cover_all_28_tools():
    assert len(TOOLS) == 28
    assert len(ENGINE_SPECS) >= 12
    assigned = [tool_id for engine in ENGINE_SPECS for tool_id in engine.tools]
    assert len(assigned) == len(set(assigned))
    assert set(assigned) == {tool["id"] for tool in TOOLS}


def test_unknown_tool_is_rejected():
    with pytest.raises(KeyError):
        engine_for_tool("not-a-real-tool")


def test_aibahar_does_not_claim_unbuilt_engines_are_usable(monkeypatch):
    import aimax.aibahar as aibahar
    monkeypatch.setattr(aibahar, "titan_status", lambda _: {"model_configured": False})
    status = aibahar_status()
    assert status["name"] == "AIBahar"
    assert status["owner"] == "AIMAX"
    assert status["external_ai_api_fallback"] is False
    assert status["catalog_tool_count"] == 28
    assert status["configured_engine_count"] == 0
    assert all(not engine["usable"] for engine in status["engines"])
