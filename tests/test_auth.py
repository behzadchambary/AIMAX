def test_register(client):
    r=client.post("/api/auth/register",json={"email":"a@example.com","password":"long-enough-password"})
    assert r.status_code==201
    assert client.get("/api/auth/me").status_code==200
