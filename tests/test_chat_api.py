from fastapi.testclient import TestClient
from app.main import app
from app.db import SessionLocal
from app.config import get_settings
from app.services.etl import ingest_seed

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_seed_and_chat():
    db = SessionLocal()
    try:
        ingest_seed(db, get_settings().seed_data_path)
    finally:
        db.close()
    r = client.post("/api/chat", json={"message": "Какие документы есть для налогового вычета?"})
    assert r.status_code == 200
    data = r.json()
    assert "text_summary" in data
    assert data["intent_name"] == "tax_deduction"
