# FastAPI и gRPC в одном процессе

Два слушателя используют общий каталог из памяти. Uvicorn обслуживает HTTP на порту 8011,
а `grpc.aio` принимает gRPC на порту 50051. FastAPI запускает и останавливает gRPC-сервер
в своём `lifespan`. Запускайте один worker, поскольку gRPC закреплён за одним портом.
Оба слушателя доступны по loopback. gRPC использует учебное соединение без TLS.

Выполните в этой папке:

    python -m pip install -r requirements.txt
    python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. catalog.proto
    python -m uvicorn main:app --host 127.0.0.1 --port 8011

В другом терминале из той же папки:

    python client.py 1
    python client.py 999

Откройте http://127.0.0.1:8011/api/publications/1 и сравните поля.
Для отсутствующего ID HTTP вернёт 404, gRPC вернёт NOT_FOUND.
В `/docs` отображается HTTP-маршрут. Контракт gRPC находится в `catalog.proto`.
