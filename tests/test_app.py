import pytest
from app import create_app

@pytest.fixture
def client(tmp_path):
    return create_app(str(tmp_path/"t.db"), "k").test_client()

H = {"X-Admin-Key": "k"}
S = {"name": "Asha", "usn": "1ab01", "email": "asha@college.edu"}

def test_health(client):
    assert client.get("/health").json["status"] == "ok"

def test_register_and_block_duplicate(client):
    assert client.post("/api/events/1/register", json=S).status_code == 201
    assert client.post("/api/events/1/register", json=S).status_code == 409

def test_invalid_email(client):
    assert client.post("/api/events/1/register", json={**S, "email": "bad"}).status_code == 400

def test_admin_protected(client):
    assert client.get("/api/events/1/participants").status_code == 401

def test_capacity(client):
    e = {"title": "Tiny", "category": "Workshop", "day": "2099-01-01", "venue": "R1", "capacity": 1}
    assert client.post("/api/events", json=e, headers=H).status_code == 201
    i = client.get("/api/events").json[-1]["id"]
    assert client.post(f"/api/events/{i}/register", json=S).status_code == 201
    other = {"name": "Ravi", "usn": "1ab02", "email": "ravi@college.edu"}
    assert client.post(f"/api/events/{i}/register", json=other).status_code == 409
