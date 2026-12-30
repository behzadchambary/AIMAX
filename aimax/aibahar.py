"""AIBahar orchestration contracts for AIMAX.

This module deliberately reports planned specialist engines as unavailable.
It does not replace or silently bypass the existing TITAN runtime.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Tuple

from .catalog import TOOLS, TOOL_BY_ID
from .titan import titan_status


@dataclass(frozen=True)
class EngineSpec:
    id: str
    name: str
    tools: Tuple[str, ...]
    runtime: str
    state: str
    description: str


ENGINE_SPECS = (
    EngineSpec("bahar_chat", "Bahar Chat", ("main_chat", "admin_assistant"), "titan_local", "adapter_pending",
               "Local text reasoning; existing TITAN runtime is retained."),
    EngineSpec("bahar_code", "Bahar Code", ("code_assistant",), "specialist_code", "planned",
               "Code generation, review, test planning and safe execution integration."),
    EngineSpec("bahar_game", "Bahar Game", ("game_studio",), "specialist_game", "planned",
               "Game design, asset planning and isolated build pipeline."),
    EngineSpec("bahar_web", "Bahar Web", ("website_builder", "seo_studio"), "specialist_web", "planned",
               "Website generation, validation and SEO workflows."),
    EngineSpec("bahar_app", "Bahar App", ("app_builder",), "specialist_app", "planned",
               "Application scaffolding and reproducible build pipeline."),
    EngineSpec("bahar_image", "Bahar Image", ("image_studio",), "specialist_image", "planned",
               "Image generation and editing pipeline."),
    EngineSpec("bahar_video", "Bahar Video", ("video_studio",), "specialist_video", "planned",
               "Video planning, generation, editing and rendering pipeline."),
    EngineSpec("bahar_audio", "Bahar Audio", ("music_voice", "voice_assistant"), "specialist_audio", "planned",
               "Speech, music and audio processing pipeline."),
    EngineSpec("bahar_content", "Bahar Content", ("content_studio", "marketing_studio"), "specialist_content", "planned",
               "Writing, editorial and campaign production."),
    EngineSpec("bahar_3d", "Bahar 3D", ("three_d_studio",), "specialist_3d", "planned",
               "3D asset and scene generation pipeline."),
    EngineSpec("bahar_data", "Bahar Data", ("data_analysis", "ocr", "file_analyzer"), "specialist_data", "planned",
               "Document extraction, OCR and data analysis."),
    EngineSpec("bahar_research", "Bahar Research", ("web_search", "research_studio", "translation"), "specialist_research", "planned",
               "Evidence-oriented research and localization."),
    EngineSpec("bahar_workflow", "Bahar Workflow", ("workflow", "automation_studio"), "specialist_workflow", "planned",
               "Workflow planning and permissioned execution."),
    EngineSpec("bahar_docs", "Bahar Docs", ("document_creator", "presentation_studio", "export_center"), "specialist_docs", "planned",
               "Document, slide and export production."),
    EngineSpec("bahar_knowledge", "Bahar Knowledge", ("smart_memory", "education_studio", "business_studio"), "specialist_knowledge", "planned",
               "Consent-aware memory, education and business assistance."),
    EngineSpec("bahar_platform", "Bahar Platform", ("projects", "model_center"), "platform_services", "planned",
               "Project/version management and model lifecycle operations."),
)

ENGINE_BY_ID: Dict[str, EngineSpec] = {engine.id: engine for engine in ENGINE_SPECS}
TOOL_ENGINE: Dict[str, str] = {
    tool_id: engine.id
    for engine in ENGINE_SPECS
    for tool_id in engine.tools
}


def engine_for_tool(tool_id: str) -> EngineSpec:
    """Return the explicit specialist engine contract for a catalog tool."""
    if tool_id not in TOOL_BY_ID:
        raise KeyError("Unknown AIMAX tool")
    engine_id = TOOL_ENGINE.get(tool_id)
    if not engine_id:
        raise RuntimeError("AIMAX tool has no AIBahar engine contract")
    return ENGINE_BY_ID[engine_id]


def aibahar_status() -> dict:
    """Return truthful readiness; planned engines are never marked usable."""
    core = titan_status({})
    engines = []
    for spec in ENGINE_SPECS:
        ready = spec.id == "bahar_chat" and bool(core.get("model_configured"))
        state = "runtime_configured" if ready else spec.state
        engines.append({
            "id": spec.id,
            "name": spec.name,
            "tools": list(spec.tools),
            "runtime": spec.runtime,
            "status": state,
            "usable": ready,
            "description": spec.description,
        })
    return {
        "name": "AIBahar",
        "owner": "AIMAX",
        "architecture": "self_hosted_specialist_engine_fabric",
        "external_ai_api_fallback": False,
        "catalog_tool_count": len(TOOLS),
        "engine_count": len(ENGINE_SPECS),
        "configured_engine_count": sum(1 for item in engines if item["usable"]),
        "engines": engines,
        "note": (
            "AIBahar orchestration contracts are defined. Specialist engines are "
            "not operational until their private runtimes and end-to-end tests exist. "
            "The existing local TITAN runtime is retained during migration."
        ),
    }
