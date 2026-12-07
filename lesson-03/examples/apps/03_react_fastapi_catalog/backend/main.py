"""Учебный HTTP API каталога публикаций (FastAPI + SQLite).

Для занятия: запуск `uvicorn main:app --reload --port 8000` из папки backend.
Аутентификация намеренно не реализована: это ЛОКАЛЬНАЯ демонстрация.
"""
from __future__ import annotations

import asyncio
import logging
import os
import sqlite3
import time
from contextlib import asynccontextmanager, closing
from pathlib import Path
from typing import Annotated, Literal
from uuid import UUID, uuid4

from fastapi import BackgroundTasks, FastAPI, Header, HTTPException, Query, Response, WebSocket, WebSocketDisconnect, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

DEFAULT_DB = Path(__file__).with_name("publications.sqlite3")
logger = logging.getLogger(__name__)


class PublicationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=3, max_length=160)
    year: int = Field(ge=1900, le=2100)
    topic: str = Field(min_length=2, max_length=70)


class PublicationPatch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: str | None = Field(default=None, min_length=3, max_length=160)
    year: int | None = Field(default=None, ge=1900, le=2100)
    topic: str | None = Field(default=None, min_length=2, max_length=70)


class Publication(PublicationCreate):
    id: int


class CatalogStatistics(BaseModel):
    total: int
    by_year: dict[int, int]


class StatisticsJob(BaseModel):
    job_id: UUID
    status: Literal["pending", "completed", "failed"]
    result: CatalogStatistics | None = None


