import os
from contextlib import asynccontextmanager

import grpc
from fastapi import FastAPI, HTTPException

import catalog_pb2
import catalog_pb2_grpc

PUBLICATIONS = {
    1: {"id": 1, "title": "Описание HTTP API", "year": 2025, "topic": "API"},
    2: {"id": 2, "title": "Договор на protobuf", "year": 2026, "topic": "gRPC"},
}


class CatalogService(catalog_pb2_grpc.CatalogServicer):
    # Обрабатывает RPC GetPublication, объявленный в catalog.proto.
    # request содержит переданный клиентом id, а context позволяет вернуть статус ошибки.
    # Найденная запись превращается в protobuf-сообщение Publication и отправляется клиенту.
    async def GetPublication(self, request, context):
        publication = PUBLICATIONS.get(request.id)
        if publication is None:
            await context.abort(grpc.StatusCode.NOT_FOUND, "Публикация не найдена")
        return catalog_pb2.Publication(**publication)


# Управляет временем жизни gRPC-сервера вместе с приложением FastAPI.
# До yield регистрирует обработчик CatalogService и запускает слушатель на порту 50051
# (или GRPC_PORT). После yield останавливает сервер, дав текущим RPC до секунды на завершение.
# Параметр _app передаёт FastAPI; в этом примере он не используется.
@asynccontextmanager
async def lifespan(_app: FastAPI):
    server = grpc.aio.server(options=[("grpc.so_reuseport", 0)])
    catalog_pb2_grpc.add_CatalogServicer_to_server(CatalogService(), server)
    server.add_insecure_port("127.0.0.1:" + os.getenv("GRPC_PORT", "50051"))
    await server.start()
    try:
        yield
    finally:
        await server.stop(grace=1)


app = FastAPI(title="Один каталог через HTTP и gRPC", lifespan=lifespan)


# Обрабатывает HTTP GET: publication_id берётся из адреса запроса.
# Читает тот же словарь PUBLICATIONS, которым пользуется gRPC-обработчик.
# Возвращённый словарь FastAPI преобразует в JSON; отсутствующий id приводит к HTTP 404.
@app.get("/api/publications/{publication_id}")
async def read_publication(publication_id: int):
    publication = PUBLICATIONS.get(publication_id)
    if publication is None:
        raise HTTPException(status_code=404, detail="Публикация не найдена")
    return publication
