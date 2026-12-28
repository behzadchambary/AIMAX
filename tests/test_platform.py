import pytest
from aimax import create_app
from aimax.extensions import db
from aimax.models import User, Product

@pytest.fixture()
def app():
    app = create_app({
        "TESTING": True,
        "WTF_CSRF_ENABLED": False,
        "SQLALCHEMY_DATABASE_URI": "sqlite://",
        "SECRET_KEY": "test-secret",
    })
    with app.app_context():
        db.drop_all()
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()

@pytest.fixture()
def client(app):
    return app.test_client()

def register(client, email="user@example.com"):
    return client.post("/api/auth/register", json={
        "email": email, "password": "secure-test-password", "name": "Test User"
    })

def test_health_and_tool_catalog(client):
    assert client.get("/api/health").status_code == 200
    payload = client.get("/api/tools").get_json()
    assert payload["ok"] is True
    assert len(payload["tools"]) == 28

def test_register_login_and_project_ownership(client):
    response = register(client)
    assert response.status_code == 201
    assert response.get_json()["user"]["credits"] == 100
    project = client.post("/api/projects", json={
        "tool_id": "game_studio", "title": "My first game",
        "description": "A test project", "settings": {"dimension": "3D"}
    })
    assert project.status_code == 201
    project_id = project.get_json()["project"]["id"]
    client.post("/api/auth/logout")
    assert client.get("/api/projects").status_code == 401
    assert client.post("/api/auth/login", json={
        "email": "user@example.com", "password": "secure-test-password"
    }).status_code == 200
    assert len(client.get("/api/projects").get_json()["projects"]) == 1
    assert client.patch(f"/api/projects/{project_id}", json={"title": "Updated"}).status_code == 200

def test_market_product_requires_admin_approval(client, app, monkeypatch):
    assert register(client).status_code == 201
    response = client.post("/api/market/products", json={
        "title": "Original template", "description": "A sample template",
        "category": "Website template", "price_irr": 500000, "route": "internal"
    })
    assert response.status_code == 201
    assert client.get("/api/market/products").get_json()["products"] == []
    with app.app_context():
        user = User.query.filter_by(email="user@example.com").first()
        user.role = "owner"
        db.session.commit()
    monkeypatch.setenv("AIMAX_OWNER_EMAIL", "user@example.com")
    pending = client.get("/api/admin/products/pending").get_json()["products"]
    assert len(pending) == 1
    result = client.post(f"/api/admin/products/{pending[0]['id']}/review", json={"decision":"approve"})
    assert result.status_code == 200
    assert len(client.get("/api/market/products").get_json()["products"]) == 1

def test_provider_missing_is_reported_not_fabricated(client):
    assert register(client).status_code == 201
    response = client.post("/api/assistant/run", json={
        "tool_id": "game_studio", "prompt": "Build a 3D horror game"
    })
    assert response.status_code == 503
    assert response.get_json()["error"] == "specialist_engine_not_configured"


def test_owner_bootstrap_requires_render_email_and_secret(client, monkeypatch):
    monkeypatch.setenv("AIMAX_OWNER_EMAIL", "chief@example.com")
    monkeypatch.delenv("AIMAX_OWNER_BOOTSTRAP_PASSWORD", raising=False)
    blocked = client.post("/api/auth/register", json={
        "email": "chief@example.com", "password": "secure-test-password", "name": "Owner"
    })
    assert blocked.status_code == 403
    monkeypatch.setenv("AIMAX_OWNER_BOOTSTRAP_PASSWORD", "owner-bootstrap-secret")
    created = client.post("/api/auth/register", json={
        "email": "chief@example.com", "password": "owner-bootstrap-secret", "name": "Owner"
    })
    assert created.status_code == 201
    assert created.get_json()["user"]["role"] == "owner"
    assert client.get("/api/admin/overview").status_code == 200


