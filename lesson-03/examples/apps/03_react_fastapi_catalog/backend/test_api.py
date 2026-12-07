from fastapi.testclient import TestClient
from main import create_app


def test_crud_persistence_and_statuses(tmp_path):
    db = tmp_path / "test.sqlite3"
    app = create_app(db)
    with TestClient(app) as client:
        assert client.get("/health").json() == {"status": "ok"}
        assert len(client.get("/api/publications").json()) == 5
        found = client.get("/api/publications", params={"q": "визуализация", "year": 2025})
        assert [item["title"] for item in found.json()] == ["Визуализация научных данных"]
        created = client.post("/api/publications", json={"title": "Новая работа", "year": 2025, "topic": "Веб"})
        assert created.status_code == 201
        id_ = created.json()["id"]
        assert client.get(f"/api/publications/{id_}").status_code == 200
        assert client.get("/api/publications?year=2025").status_code == 200
        bad = client.post("/api/publications", json={"title": "X", "year": 2025, "topic": "Веб"})
        assert bad.status_code == 422
        replacement = client.put(f"/api/publications/{id_}", json={"title": "Замена работы", "year": 2026, "topic": "ИТ"})
        assert replacement.status_code == 200
        modified = client.patch(f"/api/publications/{id_}", json={"year": 2024})
        assert modified.json()["title"] == "Замена работы"
        assert modified.json()["year"] == 2024
        assert client.delete(f"/api/publications/{id_}").status_code == 204
        assert client.get(f"/api/publications/{id_}").status_code == 404
    with TestClient(create_app(db)) as client:
        assert len(client.get("/api/publications").json()) == 5
        assert client.get("/api/publications").status_code == 200


def test_catalog_uses_proxy_and_async_wait(tmp_path, monkeypatch):
    monkeypatch.delenv("DEMO_CORS", raising=False)
    with TestClient(create_app(tmp_path / "db.sqlite3")) as c:
        response = c.get("/api/publications", headers={"Origin": "http://127.0.0.1:5173"})
        assert response.status_code == 200
        assert "access-control-allow-origin" not in response.headers
        assert c.get("/api/demo/wait?seconds=0").json()["waited_seconds"] == 0


def test_create_can_be_retried_with_the_same_key_after_restart(tmp_path):
    db = tmp_path / "publications.sqlite3"
    body = {"title": "Повторная отправка формы", "year": 2026, "topic": "HTTP"}
    headers = {"Idempotency-Key": "create-test"}
    url = "/api/publications"

    with TestClient(create_app(db)) as client:
        created = client.post(url, headers=headers, json=body)
        assert created.status_code == 201

    with TestClient(create_app(db)) as client:
        repeated = client.post(url, headers=headers, json=body)
        assert repeated.status_code == 201
        assert repeated.json() == created.json()
        assert client.get(url, params={"q": body["title"]}).json() == [created.json()]
        mismatch = client.post(url, headers=headers, json={**body, "year": 2025})
        assert mismatch.status_code == 409

        separate = client.post(url, headers={"Idempotency-Key": "another-create"}, json=body)
        assert separate.status_code == 201
        assert separate.json()["id"] != created.json()["id"]
