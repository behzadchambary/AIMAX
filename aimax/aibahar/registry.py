"""Truthful registry for the AIBahar engine family."""
from __future__ import annotations

ENGINE_SPECS = {
 "bahar_core": {"name":"AIBahar Core","kind":"orchestrator","modalities":["text"],"status":"foundation"},
 "bahar_chat": {"name":"AIBahar Chat","kind":"language","modalities":["text"],"status":"runtime_adapter_required"},
 "bahar_code": {"name":"AIBahar Code","kind":"code","modalities":["text","code"],"status":"runtime_adapter_required"},
 "bahar_game": {"name":"AIBahar Game","kind":"game_creation","modalities":["text","assets","build"],"status":"pipeline_required"},
 "bahar_web": {"name":"AIBahar Web","kind":"web_creation","modalities":["text","code","preview"],"status":"pipeline_required"},
 "bahar_app": {"name":"AIBahar App","kind":"app_creation","modalities":["text","code","build"],"status":"pipeline_required"},
 "bahar_image": {"name":"AIBahar Image","kind":"image","modalities":["text","image"],"status":"model_and_worker_required"},
 "bahar_video": {"name":"AIBahar Video","kind":"video","modalities":["text","image","video","audio"],"status":"model_and_worker_required"},
 "bahar_audio": {"name":"AIBahar Audio","kind":"audio","modalities":["text","audio"],"status":"model_and_worker_required"},
 "bahar_content": {"name":"AIBahar Content","kind":"content","modalities":["text"],"status":"runtime_adapter_required"},
 "bahar_data": {"name":"AIBahar Data","kind":"data","modalities":["text","files","tables"],"status":"pipeline_required"},
 "bahar_research": {"name":"AIBahar Research","kind":"research","modalities":["text","files","sources"],"status":"local_index_required"},
 "bahar_ocr": {"name":"AIBahar OCR","kind":"ocr","modalities":["image","documents"],"status":"model_and_worker_required"},
 "bahar_translation": {"name":"AIBahar Translation","kind":"translation","modalities":["text","documents"],"status":"runtime_adapter_required"},
 "bahar_document": {"name":"AIBahar Document","kind":"document","modalities":["text","documents"],"status":"pipeline_required"},
 "bahar_presentation": {"name":"AIBahar Presentation","kind":"presentation","modalities":["text","slides","charts"],"status":"pipeline_required"},
 "bahar_3d": {"name":"AIBahar 3D","kind":"three_dimensional","modalities":["text","3d_assets"],"status":"model_and_worker_required"},
 "bahar_workflow": {"name":"AIBahar Workflow","kind":"workflow","modalities":["events","actions"],"status":"sandbox_and_worker_required"},
 "bahar_automation": {"name":"AIBahar Automation","kind":"automation","modalities":["events","actions"],"status":"sandbox_and_worker_required"},
 "bahar_file": {"name":"AIBahar File","kind":"file_analysis","modalities":["documents","tables","text"],"status":"pipeline_required"},
 "bahar_memory": {"name":"AIBahar Memory","kind":"memory","modalities":["text","vectors"],"status":"storage_and_policy_required"},
 "bahar_model": {"name":"AIBahar Model Center","kind":"model_management","modalities":["model_artifacts"],"status":"registry_required"},
 "bahar_export": {"name":"AIBahar Export","kind":"export","modalities":["documents","archives","assets"],"status":"pipeline_required"},
 "bahar_seo": {"name":"AIBahar SEO","kind":"seo","modalities":["text","structured_data"],"status":"runtime_adapter_required"},
 "bahar_marketing": {"name":"AIBahar Marketing","kind":"marketing","modalities":["text","structured_data"],"status":"runtime_adapter_required"},
 "bahar_education": {"name":"AIBahar Education","kind":"education","modalities":["text","quizzes","documents"],"status":"runtime_adapter_required"},
 "bahar_business": {"name":"AIBahar Business","kind":"business","modalities":["text","tables","documents"],"status":"runtime_adapter_required"},
 "bahar_voice": {"name":"AIBahar Voice","kind":"voice","modalities":["audio","text"],"status":"model_and_worker_required"},
}

TOOL_ENGINE_MAP = {
 "game_studio":"bahar_game","website_builder":"bahar_web","app_builder":"bahar_app",
 "image_studio":"bahar_image","video_studio":"bahar_video","music_voice":"bahar_audio",
 "content_studio":"bahar_content","code_assistant":"bahar_code","file_analyzer":"bahar_file",
 "web_search":"bahar_research","workflow":"bahar_workflow","data_analysis":"bahar_data",
 "ocr":"bahar_ocr","export_center":"bahar_export","projects":"bahar_memory",
 "smart_memory":"bahar_memory","model_center":"bahar_model","translation":"bahar_translation",
 "document_creator":"bahar_document","presentation_studio":"bahar_presentation",
 "voice_assistant":"bahar_voice","research_studio":"bahar_research","seo_studio":"bahar_seo",
 "marketing_studio":"bahar_marketing","automation_studio":"bahar_automation",
 "education_studio":"bahar_education","business_studio":"bahar_business","three_d_studio":"bahar_3d"
}

def engine_catalog():
    return [{"id": key, **value} for key, value in ENGINE_SPECS.items()]

def engine_status():
    return {"product":"AIBahar","owner":"AIMAX","architecture":"modular_self_hosted_engine_family",
            "external_ai_api_fallback":False,"engines":[{"id":key,**value,"ready":value["status"]=="foundation"} for key,value in ENGINE_SPECS.items()],
            "mapped_tools":len(TOOL_ENGINE_MAP),"operational_engines":["bahar_core"],
            "note":"Registry and routing contracts are implemented. Specialist model weights, training and production workers are not yet provisioned."}