def test_owner_role_does_not_authorize_wrong_render_email(client, monkeypatch):
    monkeypatch.setenv("AIMAX_OWNER_EMAIL", "chief@example.com")
    monkeypatch.setenv("AIMAX_OWNER_BOOTSTRAP_PASSWORD", "owner-bootstrap-secret")
    client.post("/api/auth/register", json={
        "email": "chief@example.com", "password": "owner-bootstrap-secret", "name": "Owner"
    })
    monkeypatch.setenv("AIMAX_OWNER_EMAIL", "different@example.com")
    assert client.get("/api/admin/overview").status_code == 403



def test_titan_code_review_analyzes_uploaded_source_without_executing_it(client, monkeypatch):
    from io import BytesIO
    import importlib
    api = importlib.import_module("aimax.api")

    assert register(client).status_code == 201
    calls = {}
    def fake_completion(messages, mode="chat"):
        calls["messages"] = messages
        calls["mode"] = mode
        return "بررسی کد: یک ورودی باید اعتبارسنجی شود.", "local-test-model"

    monkeypatch.setattr(api, "titan_completion", fake_completion)
    monkeypatch.setattr(api, "search_knowledge", lambda *args, **kwargs: [])
    response = client.post("/api/titan/code/review", data={
        "question": "بررسی امنیتی انجام بده",
        "files": (BytesIO(b"def hello():\\n    return 'world'\\n"), "sample.py"),
    }, content_type="multipart/form-data")
    payload = response.get_json()
    assert response.status_code == 200
    assert payload["ok"] is True
    assert payload["execution_performed"] is False
    assert payload["tests_run"] is False
    assert payload["files"] == ["sample.py"]
    assert payload["model"] == "local-test-model"
    assert "UNTRUSTED SOURCE FILE" in calls["messages"][-1]["content"]


def test_titan_code_review_rejects_unsupported_extensions(client):
    from io import BytesIO

    assert register(client).status_code == 201
    response = client.post("/api/titan/code/review", data={
        "files": (BytesIO(b"not a source file"), "payload.exe"),
    }, content_type="multipart/form-data")
    assert response.status_code == 415
    assert response.get_json()["error"] == "unsupported_code_file"



def test_integrations_require_explicit_scoped_consent_and_can_be_revoked(client):
    assert register(client).status_code == 201
    catalog = client.get("/api/integrations").get_json()
    assert catalog["ok"] is True
    assert {item["id"] for item in catalog["catalog"]} >= {"github", "render", "google", "browser"}

    invalid = client.post("/api/integrations/requests", json={
        "provider": "github", "scopes": ["admin:everything"]
    })
    assert invalid.status_code == 400

    requested = client.post("/api/integrations/requests", json={
        "provider": "github", "scopes": ["repositories:read", "checks:read"]
    })
    assert requested.status_code == 201
    grant = requested.get_json()["grant"]
    assert grant["status"] == "requested"
    assert "no" not in requested.get_json()["message"].lower()

    consented = client.post(f"/api/integrations/requests/{grant['id']}/consent")
    assert consented.status_code == 200
    assert consented.get_json()["grant"]["status"] == "consented"
    assert "هنوز لازم است" in consented.get_json()["message"]

    revoked = client.delete(f"/api/integrations/requests/{grant['id']}")
    assert revoked.status_code == 200
    assert revoked.get_json()["grant"]["status"] == "revoked"
    assert client.get("/api/integrations").get_json()["grants"][0]["status"] == "revoked"


def test_integration_grants_are_private_to_the_owning_user(client):
    assert register(client).status_code == 201
    grant = client.post("/api/integrations/requests", json={
        "provider": "render", "scopes": ["services:read"]
    }).get_json()["grant"]
    client.post("/api/auth/logout")
    assert register(client, "other@example.com").status_code == 201
    assert client.post(f"/api/integrations/requests/{grant['id']}/consent").status_code == 404
    assert client.delete(f"/api/integrations/requests/{grant['id']}").status_code == 404



