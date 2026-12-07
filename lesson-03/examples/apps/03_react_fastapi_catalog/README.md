# 03 — Полноценный локальный каталог: React → FastAPI → SQLite

**Результат:** интерфейс с поиском публикаций, формой добавления и удалением записей. В отличие от React-каталога занятия 02 данные приходят с backend и сохраняются в SQLite.

## Запуск

**Терминал A** — перейти в `backend/`:

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000
```

**Терминал B** — перейти в `frontend/` (Node.js 20.19+ либо 22.12+):

```bash
npm ci
npm run dev
```

Откройте http://127.0.0.1:5173. Документация API: http://127.0.0.1:8000/docs.

## Типы React из OpenAPI

FastAPI формирует [`/openapi.json`](http://127.0.0.1:8000/openapi.json) из маршрутов и моделей Pydantic. `openapi-typescript` берёт эту схему и генерирует [`src/api/schema.d.ts`](frontend/src/api/schema.d.ts). В [`src/api/client.ts`](frontend/src/api/client.ts) клиент `openapi-fetch` использует сгенерированные типы. В [`App.tsx`](frontend/src/App.tsx) через него работают поиск, добавление и удаление публикаций. Запросы идут через тот же прокси Vite.

Сгенерированные типы уже лежат в проекте. Для демонстрации или после изменения контракта запустите FastAPI с SQLite на порту **8000** и выполните в другом окне Anaconda Prompt из `frontend/`:

```bat
npm run api:generate
npm run typecheck
```

Первая команда скачивает текущую схему и обновляет `src/api/schema.d.ts`. Вторая проверяет код React. Для обеих команд сначала установите зависимости через `npm ci`. Сборка `npm run build` тоже проверяет типы.

1. В `App.tsx` найдите `api.POST('/api/publications', …)`. Редактор подсказывает поля тела запроса и тип ответа, включая `data.id` после успешного POST.
2. Временно замените `year: Number(newYear)` на `year: newYear`. Значение из поля ввода — строка. `npm run typecheck` укажет, что контракт API требует число. Верните `Number(newYear)` и повторите проверку.
3. Отправьте число `1800` в поле `year` через Swagger UI. Тип `number` допускает это значение, а Pydantic проверяет диапазон и возвращает **422**.

Общий клиент использует маршруты публикаций, которые есть и у SQLite, и у PostgreSQL. [openapi-typescript](https://openapi-ts.dev/cli) · [openapi-fetch](https://openapi-ts.dev/openapi-fetch/) · [FastAPI и OpenAPI](https://fastapi.tiangolo.com/tutorial/metadata/#openapi-url)

## Swagger UI, Postman и HTTP-клиенты

Откройте [Swagger UI](http://127.0.0.1:8000/docs) сразу после запуска FastAPI. Для Postman импортируйте [коллекцию](../../http_clients/postman/catalog.postman_collection.json) и выполните её по [инструкции](../../http_clients/postman/README.md). Из папки `http_clients` запустите `python python_client.py` или выполните [команды curl](../../http_clients/curl_examples.md).

## CORS и Vite proxy

1. Откройте React по адресу [127.0.0.1:5173](http://127.0.0.1:5173), нажмите **F12 → Console** и выполните по очереди:

   ```javascript
   await fetch('/api/publications').then(r => r.json())
   await fetch('http://127.0.0.1:8000/api/publications').then(r => r.json())
   ```

   Первый запрос возвращает JSON через Vite proxy. Во втором меняется порт и, следовательно, origin. При выключенном CORS браузер блокирует доступ JavaScript к ответу.
2. Остановите FastAPI через **Ctrl+C**. В том же Anaconda Prompt из `backend/` выполните:

   ```bat
   set "DEMO_CORS=on"
   python -m uvicorn main:app --reload --port 8000
   ```

   В macOS/Linux перед запуском задайте `export DEMO_CORS=on`.
3. Повторите прямой запрос. FastAPI возвращает `Access-Control-Allow-Origin: http://127.0.0.1:5173`, и JavaScript получает JSON. Заголовок можно увидеть в **Network → Headers**.
4. Для возврата в исходный режим остановите FastAPI и выполните `set "DEMO_CORS=off"` (в macOS/Linux — `export DEMO_CORS=off`) перед запуском.

