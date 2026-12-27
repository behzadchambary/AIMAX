    assert client.get("/api/admin/overview").status_code == 200


def test_account_preferences_and_admin_settings(client, monkeypatch):
    assert register(client).status_code == 201
    assert client.patch("/api/account/preferences", json={"language":"tr"}).get_json()["language"] == "tr"
    assert client.get("/api/admin/settings").status_code == 403
    client.post("/api/auth/logout")
    monkeypatch.setenv("AIMAX_OWNER_EMAIL", "chief@example.com")
    monkeypatch.setenv("AIMAX_OWNER_BOOTSTRAP_PASSWORD", "owner-bootstrap-secret")
    owner = client.post("/api/auth/register", json={
        "email":"chief@example.com","password":"owner-bootstrap-secret","name":"Owner"
    })
    assert owner.status_code == 201
    changed = client.patch("/api/admin/settings/app_name", json={"value":"AIMAX Pro"})
    assert changed.status_code == 200
    assert client.get("/api/admin/settings").get_json()["settings"]["app_name"] == "AIMAX Pro"
    assert client.patch("/api/admin/settings/SECRET_KEY", json={"value":"unsafe"}).status_code == 400


def test_admin_ai_changes_require_explicit_approval(client, monkeypatch):
    monkeypatch.setenv("AIMAX_OWNER_EMAIL", "chief@example.com")
    monkeypatch.setenv("AIMAX_OWNER_BOOTSTRAP_PASSWORD", "owner-bootstrap-secret")
    assert client.post("/api/auth/register", json={
        "email":"chief@example.com","password":"owner-bootstrap-secret","name":"Owner"
    }).status_code == 201
    import importlib
    api_module = importlib.import_module("aimax.api")
    monkeypatch.setattr(api_module, "titan_completion", lambda messages, mode="chat": (
        '{"summary":"تغییر نام برنامه","actions":[{"type":"set_setting","key":"app_name","value":"AIMAX Plus"}]}',
        "test-model"
    ))
    proposed = client.post("/api/admin/assistant/proposals", json={"prompt":"نام برنامه را AIMAX Plus کن."})
    assert proposed.status_code == 201
    proposal_id = proposed.get_json()["proposal"]["id"]
    assert client.get("/api/admin/settings").get_json()["settings"] == {}
    applied = client.post(f"/api/admin/assistant/proposals/{proposal_id}/decision", json={"decision":"approve"})
    assert applied.status_code == 200
    assert applied.get_json()["proposal"]["status"] == "approved"
    assert client.get("/api/admin/settings").get_json()["settings"]["app_name"] == "AIMAX Plus"


def test_chat_history_is_persistent_private_and_deletable(client):
    assert register(client).status_code == 201
    first = client.post("/api/chat", json={"message":"سلام","language":"fa"})
    assert first.status_code == 503
    conversation_id = first.get_json()["conversation_id"]
    listing = client.get("/api/chat/conversations").get_json()["conversations"]
    assert len(listing) == 1
    assert listing[0]["id"] == conversation_id
    messages = client.get(f"/api/chat/conversations/{conversation_id}").get_json()["messages"]
    assert len(messages) == 1 and messages[0]["content"] == "سلام"
    client.post("/api/auth/logout")
    assert client.get(f"/api/chat/conversations/{conversation_id}").status_code == 401
    assert client.post("/api/auth/login", json={"email":"user@example.com","password":"secure-test-password"}).status_code == 200
    assert len(client.get(f"/api/chat/conversations/{conversation_id}").get_json()["messages"]) == 1
    assert client.delete(f"/api/chat/conversations/{conversation_id}").status_code == 200
    assert client.get("/api/chat/conversations").get_json()["conversations"] == []


def test_knowledge_base_and_release_snapshots_are_admin_only(client, monkeypatch):