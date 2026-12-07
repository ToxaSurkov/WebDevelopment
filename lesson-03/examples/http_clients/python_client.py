"""Тот же API, что вызывает React, но через обычную программу Python."""
import httpx

URL = "http://127.0.0.1:8000"
with httpx.Client(timeout=5) as client:
    response = client.get(f"{URL}/api/publications", params={"q": "визуализация"})
    response.raise_for_status()
    print("Найденные публикации:", response.json())
    added = client.post(f"{URL}/api/publications", json={"title": "Статья из Python-клиента", "year": 2026, "topic": "API"})
    print("POST:", added.status_code, added.json())