def test_titan_sandbox_requires_consent_and_explicit_confirmation(client, monkeypatch):
    assert register(client).status_code == 201
    payload = {
        "confirm_execution": True,
        "command_id": "python_compile",
        "files": [{"path": "main.py", "content": "print('safe')"}],
    }
    blocked = client.post("/api/titan/code/execute", json=payload)
    assert blocked.status_code == 403
    assert blocked.get_json()["error"] == "sandbox_consent_required"

    grant = client.post("/api/integrations/requests", json={
        "provider": "render", "scopes": ["sandbox:execute"]
    }).get_json()["grant"]
    assert client.post(f"/api/integrations/requests/{grant['id']}/consent").status_code == 200

    unconfirmed = client.post("/api/titan/code/execute", json={
        **payload, "confirm_execution": False
    })
    assert unconfirmed.status_code == 403
    assert unconfirmed.get_json()["error"] == "execution_confirmation_required"

    import sys, types, asyncio
    fake = types.ModuleType("aimax.titan_sandbox")
    async def fake_run(files, command, timeout_seconds=120):
        assert files[0]["path"] == "main.py"
        assert command == "python -m compileall -q ."
        return {"sandbox_id":"sbx-test","exit_code":0,"stdout":"","stderr":"",
                "output_truncated":False,"network_policy":"deny-all"}
    fake.run_code_in_sandbox = fake_run
    monkeypatch.setitem(sys.modules, "aimax.titan_sandbox", fake)
    result = client.post("/api/titan/code/execute", json=payload)
    assert result.status_code == 200
    assert result.get_json()["execution_performed"] is True
    assert result.get_json()["result"]["network_policy"] == "deny-all"


def test_titan_sandbox_rejects_arbitrary_commands_and_unsafe_paths(client):
    assert register(client).status_code == 201
    grant = client.post("/api/integrations/requests", json={
        "provider": "render", "scopes": ["sandbox:execute"]
    }).get_json()["grant"]
    client.post(f"/api/integrations/requests/{grant['id']}/consent")
    base = {"confirm_execution": True, "files":[{"path":"main.py","content":"pass"}]}
    bad_command = client.post("/api/titan/code/execute", json={**base,"command_id":"bash"})
    assert bad_command.status_code == 400
    bad_path = client.post("/api/titan/code/execute", json={
        **base,"command_id":"python_compile","files":[{"path":"../escape.py","content":"pass"}]
    })
    assert bad_path.status_code == 400


def test_chat_requires_local_titan_model_and_does_not_fake_reply(client):
    assert register(client).status_code == 201
    response = client.post("/api/chat", json={
        "message": "سلام، می‌توانی کمکم کنی؟",
        "history": [],
        "language": "fa"
    })
    assert response.status_code == 503
    assert response.get_json()["error"] == "local_model_not_configured"


def test_existing_owner_can_bootstrap_with_server_secret(client, monkeypatch):
    assert register(client, "chief@example.com").status_code == 201
    monkeypatch.setenv("AIMAX_OWNER_EMAIL", "chief@example.com")
    monkeypatch.setenv("AIMAX_OWNER_BOOTSTRAP_PASSWORD", "owner-bootstrap-secret")
    client.post("/api/auth/logout")
    response = client.post("/api/auth/login", json={
        "email": "chief@example.com",
        "password": "owner-bootstrap-secret"
    })
    assert response.status_code == 200
    assert response.get_json()["user"]["role"] == "owner"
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
    assert register(client).status_code == 201
    assert client.get("/api/admin/knowledge").status_code == 403
    client.post("/api/auth/logout")
    monkeypatch.setenv("AIMAX_OWNER_EMAIL","owner@example.com")
    monkeypatch.setenv("AIMAX_OWNER_BOOTSTRAP_PASSWORD","owner-bootstrap-secret")
    assert client.post("/api/auth/register",json={"email":"owner@example.com","password":"owner-bootstrap-secret","name":"Owner"}).status_code == 201
    created=client.post("/api/admin/knowledge",json={"title":"ورود","question":"چطور وارد شوم؟","answer":"از صفحه ورود استفاده کن.","status":"published","tags":["حساب"]})
    assert created.status_code == 201
    assert len(client.get("/api/admin/knowledge").get_json()["entries"]) == 1
    release=client.post("/api/admin/releases",json={"version":"2.1.0","notes":"Snapshot settings"})
    assert release.status_code == 201
    assert release.get_json()["snapshot_type"] == "settings_only"


