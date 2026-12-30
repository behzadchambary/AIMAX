from aimax.aibahar.registry import ENGINE_SPECS, TOOL_ENGINE_MAP, engine_status
from aimax.aibahar.router import EngineNotReady, get_engine_for_tool
import pytest

def test_all_28_aimax_tools_have_one_registered_specialist_engine():
    assert len(TOOL_ENGINE_MAP) == 28
    assert all(engine_id in ENGINE_SPECS for engine_id in TOOL_ENGINE_MAP.values())

def test_engine_catalog_is_honest_about_unbuilt_engines():
    status = engine_status()
    assert status["product"] == "AIBahar" and status["external_ai_api_fallback"] is False
    assert status["mapped_tools"] == 28 and status["operational_engines"] == ["bahar_core"]
    assert sum(1 for e in status["engines"] if e["ready"]) == 1

def test_unimplemented_engine_never_returns_fake_success():
    with pytest.raises(EngineNotReady): get_engine_for_tool("image_studio")

def test_unknown_tool_is_rejected():
    with pytest.raises(KeyError): get_engine_for_tool("not_a_real_tool")