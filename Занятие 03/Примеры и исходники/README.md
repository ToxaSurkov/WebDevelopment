# Занятие 03. Backend и тестирование API

Запускайте примеры по порядку. В Windows команды можно выполнять в **Anaconda Prompt**. Откройте отдельное окно для каждого сервера и переходите в указанную папку через `cd /d "полный путь к папке"`. Останавливайте серверы в их окнах сочетанием **Ctrl+C**.

| Порядок | Пример | Что запускается |
| --- | --- | --- |
| 1 | [Каталог React + FastAPI + SQLite](apps/03_react_fastapi_catalog/README.md) | API на 8000, React на 5173. Здесь же Swagger UI, типы React из OpenAPI, CORS, WebSocket, фоновые задачи и workers |
| 2 | [Ожидания в FastAPI](apps/06_sync_async_fastapi/README.md) | Один сервер на 8001. Два маршрута и HTML-демонстрация работы браузера |
| 3 | [Тот же каталог с PostgreSQL](apps/08_fastapi_postgresql_catalog/README.md) | PostgreSQL на 5432, API на 8008 и общий React-клиент на 5174 |
| 4 | [HTTP и gRPC](apps/11_grpc_fastapi/README.md) | FastAPI на 8011 и gRPC на 50051 |

К API основного каталога подключаются [Postman](http_clients/postman/README.md), [Python](http_clients/python_client.py) и [curl](http_clients/curl_examples.md). Для демонстрации транзакций выполните `python transactions/demo.py` из этой папки. Скрипт использует стандартную библиотеку Python и сам создаёт временные файлы.