def test_project_versions_are_saved_for_each_update(client):
    assert register(client).status_code == 201
    created = client.post("/api/projects", json={"tool_id":"game_studio","title":"v1","settings":{"quality":"low"}})
    project_id = created.get_json()["project"]["id"]
    updated = client.patch(f"/api/projects/{project_id}", json={"title":"v2","settings":{"quality":"high"}})
    assert updated.status_code == 200
    versions = client.get(f"/api/projects/{project_id}/versions").get_json()["versions"]
    assert [v["version"] for v in versions] == [2,1]
    assert versions[0]["snapshot"]["title"] == "v2"

def test_admin_can_read_user_data_and_access_is_audited(client, monkeypatch):
    assert register(client, "member@example.com").status_code == 201
    client.post("/api/auth/logout")
    monkeypatch.setenv("AIMAX_OWNER_EMAIL","owner@example.com")
    monkeypatch.setenv("AIMAX_OWNER_BOOTSTRAP_PASSWORD","owner-bootstrap-secret")
    assert client.post("/api/auth/register",json={"email":"owner@example.com","password":"owner-bootstrap-secret","name":"Owner"}).status_code == 201
    target = User.query.filter_by(email="member@example.com").first()
    response = client.get(f"/api/admin/data/users/{target.id}?resource=summary")
    assert response.status_code == 200
    assert response.get_json()["audit_logged"] is True
    logs = client.get("/api/admin/data/access-logs").get_json()["logs"]
    assert any(x["subject_user_id"] == target.id and x["actor_type"] == "admin" for x in logs)

def test_specialist_assistant_requires_manager_grant_and_scope(client, monkeypatch):
    assert register(client, "member@example.com").status_code == 201
    client.post("/api/auth/logout")
    monkeypatch.setenv("AIMAX_OWNER_EMAIL","owner@example.com")
    monkeypatch.setenv("AIMAX_OWNER_BOOTSTRAP_PASSWORD","owner-bootstrap-secret")
    assert client.post("/api/auth/register",json={"email":"owner@example.com","password":"owner-bootstrap-secret","name":"Owner"}).status_code == 201
    target = User.query.filter_by(email="member@example.com").first()
    grant_response = client.post("/api/admin/assistant/access-grants",json={
        "assistant_id":"game_studio","user_id":target.id,"scopes":["profile","projects"],"expires_in_days":7
    })
    assert grant_response.status_code == 201
    token = grant_response.get_json()["access_token"]
    denied = client.post("/api/assistant/data",json={"assistant_id":"game_studio","resource":"conversations"},
        headers={"Authorization":"Bearer "+token})
    assert denied.status_code == 403
    allowed = client.post("/api/assistant/data",json={"assistant_id":"game_studio","resource":"profile"},
        headers={"Authorization":"Bearer "+token})
    assert allowed.status_code == 200
    assert allowed.get_json()["data"]["name"] == "Test User"
    grant_id = grant_response.get_json()["grant"]["id"]
    assert client.post(f"/api/admin/assistant/access-grants/{grant_id}/revoke").status_code == 200
    revoked = client.post("/api/assistant/data",json={"assistant_id":"game_studio","resource":"profile"},
        headers={"Authorization":"Bearer "+token})
    assert revoked.status_code == 403