def create_app(database_path: Path | str | None = None) -> FastAPI:
    db_path = Path(database_path or os.getenv("COURSE_DB_PATH", DEFAULT_DB))

    def connect() -> sqlite3.Connection:
        conn = sqlite3.connect(db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        # SQLite LOWER() не меняет регистр кириллицы в стандартной сборке.
        conn.create_function("casefold", 1, str.casefold, deterministic=True)
        return conn

    def initialize_db() -> None:
        db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(connect()) as conn, conn:
            # При запуске workers проверка и заполнение таблицы идут в одной транзакции.
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("""CREATE TABLE IF NOT EXISTS publications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                year INTEGER NOT NULL,
                topic TEXT NOT NULL
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS publication_create_requests (
                idempotency_key TEXT PRIMARY KEY,
                request_json TEXT NOT NULL,
                response_json TEXT
            )""")
            conn.execute("""CREATE TABLE IF NOT EXISTS statistics_jobs (
                id TEXT PRIMARY KEY,
                status TEXT NOT NULL,
                result TEXT
            )""")
            row = conn.execute("SELECT COUNT(*) AS n FROM publications").fetchone()
            if row["n"] == 0:
                conn.executemany(
                    "INSERT INTO publications (title, year, topic) VALUES (?, ?, ?)",
                    [
                        ("Визуализация научных данных", 2025, "Визуализация"),
                        ("Объяснимость моделей машинного обучения", 2024, "Машинное обучение"),
                        ("Совместная работа с AI-инструментами", 2026, "Человек и ИИ"),
                        ("Интерактивные интерфейсы для исследований", 2023, "Визуализация"),
                        ("Надёжность программных систем", 2025, "Разработка"),
                    ],
                )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        initialize_db()
        yield

    app = FastAPI(title="Учебный API публикаций", version="1.0.0", lifespan=lifespan)
    # В обычном режиме React обращается к API через Vite proxy.
    if os.getenv("DEMO_CORS", "off").lower() == "on":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://127.0.0.1:5173"],
            allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
            allow_headers=["Content-Type", "Idempotency-Key"],
        )

    @app.get("/health", tags=["Сервис"])
    def health():
        return {"status": "ok"}

    @app.get("/api/publications", response_model=list[Publication], tags=["Публикации"])
    def list_publications(
        q: Annotated[str, Query(max_length=100)] = "",
        year: Annotated[int | None, Query(ge=1900, le=2100)] = None,
        limit: Annotated[int, Query(ge=1, le=100)] = 50,
    ):
        sql = "SELECT id, title, year, topic FROM publications WHERE 1=1"
        params: list[object] = []
        if q:
            sql += " AND (casefold(title) LIKE ? OR casefold(topic) LIKE ?)"
            pattern = f"%{q.casefold()}%"
            params.extend((pattern, pattern))
        if year is not None:
            sql += " AND year = ?"
            params.append(year)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with closing(connect()) as conn:
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    @app.get("/api/publications/{publication_id}", response_model=Publication, tags=["Публикации"])
    def get_publication(publication_id: int):
        with closing(connect()) as conn:
            row = conn.execute("SELECT * FROM publications WHERE id = ?", (publication_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Публикация не найдена")
        return dict(row)

    @app.post(
        "/api/publications",
        response_model=Publication,
        status_code=status.HTTP_201_CREATED,
        responses={409: {"description": "Ключ уже использован с другими данными"}},
        tags=["Публикации"],
    )
    def add_publication(
        payload: PublicationCreate,
        idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key", min_length=1, max_length=128)] = None,
    ):
        with closing(connect()) as conn, conn:
            if idempotency_key is not None:
                request_json = payload.model_dump_json()
                # Уникальный ключ резервируется в той же транзакции, что и публикация.
                reserved = conn.execute(
                    """INSERT INTO publication_create_requests (idempotency_key, request_json)
                       VALUES (?, ?) ON CONFLICT (idempotency_key) DO NOTHING""",
                    (idempotency_key, request_json),
                )
                if reserved.rowcount == 0:
                    previous = conn.execute(
                        "SELECT request_json, response_json FROM publication_create_requests WHERE idempotency_key = ?",
                        (idempotency_key,),
                    ).fetchone()
                    if previous["request_json"] != request_json:
                        raise HTTPException(status_code=409, detail="Ключ уже использован с другими данными")
                    return Publication.model_validate_json(previous["response_json"])

            cursor = conn.execute(
                "INSERT INTO publications (title, year, topic) VALUES (?, ?, ?)",
                (payload.title, payload.year, payload.topic),
            )
            row = conn.execute("SELECT * FROM publications WHERE id = ?", (cursor.lastrowid,)).fetchone()
            publication = Publication.model_validate(dict(row))
            if idempotency_key is not None:
                conn.execute(
                    "UPDATE publication_create_requests SET response_json = ? WHERE idempotency_key = ?",
                    (publication.model_dump_json(), idempotency_key),
                )
        return publication

    @app.put("/api/publications/{publication_id}", response_model=Publication, tags=["Публикации"])
    def replace_publication(publication_id: int, payload: PublicationCreate):
        with closing(connect()) as conn, conn:
            cursor = conn.execute(
                "UPDATE publications SET title = ?, year = ?, topic = ? WHERE id = ?",
                (payload.title, payload.year, payload.topic, publication_id),
            )
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Публикация не найдена")
            row = conn.execute("SELECT * FROM publications WHERE id = ?", (publication_id,)).fetchone()
        return dict(row)

    @app.patch("/api/publications/{publication_id}", response_model=Publication, tags=["Публикации"])
    def patch_publication(publication_id: int, payload: PublicationPatch):
        changes = payload.model_dump(exclude_unset=True)
        if any(v is None for v in changes.values()):
            raise HTTPException(status_code=422, detail="Нельзя устанавливать null вместо обязательного значения")
        allowed = ("title", "year", "topic")
        with closing(connect()) as conn, conn:
            old = conn.execute("SELECT * FROM publications WHERE id = ?", (publication_id,)).fetchone()
            if old is None:
                raise HTTPException(status_code=404, detail="Публикация не найдена")
            if changes:
                names = [k for k in allowed if k in changes]
                assignments = ", ".join(f"{field} = ?" for field in names)
                params = [changes[k] for k in names] + [publication_id]
                conn.execute(f"UPDATE publications SET {assignments} WHERE id = ?", params)
            row = conn.execute("SELECT * FROM publications WHERE id = ?", (publication_id,)).fetchone()
        return dict(row)

    @app.delete("/api/publications/{publication_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Публикации"])
    def delete_publication(publication_id: int):
        with closing(connect()) as conn, conn:
            cursor = conn.execute("DELETE FROM publications WHERE id = ?", (publication_id,))
            if cursor.rowcount == 0:
                raise HTTPException(status_code=404, detail="Публикация не найдена")
        return Response(status_code=204)

    @app.get("/api/demo/wait", tags=["Сервис"])
    async def wait(seconds: Annotated[float, Query(ge=0, le=5)] = 2):
        await asyncio.sleep(seconds)  # неблокирующее ожидание; НЕ CPU-ускорение
        return {"waited_seconds": seconds, "message": "Ответ готов"}

    def calculate_statistics(job_id: UUID) -> None:
        time.sleep(4)  # учебная пауза, чтобы успеть увидеть pending
        try:
            with closing(connect()) as conn, conn:
                rows = conn.execute("SELECT year, COUNT(*) AS n FROM publications GROUP BY year").fetchall()
                by_year = {row["year"]: row["n"] for row in rows}
                result = CatalogStatistics(total=sum(by_year.values()), by_year=by_year)
                conn.execute(
                    "UPDATE statistics_jobs SET status = 'completed', result = ? WHERE id = ?",
                    (result.model_dump_json(), str(job_id)),
                )
        except sqlite3.Error:
            logger.exception("Не удалось рассчитать статистику для задачи %s", job_id)
            with closing(connect()) as conn, conn:
                conn.execute("UPDATE statistics_jobs SET status = 'failed' WHERE id = ?", (str(job_id),))

    @app.post(
        "/api/demo/statistics-jobs",
        response_model=StatisticsJob,
        status_code=status.HTTP_202_ACCEPTED,
        tags=["Фоновые задачи"],
        summary="Запустить расчёт статистики",
    )
    def start_statistics_job(background_tasks: BackgroundTasks, response: Response):
        job_id = uuid4()
        with closing(connect()) as conn, conn:
            conn.execute("INSERT INTO statistics_jobs (id, status) VALUES (?, 'pending')", (str(job_id),))
        response.headers["Location"] = app.url_path_for("get_statistics_job", job_id=job_id)
        background_tasks.add_task(calculate_statistics, job_id)
        return StatisticsJob(job_id=job_id, status="pending")

    @app.get(
        "/api/demo/statistics-jobs/{job_id}",
        response_model=StatisticsJob,
        tags=["Фоновые задачи"],
        summary="Проверить состояние расчёта",
    )
    def get_statistics_job(job_id: UUID):
        with closing(connect()) as conn:
            job = conn.execute(
                "SELECT status, result FROM statistics_jobs WHERE id = ?", (str(job_id),),
            ).fetchone()
        if job is None:
            raise HTTPException(status_code=404, detail="Задача не найдена")
        result = CatalogStatistics.model_validate_json(job["result"]) if job["result"] is not None else None
        return StatisticsJob(job_id=job_id, status=job["status"], result=result)

    @app.get("/pid", tags=["Демонстрации"])
    def worker_pid():
        return {"pid": os.getpid()}

    @app.get("/api/dashboard/{section}", tags=["Демонстрации"])
    def dashboard_section(section: str, seconds: Annotated[float, Query(ge=0, le=5)] = 1.5):
        time.sleep(seconds)  # имитация ожидания ответа внешнего сервиса
        return {"section": section, "pid": os.getpid(), "seconds": seconds}

    @app.get("/demo-workers", include_in_schema=False)
    def demo_workers():
        return FileResponse(Path(__file__).with_name("demo_workers.html"), media_type="text/html")

    @app.get("/ws-demo", include_in_schema=False)
    def demo_websocket():
        return FileResponse(Path(__file__).with_name("demo_websocket.html"), media_type="text/html")

    @app.websocket("/ws")
    async def echo(socket: WebSocket):
        await socket.accept()
        try:
            while True:
                text = await socket.receive_text()
                reply = f"Эхо: {text}"
                await socket.send_text(reply)
        except WebSocketDisconnect:
            return

    return app


app = create_app()
