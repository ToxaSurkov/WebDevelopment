"""Один FastAPI-сервер, два способа выполнить три независимых ожидания."""
import asyncio
import time
from pathlib import Path
from time import perf_counter
from typing import Annotated

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse

app = FastAPI(title="Последовательные и конкурентные ожидания")
WaitSeconds = Annotated[float, Query(ge=0, le=5)]


@app.get("/api/demo/sync")
def run_sync(seconds: WaitSeconds = 2):
    start = perf_counter()
    for _ in range(3):
        time.sleep(seconds)
    return {"operations": 3, "elapsed_seconds": round(perf_counter() - start, 3)}


@app.get("/api/demo/async")
async def run_async(seconds: WaitSeconds = 2):
    start = perf_counter()
    await asyncio.gather(*(asyncio.sleep(seconds) for _ in range(3)))
    return {"operations": 3, "elapsed_seconds": round(perf_counter() - start, 3)}


@app.get("/demo-ui", include_in_schema=False)
def demo_ui():
    return FileResponse(Path(__file__).with_name("ui_demo.html"), media_type="text/html")