def test_private_file_upload_and_download_use_object_storage(client, monkeypatch):
    assert register(client).status_code == 201
    import aimax.storage as storage
    from io import BytesIO
    saved={}
    monkeypatch.setattr(storage,"configured",lambda:True)
    def upload(fileobj,key,content_type):
        data=fileobj.read()
        saved[key]=data
        import hashlib
        return len(data),hashlib.sha256(data).hexdigest()
    monkeypatch.setattr(storage,"upload_fileobj",upload)
    monkeypatch.setattr(storage,"presigned_download",lambda key,name,expires: "https://storage.example/signed")
    response=client.post("/api/files",data={"file":(BytesIO(b"important file bytes"),"notes.txt")},content_type="multipart/form-data")
    assert response.status_code == 201
    file_id=response.get_json()["file"]["id"]
    assert saved
    link=client.get(f"/api/files/{file_id}/download")
    assert link.status_code == 200
    assert link.get_json()["url"] == "https://storage.example/signed"
    client.post("/api/auth/logout")
    assert client.post("/api/auth/login",json={"email":"user@example.com","password":"secure-test-password"}).status_code == 200
    assert client.delete(f"/api/files/{file_id}").status_code == 200

def test_backup_and_full_restore_round_trip_sqlite(client, app, monkeypatch):
    assert register(client).status_code == 201
    import aimax.storage as storage
    import aimax.backup as backup
    objects={}
    monkeypatch.setattr(storage,"configured",lambda:True)
    monkeypatch.setattr(backup,"configured",lambda:True)
    monkeypatch.setattr(backup,"bucket",lambda:"main-bucket")
    monkeypatch.setattr(backup,"backup_bucket",lambda:"backup-bucket")
    monkeypatch.setattr(backup,"copy_object",lambda source,destination,**kwargs: None)
    monkeypatch.setattr(backup,"upload_bytes",lambda data,key,content_type,**kwargs: objects.__setitem__(key,data))
    monkeypatch.setattr(backup,"get_object",lambda key,**kwargs: objects[key])
    with app.app_context():
        first=backup.create_backup(trigger="test")
        original_id=User.query.filter_by(email="user@example.com").first().id
        later=User(email="later@example.com",display_name="Later")
        later.set_password("secure-test-password")
        db.session.add(later)
        db.session.commit()
        result=backup.restore_backup(first.backup_id)
        assert result["rows"] > 0
        assert User.query.filter_by(email="user@example.com").first().id == original_id
        assert User.query.filter_by(email="later@example.com").first() is None

def test_scheduled_backup_requires_secret_and_uses_object_storage(client, monkeypatch):
    assert register(client).status_code == 201
    monkeypatch.setenv("AIMAX_BACKUP_TOKEN","scheduled-secret-token")
    denied=client.post("/api/internal/backups/run",json={"trigger":"scheduled"})
    assert denied.status_code == 401
    import aimax.storage as storage
    import aimax.backup as backup
    monkeypatch.setattr(storage,"configured",lambda:True)
    monkeypatch.setattr(backup,"configured",lambda:True)
    monkeypatch.setattr(backup,"bucket",lambda:"main-bucket")
    monkeypatch.setattr(backup,"backup_bucket",lambda:"backup-bucket")
    monkeypatch.setattr(backup,"copy_object",lambda source,destination,**kwargs: None)
    monkeypatch.setattr(backup,"upload_bytes",lambda data,key,content_type,**kwargs: None)
    allowed=client.post("/api/internal/backups/run",json={"trigger":"scheduled"},
        headers={"Authorization":"Bearer scheduled-secret-token"})
    assert allowed.status_code == 200
    assert allowed.get_json()["ok"] is True




def test_titan_vision_endpoint_requires_login_and_validates_image(client, monkeypatch):
    assert client.post("/api/titan/vision", json={}).status_code == 401
    assert register(client).status_code == 201
    import base64
    import importlib
    api_module = importlib.import_module("aimax.api")
    monkeypatch.setattr(api_module, "titan_completion", lambda messages, mode="chat": (
        "در تصویر یک منظره دیده می‌شود.", "vision-test-model"
    ))
    fake_png = base64.b64encode(bytes.fromhex("89504e470d0a1a0a") + b"test-image").decode()
    response = client.post("/api/titan/vision", json={
        "prompt":"این چیست؟",
        "image_data":"data:image/png;base64," + fake_png
    })
    assert response.status_code == 200
    assert response.get_json()["model"] == "vision-test-model"
    bad = client.post("/api/titan/vision", json={
        "prompt":"این چیست؟",
        "image_data":"data:image/png;base64," + base64.b64encode(b"not-a-png").decode()
    })
    assert bad.status_code == 400
    remote = client.post("/api/titan/vision", json={
        "prompt":"این چیست؟",
        "image_data":"https://example.com/image.png"
    })
    assert remote.status_code == 400


