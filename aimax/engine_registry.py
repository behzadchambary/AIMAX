"""Truthful engine capability registry for AIMAX.

TITAN is reserved for the main chat and admin assistant. Product tools have
separate execution engines and must never be reported as powered by TITAN.
"""
import os

from .titan import titan_status


def _configured(*names):
    return all(bool(os.getenv(name, "").strip()) for name in names)


def engine_status(config, database_dialect):
    titan = titan_status({})
    capabilities = titan["capabilities"]
    local_text = bool(titan["model_configured"])
    storage = _configured("AIMAX_S3_ENDPOINT_URL", "AIMAX_S3_BUCKET", "AIMAX_S3_ACCESS_KEY_ID", "AIMAX_S3_SECRET_ACCESS_KEY")
    status = [
        {"id":"ai_text","name":"AIMAX TITAN text / reasoning","status":"configured" if local_text else "not_configured","usable":local_text,"tools":["main_chat","admin_assistant"],"note":"Local-only GGUF inference. No external AI API or API-key fallback."},
        {"id":"titan_vision","name":"TITAN vision and multi-image understanding","status":"configured" if capabilities["image_understanding"] else "not_configured","usable":capabilities["image_understanding"],"tools":["main_chat"],"note":"Local Qwen vision model; not connected to product tools."},
        {"id":"titan_audio_input","name":"TITAN speech transcription","status":"configured" if capabilities["audio_input"] else "not_configured","usable":capabilities["audio_input"],"tools":["main_chat"],"note":"Local faster-whisper model."},
        {"id":"titan_audio_output","name":"TITAN Persian speech synthesis","status":"configured" if capabilities["audio_output"] else "not_configured","usable":capabilities["audio_output"],"tools":["main_chat"],"note":"Local Piper-compatible Persian VITS ONNX model."},
        {"id":"titan_turn_based_voice","name":"TITAN turn-based voice conversation","status":"configured" if capabilities["turn_based_voice"] else "not_configured","usable":capabilities["turn_based_voice"],"tools":["main_chat"],"note":"Microphone -> local transcription -> chat -> local speech. Full-duplex WebRTC is not implemented."},
        {"id":"titan_realtime","name":"TITAN full-duplex realtime voice","status":"not_implemented","usable":False,"tools":["main_chat"],"note":"No external realtime API. Local streaming/WebRTC adapter remains to be built."},
        {"id":"titan_video_understanding","name":"TITAN local video understanding","status":"configured" if capabilities["video_understanding"] else "not_configured","usable":capabilities["video_understanding"],"tools":["main_chat"],"note":"Local FFmpeg frame sampling, vision and optional local audio transcription."},
        {"id":"titan_image_generation","name":"TITAN local image generation","status":"configured" if capabilities["image_generation"] else "not_configured","usable":capabilities["image_generation"],"tools":["main_chat"],"note":"Local Diffusers / FLUX.2 Klein model; not connected to Image Studio."},
        {"id":"titan_music_generation","name":"TITAN local music generation","status":"configured" if capabilities["music_generation"] else "not_configured","usable":capabilities["music_generation"],"tools":["main_chat"],"note":"Local Stable Audio 3 Small-Music; WAV output."},
        {"id":"website_scaffold","name":"Website project scaffolding","status":"requires_generation_pipeline","usable":False,"tools":["website_builder"],"note":"A dedicated website builder engine, file-generation, archive and preview pipeline is still required."},
        {"id":"android_build","name":"Android APK build","status":"not_configured","usable":False,"tools":["app_builder","game_studio"],"note":"No independent Android build worker or SDK is configured."},
        {"id":"game_build","name":"Game project build","status":"not_configured","usable":False,"tools":["game_studio"],"note":"No independent game-engine build worker is configured."},
        {"id":"image_generation","name":"Image Studio generation engine","status":"not_configured","usable":False,"tools":["image_studio"],"note":"Image Studio must use its own engine, separate from TITAN chat image generation."},
        {"id":"video_generation","name":"Video Studio generation engine","status":"not_configured","usable":False,"tools":["video_studio"],"note":"No independent video-generation engine is configured."},
        {"id":"private_storage","name":"Private object storage","status":"configured" if storage else "not_configured","usable":storage,"tools":["product_tools"],"note":"Required for durable generated assets and project files."},
        {"id":"database","name":"Database","status":"postgresql_configured" if database_dialect=="postgresql" else "sqlite_nonproduction","usable":database_dialect=="postgresql","tools":["platform"],"note":"SQLite is suitable for local development, not durable multi-user production storage."},
    ]
    # AIBahar specialist contracts are visible in the existing Model Center.
    # Only the existing local chat runtime may become usable; planned engines stay false.
    from .aibahar import aibahar_status
    bahar = aibahar_status()
    for engine in bahar["engines"]:
        status.append({
            "id": engine["id"],
            "name": engine["name"],
            "status": engine["status"],
            "usable": engine["usable"],
            "tools": engine["tools"],
            "note": engine["description"],
        })
    return status
