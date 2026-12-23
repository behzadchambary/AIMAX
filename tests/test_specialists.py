from aimax.specialists import get_specialist_profile, specialist_system_prompt


def test_catalog_tools_receive_named_specialists():
    tools = [
        "Game Studio", "Website Builder", "Image Studio", "Video Studio",
        "Music Studio", "Translation Studio", "Deep Research", "Data Analysis",
        "SEO Studio", "Online Store Builder", "AI Tutor", "Financial Analysis",
        "Vulnerability Scanner", "Medical Information Assistant", "Legal Research",
        "Robotics Studio", "3D Character Creator", "PDF Studio", "Customer Support AI",
    ]
    for tool in tools:
        profile = get_specialist_profile(tool)
        assert tool in profile.title
        assert profile.expertise
        assert profile.workflow


def test_unknown_future_tool_still_gets_dedicated_specialist():
    profile = get_specialist_profile("Future AIMAX Tool")
    assert "Future AIMAX Tool" in profile.title
    assert "Future AIMAX Tool" in profile.expertise


def test_specialist_prompt_sets_truthful_output_boundary():
    prompt = specialist_system_prompt("Game Studio")
    assert "dedicated in-tool AI assistant" in prompt
    assert "Never claim" in prompt
    assert "Respond in the user's language" in prompt