def test_chat_history_is_chronological_before_current_turn(client, monkeypatch):
    assert register(client).status_code == 201
    import importlib
    api_module=importlib.import_module("aimax.api")
    calls=[]
    def fake_titan(messages, mode="chat"):
        calls.append(messages)
        return ("assistant answer " + str(len(calls)), "test-model")
    monkeypatch.setattr(api_module, "titan_completion", fake_titan)
    first=client.post("/api/chat", json={"message":"first question","language":"en"})
    assert first.status_code == 200
    second=client.post("/api/chat", json={"message":"follow-up question","language":"en",
                                          "conversation_id":first.get_json()["conversation_id"]})
    assert second.status_code == 200
    dialogue=[m for m in calls[1] if m["role"] in ("user","assistant")]
    assert dialogue==[
        {"role":"user","content":"first question"},
        {"role":"assistant","content":"assistant answer 1"},
        {"role":"user","content":"follow-up question"},
    ]


def test_integration_credential_vault_encrypts_and_binds_credentials_to_owner(monkeypatch):
    import base64
    from aimax.integration_vault import encrypt_credential, decrypt_credential, CredentialVaultError
    monkeypatch.setenv("AIMAX_INTEGRATION_ENCRYPTION_KEY", base64.urlsafe_b64encode(b"k" * 32).decode())
    token = "ghp-never-store-this-in-plaintext"
    encrypted = encrypt_credential(token, user_id=7, provider="github")
    assert token not in encrypted
    assert decrypt_credential(encrypted, user_id=7, provider="github") == token
    with pytest.raises(CredentialVaultError):
        decrypt_credential(encrypted, user_id=8, provider="github")
    with pytest.raises(CredentialVaultError):
        decrypt_credential(encrypted, user_id=7, provider="render")
    tampered = encrypted[:-2] + ("AA" if not encrypted.endswith("AA") else "BB")
    with pytest.raises(CredentialVaultError):
        decrypt_credential(tampered, user_id=7, provider="github")

def test_integration_credential_vault_requires_a_valid_key(monkeypatch):
    from aimax.integration_vault import encrypt_credential, CredentialVaultError
    monkeypatch.delenv("AIMAX_INTEGRATION_ENCRYPTION_KEY", raising=False)
    with pytest.raises(CredentialVaultError):
        encrypt_credential("secret", user_id=1, provider="github")
    monkeypatch.setenv("AIMAX_INTEGRATION_ENCRYPTION_KEY", "not-a-32-byte-key")
    with pytest.raises(CredentialVaultError):
        encrypt_credential("secret", user_id=1, provider="github")

