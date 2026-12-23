from aimax.assistants.catalog import ASSISTANTS, get_assistant


def test_every_registered_workspace_has_a_specialist():
    expected = {
        "chat", "game_studio", "website_builder", "app_builder", "image_studio",
        "video_studio", "music_voice", "content_studio", "code_assistant",
        "file_analyzer", "web_search", "data_analysis", "ocr", "workflow",
        "export_center", "smart_memory", "model_center", "translation",
        "document_creator", "notification_center", "three_d_studio", "design_studio",
        "marketing_studio", "presentation_studio", "character_studio", "animation_studio",
        "ai_agent_studio", "database_studio",
    }
    assert set(ASSISTANTS) == expected
    assert all(name and expertise for name, expertise in ASSISTANTS.values())


def test_unknown_tool_has_no_assistant_profile():
    assert get_assistant("not-a-tool") is None


def test_specialist_profiles_are_distinct():
    assert get_assistant("game_studio")[0] != get_assistant("code_assistant")[0]
    assert "level design" in get_assistant("game_studio")[1]
