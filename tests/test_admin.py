def test_admin_requires_login(client):
    assert client.get("/api/admin/overview").status_code in (401,302)