def test_github_oauth_profile_flow_encrypts_token_and_checks_state(client, monkeypatch):
    import base64
    import importlib
    from aimax.models import IntegrationCredential
    assert register(client).status_code == 201
    monkeypatch.setenv("AIMAX_GITHUB_OAUTH_CLIENT_ID", "test-client")
    monkeypatch.setenv("AIMAX_GITHUB_OAUTH_CLIENT_SECRET", "test-secret")
    monkeypatch.setenv("AIMAX_GITHUB_OAUTH_REDIRECT_URI", "https://aimax.example/api/integrations/github/callback")
    monkeypatch.setenv("AIMAX_INTEGRATION_ENCRYPTION_KEY", base64.urlsafe_b64encode(b"z" * 32).decode())
    api_module = importlib.import_module("aimax.api")
    class FakeResponse:
        def __init__(self, data): self.data = data
        def raise_for_status(self): return None
        def json(self): return self.data
    calls = []
    def fake_post(url, **kwargs):
        calls.append(("post", url, kwargs))
        return FakeResponse({"access_token": "github-secret-token", "refresh_token": "github-refresh-secret", "expires_in": 28800, "token_type": "bearer", "scope": "read:user"})
    def fake_get(url, **kwargs):
        calls.append(("get", url, kwargs))
        return FakeResponse({"id": 12345, "login": "aimax-test"})
    class FakeDeleteResponse:
        status_code = 204
    def fake_delete(url, **kwargs):
        calls.append(("delete", url, kwargs))
        return FakeDeleteResponse()
    monkeypatch.setattr(api_module.requests, "post", fake_post)
    monkeypatch.setattr(api_module.requests, "get", fake_get)
    monkeypatch.setattr(api_module.requests, "delete", fake_delete)
    grant = client.post("/api/integrations/requests", json={"provider": "github", "scopes": ["profile:read"]}).get_json()["grant"]
    assert client.post(f"/api/integrations/requests/{grant['id']}/consent").status_code == 200
    started = client.get("/api/integrations/github/authorize")
    assert started.status_code == 302
    from urllib.parse import urlparse, parse_qs
    state = parse_qs(urlparse(started.headers["Location"]).query)["state"][0]
    from aimax.integration_vault import decrypt_credential
    with client.session_transaction() as oauth_session:
        verifier_envelope = oauth_session["aimax_github_oauth_verifier"]
        assert verifier_envelope.startswith("v1.")
        assert decrypt_credential(verifier_envelope, user_id=1, provider="github-oauth-pkce") != verifier_envelope
    callback = client.get("/api/integrations/github/callback", query_string={"code":"oauth-code","state":state})
    assert callback.status_code == 200
    assert callback.get_json()["connected"] is True
    credential = IntegrationCredential.query.filter_by(provider="github").one()
    assert "github-secret-token" not in credential.ciphertext
    from aimax.integration_vault import decrypt_credential
    token_bundle = __import__("json").loads(decrypt_credential(credential.ciphertext, user_id=1, provider="github"))
    assert token_bundle == {"access_token": "github-secret-token", "refresh_token": "github-refresh-secret"}
    assert credential.expires_at is not None
    assert "code_challenge" in urlparse(started.headers["Location"]).query
    assert calls[0][2]["data"]["code_verifier"]
    assert client.get("/api/integrations").get_json()["credentials"][0]["connected"] is True
    disconnected = client.delete("/api/integrations/github/connection")
    assert disconnected.status_code == 200
    assert disconnected.get_json()["remote_revoked"] is True
    assert credential.ciphertext == ""
    assert credential.public()["connected"] is False
    assert [call[0] for call in calls] == ["post", "get", "delete"]


def test_github_oauth_rejects_bad_state_and_overbroad_requested_scopes(client, monkeypatch):
    assert register(client).status_code == 201
    monkeypatch.setenv("AIMAX_GITHUB_OAUTH_CLIENT_ID", "test-client")
    monkeypatch.setenv("AIMAX_GITHUB_OAUTH_REDIRECT_URI", "https://aimax.example/api/integrations/github/callback")
    monkeypatch.setenv("AIMAX_INTEGRATION_ENCRYPTION_KEY", __import__("base64").urlsafe_b64encode(b"z" * 32).decode())
    grant = client.post("/api/integrations/requests", json={"provider": "github", "scopes": ["profile:read", "repositories:write"]}).get_json()["grant"]
    client.post(f"/api/integrations/requests/{grant['id']}/consent")
    blocked = client.get("/api/integrations/github/authorize")
    assert blocked.status_code == 409
    assert blocked.get_json()["error"] == "github_app_required"
    grant2 = client.post("/api/integrations/requests", json={"provider": "github", "scopes": ["profile:read"]}).get_json()["grant"]
    client.post(f"/api/integrations/requests/{grant2['id']}/consent")
    started = client.get("/api/integrations/github/authorize")
    assert started.status_code == 302
    denied = client.get("/api/integrations/github/callback", query_string={"code":"x","state":"forged"})
    assert denied.status_code == 400
    assert denied.get_json()["error"] == "oauth_state_invalid"
