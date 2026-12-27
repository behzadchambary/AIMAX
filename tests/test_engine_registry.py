from aimax.engine_registry import engine_status


def test_engine_registry_does_not_claim_unconfigured_media_engines(monkeypatch):
    for key in ("AIMAX_S3_ENDPOINT_URL", "AIMAX_S3_BUCKET", "AIMAX_S3_ACCESS_KEY_ID", "AIMAX_S3_SECRET_ACCESS_KEY"):
        monkeypatch.delenv(key, raising=False)
    import aimax.engine_registry as registry
    monkeypatch.setattr(registry, "titan_status", lambda _: {
        "model_configured": True,
        "capabilities": {
            "image_understanding": False, "audio_input": False, "audio_output": False,
            "turn_based_voice": False, "video_understanding": False,
            "image_generation": False, "music_generation": False,
        },
    })
    status = engine_status({"AIMAX_TITAN_LOCAL_MODEL_CONFIGURED": True}, "sqlite")
    by_id = {item["id"]: item for item in status}
    assert by_id["ai_text"]["usable"] is True
    assert by_id["ai_text"]["tools"] == ["main_chat", "admin_assistant"]
    assert by_id["image_generation"]["usable"] is False
    assert by_id["video_generation"]["usable"] is False
    assert by_id["android_build"]["usable"] is False
    assert by_id["database"]["usable"] is False


def test_engine_registry_requires_all_private_storage_credentials(monkeypatch):
    monkeypatch.setenv("AIMAX_S3_ENDPOINT_URL", "https://storage.example")
    monkeypatch.setenv("AIMAX_S3_BUCKET", "aimax")
    monkeypatch.setenv("AIMAX_S3_ACCESS_KEY_ID", "key")
    monkeypatch.delenv("AIMAX_S3_SECRET_ACCESS_KEY", raising=False)
    import aimax.engine_registry as registry
    monkeypatch.setattr(registry, "titan_status", lambda _: {
        "model_configured": False,
        "capabilities": {
            "image_understanding": False, "audio_input": False, "audio_output": False,
            "turn_based_voice": False, "video_understanding": False,
            "image_generation": False, "music_generation": False,
        },
    })
    status = engine_status({"AIMAX_TITAN_LOCAL_MODEL_CONFIGURED": False}, "postgresql")
    by_id = {item["id"]: item for item in status}
    assert by_id["private_storage"]["usable"] is False
    assert by_id["database"]["usable"] is True
