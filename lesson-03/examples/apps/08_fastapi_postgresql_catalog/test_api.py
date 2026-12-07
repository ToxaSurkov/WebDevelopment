"""Интеграционный тест: нужен запущенный локальный PostgreSQL и FastAPI.
Запуск: python -m pytest -q (после запуска Uvicorn на порту 8008).
"""
import os
import uuid
import httpx
import pytest

API = os.environ.get("TEST_API", "http://127.0.0.1:8008")

@pytest.fixture(scope="module")
def api():
    try:
        response = httpx.get(API + "/api/db-info", timeout=3)
        if response.status_code != 200:
            pytest.skip("PostgreSQL API не запущен")
    except httpx.RequestError:
        pytest.skip("PostgreSQL API не запущен")
    assert response.json()["engine"] == "PostgreSQL"
    return API


def test_database_engine(api):
    r = httpx.get(api + "/api/db-info")
    assert r.status_code == 200
    assert r.json()["database_name"] == "publications"
    assert isinstance(r.json()["postgres_pid"], int)


def test_crud_and_pydantic(api):
    bad = httpx.post(api + "/api/publications", json={"title":"x", "year":1800, "topic":"AI"})
    assert bad.status_code == 422
    title = "Тест PostgreSQL " + uuid.uuid4().hex[:7]
    new = httpx.post(api + "/api/publications", json={"title":title, "year":2026, "topic":"Тест"})
    assert new.status_code == 201
    pid = new.json()["id"]
    try:
        item = httpx.get(f"{api}/api/publications/{pid}")
        assert item.status_code == 200
        assert item.json()["title"] == title
        mod = httpx.patch(f"{api}/api/publications/{pid}", json={"year":2025})
        assert mod.status_code == 200
        assert mod.json()["year"] == 2025
        full = httpx.put(f"{api}/api/publications/{pid}", json={"title":title,"year":2024,"topic":"БД"})
        assert full.status_code == 200
        assert full.json()["year"] == 2024
    finally:
        removed = httpx.delete(f"{api}/api/publications/{pid}")
        assert removed.status_code == 204
        assert httpx.get(f"{api}/api/publications/{pid}").status_code == 404
