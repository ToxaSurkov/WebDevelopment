"""Сделать несколько последовательных запросов к /pid и показать PID ответивших workers."""
from collections import Counter
import httpx

url = "http://127.0.0.1:8000/pid"
with httpx.Client(timeout=5) as client:
    pids = [client.get(url, headers={"Connection": "close"}).json()["pid"] for _ in range(30)]
print("Распределение ответов по PID:", dict(Counter(pids)))
print("Увидели разных процессов:", len(set(pids)))
