from aimax.extensions import db
from aimax.models import KnowledgeEntry


def test_knowledge_search_ranks_relevant_published_entries(client):
    registered = client.post("/api/auth/register", json={
        "email": "knowledge@example.com",
        "password": "secure-test-password",
        "name": "Knowledge Tester",
    })
    assert registered.status_code == 201
    user_id = registered.get_json()["user"]["id"]
    db.session.add(KnowledgeEntry(
        title="راهنمای ساخت بازی سه بعدی",
        question="چگونه بازی سه بعدی اندروید بسازم؟",
        answer="برای ساخت بازی سه بعدی از موتور بازی سازی استفاده کنید.",
        tags=["بازی", "سه بعدی", "اندروید"],
        status="published",
        created_by=user_id,
    ))
    db.session.add(KnowledgeEntry(
        title="راهنمای طراحی سایت",
        question="چگونه سایت بسازم؟",
        answer="برای طراحی سایت از HTML و CSS استفاده کنید.",
        tags=["وب", "سایت"],
        status="published",
        created_by=user_id,
    ))
    db.session.commit()
    response = client.get("/api/knowledge/search?q=بازی سه بعدی اندروید")
    assert response.status_code == 200
    assert response.get_json()["results"][0]["title"] == "راهنمای ساخت بازی سه بعدی"


def test_knowledge_search_never_returns_drafts(client):
    registered = client.post("/api/auth/register", json={
        "email": "draft@example.com",
        "password": "secure-test-password",
        "name": "Draft Tester",
    })
    user_id = registered.get_json()["user"]["id"]
    db.session.add(KnowledgeEntry(
        title="اطلاعات پیش‌نویس",
        question="اطلاعات محرمانه پیش‌نویس",
        answer="این متن نباید در جست‌وجوی عمومی نمایش داده شود.",
        tags=["پیش‌نویس"],
        status="draft",
        created_by=user_id,
    ))
    db.session.commit()
    response = client.get("/api/knowledge/search?q=محرمانه پیش‌نویس")
    assert response.status_code == 200
    assert response.get_json()["count"] == 0
