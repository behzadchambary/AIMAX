"""Truthful runtime capability registry for AIMAX."""
import os


def _configured(*names):
    return all(bool(os.getenv(name, "").strip()) for name in names)


def engine_status(config, database_dialect):
    provider = bool(config.get("AI_PROVIDER_CONFIGURED"))
    storage = _configured("AIMAX_S3_ENDPOINT_URL", "AIMAX_S3_BUCKET", "AIMAX_S3_ACCESS_KEY_ID", "AIMAX_S3_SECRET_ACCESS_KEY")
    return [
        {"id":"ai_text","name":"AI text and planning","status":"configured" if provider else "not_configured","usable":provider,"tools":["code_assistant","website_builder","app_builder","game_studio"],"note":"Text generation only; it does not compile or deploy projects."},
        {"id":"website_scaffold","name":"Website project scaffolding","status":"requires_generation_pipeline","usable":False,"tools":["website_builder"],"note":"A tested file-generation, archive and preview pipeline is still required."},
        {"id":"android_build","name":"Android APK build","status":"not_configured","usable":False,"tools":["app_builder","game_studio"],"note":"No Android build worker or SDK is configured."},
        {"id":"game_build","name":"Game project build","status":"not_configured","usable":False,"tools":["game_studio"],"note":"No game-engine build worker is configured."},
        {"id":"image_generation","name":"Image generation","status":"not_configured","usable":False,"tools":["image_studio"],"note":"No image-generation model adapter is configured."},
        {"id":"video_generation","name":"Video generation","status":"not_configured","usable":False,"tools":["video_studio"],"note":"No video-generation model adapter is configured."},
        {"id":"titan_vision","name":"TITAN image understanding","status":"configured" if provider and os.getenv("AIMAX_TITAN_VISION_ENABLED","false").lower() in {"1","true","yes"} else "not_configured","usable":provider and os.getenv("AIMAX_TITAN_VISION_ENABLED","false").lower() in {"1","true","yes"},"tools":["chat","image_studio","file_analyzer"],"note":"Uses the configured chat model only when vision support is explicitly enabled."},
        {"id":"titan_audio_input","name":"TITAN speech transcription","status":"configured" if os.getenv("AIMAX_TITAN_TRANSCRIPTION_URL") and os.getenv("AIMAX_TITAN_TRANSCRIPTION_MODEL") else "not_configured","usable":bool(os.getenv("AIMAX_TITAN_TRANSCRIPTION_URL") and os.getenv("AIMAX_TITAN_TRANSCRIPTION_MODEL")),"tools":["chat","voice_assistant"],"note":"Requires a compatible transcription endpoint."},
        {"id":"titan_audio_output","name":"TITAN speech synthesis","status":"configured" if os.getenv("AIMAX_TITAN_SPEECH_URL") and os.getenv("AIMAX_TITAN_SPEECH_MODEL") else "not_configured","usable":bool(os.getenv("AIMAX_TITAN_SPEECH_URL") and os.getenv("AIMAX_TITAN_SPEECH_MODEL")),"tools":["chat","voice_assistant"],"note":"Requires a compatible speech endpoint."},
        {"id":"titan_realtime","name":"TITAN realtime session","status":"configured" if os.getenv("AIMAX_TITAN_REALTIME_URL") and os.getenv("AIMAX_TITAN_REALTIME_MODEL") else "not_configured","usable":bool(os.getenv("AIMAX_TITAN_REALTIME_URL") and os.getenv("AIMAX_TITAN_REALTIME_MODEL")),"tools":["voice_assistant"],"note":"Issues ephemeral credentials; browser WebRTC client is a separate integration."},
        {"id":"titan_image_generation","name":"TITAN image generation","status":"configured" if os.getenv("AIMAX_TITAN_IMAGE_URL") and os.getenv("AIMAX_TITAN_IMAGE_MODEL") else "not_configured","usable":bool(os.getenv("AIMAX_TITAN_IMAGE_URL") and os.getenv("AIMAX_TITAN_IMAGE_MODEL")),"tools":["image_studio"],"note":"Requires an image endpoint returning base64_json data."},
        {"id":"titan_music_generation","name":"TITAN music generation","status":"configured" if os.getenv("AIMAX_TITAN_MUSIC_URL") and os.getenv("AIMAX_TITAN_MUSIC_MODEL") else "not_configured","usable":bool(os.getenv("AIMAX_TITAN_MUSIC_URL") and os.getenv("AIMAX_TITAN_MUSIC_MODEL")),"tools":["music_voice_studio"],"note":"Requires an audio endpoint returning audio bytes or audio_base64."},
        {"id":"private_storage","name":"Private object storage","status":"configured" if storage else "not_configured","usable":storage,"tools":["image_studio","video_studio","website_builder","app_builder","game_studio"],"note":"Required for durable generated assets and project files."},
        {"id":"database","name":"Database","status":"postgresql_configured" if database_dialect=="postgresql" else "sqlite_nonproduction","usable":database_dialect=="postgresql","tools":["all"],"note":"SQLite is suitable for local development, not durable multi-user production storage."},
    ]
