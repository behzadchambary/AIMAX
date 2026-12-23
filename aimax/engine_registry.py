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
        {"id":"private_storage","name":"Private object storage","status":"configured" if storage else "not_configured","usable":storage,"tools":["image_studio","video_studio","website_builder","app_builder","game_studio"],"note":"Required for durable generated assets and project files."},
        {"id":"database","name":"Database","status":"postgresql_configured" if database_dialect=="postgresql" else "sqlite_nonproduction","usable":database_dialect=="postgresql","tools":["all"],"note":"SQLite is suitable for local development, not durable multi-user production storage."},
    ]