`frontend/vite.config.js` настраивает прокси для сервера разработки. `backend/main.py` включает `CORSMiddleware` при `DEMO_CORS=on`. [Документация Vite](https://vite.dev/config/server-options#server-proxy) · [Документация FastAPI](https://fastapi.tiangolo.com/tutorial/cors/)

## WebSocket

Откройте [страницу эха](http://127.0.0.1:8000/ws-demo). Отправьте два сообщения и откройте **DevTools → Network → WS → Messages**. Ответы приходят по одному соединению `/ws`. Если соединение не видно в Network, перезагрузите страницу с открытыми DevTools. Серверный обработчик находится в `backend/main.py`, браузерный код — в `backend/demo_websocket.html`.

## Фоновые задачи FastAPI

В основном каталоге на порту **8000** откройте [Swagger UI](http://127.0.0.1:8000/docs) и найдите раздел **«Фоновые задачи»**.

1. Выполните `POST /api/demo/statistics-jobs`. API сразу возвращает **202 Accepted**, `job_id` и состояние `pending`. Заголовок `Location` содержит путь для проверки задачи.
2. Вызовите `GET /api/demo/statistics-jobs/{job_id}` с полученным идентификатором. Пока расчёт идёт, ответ содержит `pending`. Примерно через четыре секунды появится `completed` с результатом `total` и `by_year`.
3. Чтобы увидеть оба состояния и замеры времени, перейдите в папку `http_clients` и запустите [скрипт демонстрации](../../http_clients/background_jobs_demo.py) в Anaconda Prompt:

   ```bat
   python background_jobs_demo.py
   ```

В `backend/main.py` обработчик регистрирует работу через `background_tasks.add_task(calculate_statistics, job_id)`. FastAPI запускает функцию после отправки ответа. Она ждёт четыре секунды для наглядности, считает публикации по годам и сохраняет результат в SQLite. При ошибке SQLite задача получает состояние `failed`, если база доступна для записи статуса.

`BackgroundTasks` выполняет работу в процессе FastAPI. При аварийной остановке незавершённая задача может остаться в состоянии `pending`. Для работы, которая должна переживать перезапуски, нужна очередь с сохранением задач. [Документация FastAPI](https://fastapi.tiangolo.com/tutorial/background-tasks/)

## Несколько workers

В Anaconda Prompt остановите обычный FastAPI через **Ctrl+C**, затем из `backend/` запустите:

```bat
python -m uvicorn main:app --workers 3 --port 8000
```

Откройте [страницу workers](http://127.0.0.1:8000/demo-workers) и запустите серию запросов. Каждый ответ показывает PID обслужившего его процесса. Альтернативная проверка из другого окна в этой же папке — `python check_workers.py`. Она обращается к [`/pid`](http://127.0.0.1:8000/pid) 30 раз. Повторите серию, если несколько запросов обслужил один worker.

## Проверка

1. Нажмите **Найти** и изучите `GET /api/publications` в Network (URL :5173; FastAPI обрабатывает на :8000).
2. Добавьте публикацию и найдите `POST /api/publications` со статусом 201.
3. Обновите страницу и затем перезапустите backend: запись останется.
4. Остановите backend и повторите поиск: React покажет ошибку.
5. Найдите `loadPublications()` и `addPublication()` в `frontend/src/App.tsx`, а `get_publication()` и `add_publication()` в `backend/main.py`.

## Повтор POST после таймаута

При первой отправке формы React генерирует `Idempotency-Key`. Если ответ потерялся, кнопка **«Повторить создание»** отправляет прежний ключ и те же данные. Ключ хранится, пока открыта страница и продолжается эта попытка. После подтверждённого создания новое действие получает новый ключ.

В Anaconda Prompt при запущенном FastAPI на порту 8000 задайте ключ и выполните команду curl два раза:

```bat
set "RETRY_KEY=lesson03-demo-01"
curl.exe -i -X POST http://127.0.0.1:8000/api/publications -H "Content-Type: application/json" -H "Idempotency-Key: %RETRY_KEY%" -d "{\"title\":\"Retry demo\",\"year\":2026,\"topic\":\"HTTP\"}"
```

Оба ответа содержат `201` и одинаковый `id`. Если отправить другой год с тем же ключом, сервер вернёт `409 Conflict`. Для отдельного создания, в том числе с теми же полями, задайте новый ключ.

В `backend/main.py` обработчик `add_publication()` сохраняет ключ, публикацию и ответ в одной транзакции. Уникальный ключ в таблице `publication_create_requests` защищает от дубля и при одновременных запросах. По этому контракту работают оба варианта backend. Без заголовка каждый POST создаёт отдельную запись.

## Pydantic и валидация JSON

В `backend/main.py` найдите `PublicationCreate(BaseModel)` и `add_publication(payload: PublicationCreate)`. Это **не дополнительное приложение**: Pydantic уже используется в основном каталоге.

1. В Swagger `http://127.0.0.1:8000/docs` раскройте `POST /api/publications` → `Try it out`.
2. Отправьте `{"title":"X","year":1800,"topic":"API"}`. Ожидается **422** и две записи в `detail` с путями `body.title` и `body.year`; `add_publication` не запускается.
3. Отправьте `{"title":"Новая публикация","year":2026,"topic":"API","admin":true}`. Ожидается **422** (`extra_forbidden`): модель запрещает лишние поля.
4. Отправьте `{"title":"Новая публикация","year":2026,"topic":"API"}`. Ожидается **201** и новый `id` в JSON.
5. Поменяйте только год через `PATCH /api/publications/{id}`: в коде используется другая модель `PublicationPatch`. В GET используется `response_model=Publication` — схема ответа с `id`.

`BaseModel` описывает структуру данных, `Field` задаёт ограничения, а **FastAPI интегрирует Pydantic с HTTP**: проверяет входящий запрос до вызова функции, возвращает 422 и создаёт описание OpenAPI. Проверка формата данных **не является** авторизацией и не заменяет правила БД. Pydantic может приводить некоторые типы, поэтому не все аннотации работают в строгом режиме.
