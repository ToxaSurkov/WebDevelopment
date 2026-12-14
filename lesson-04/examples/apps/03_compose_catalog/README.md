# 03. Каталог: React, FastAPI, PostgreSQL, Analysis API, Redis и Celery

Шесть работающих сервисов: Caddy, Catalog API, PostgreSQL, Analysis API, Redis и Celery worker. React собирается в Docker и выполняется в браузере. Caddy отдаёт готовые HTML/JS/CSS и проксирует API. Все публикуемые порты привязаны к localhost; локальная демонстрация использует HTTP.

## Запуск в Anaconda Prompt

Остановите Vite и Uvicorn прошлых примеров на :5174 и :8008. Запустите Docker Desktop (Linux containers). Устанавливать зависимости вручную и активировать conda-среду для Compose не нужно.

```bat
cd /d "C:\Users\toxayoga\WebDev\lesson-04\examples\apps\03_compose_catalog"
docker compose up -d --build --wait --remove-orphans
docker compose ps
```

- Каталог: [http://127.0.0.1:5174](http://127.0.0.1:5174).
- Swagger через Caddy: [http://127.0.0.1:5174/docs](http://127.0.0.1:5174/docs).
- Прямой доступ к Swagger API: [http://127.0.0.1:8008/docs](http://127.0.0.1:8008/docs).
- Состояние БД: [http://127.0.0.1:8008/health](http://127.0.0.1:8008/health).

В macOS/Linux отличается только переход в папку: `cd ".../lesson-04/examples/apps/03_compose_catalog"`. Все `docker compose` команды одинаковы. Первый запуск скачивает образы и собирает зависимости. `--wait` проверяет healthcheck там, где он задан, и запуск процессов остальных сервисов; готовность Celery удобно дополнительно проверить ping:

```bat
docker compose exec worker celery -A tasks.app inspect ping
```

## Что с чем соединено

| Сервис | Процесс | Внутренний адрес | Порт хоста / данные |
| --- | --- | --- | --- |
| caddy | Caddy + готовая React-сборка | caddy:80 | :5174 → :80 |
| api | Uvicorn / FastAPI | api:8000 | :8008 |
| db | PostgreSQL 17 | db:5432 | не опубликован; volume pgdata |
| analysis | Uvicorn / FastAPI | analysis:8000 | не опубликован; БД не использует |
| redis | Redis 7 | redis:6379 | не опубликован; volume redisdata и AOF |
| worker | Celery, 2 исполнителя | подключается к redis и analysis | отдельного HTTP-порта нет |

Браузер обращается к :5174; Caddy отдаёт файлы из `/srv` и пересылает `/api`, `/docs`, `/openapi.json`, `/redoc` и `/health` на `http://api:8000` в сети Compose. Браузер не разрешает имена `api`, `db` или `redis`. В `api` значение `localhost` означало бы этот же контейнер. Backend подключается к PostgreSQL через `db:5432`.

`api` и `worker` используют один Docker-образ backend с разными командами. `depends_on: service_healthy` задаёт начальную готовность зависимостей; после их остановки ошибки всё равно нужно обрабатывать. Пароль `course_dev_only` — открытая учебная настройка локального проекта.

## Сборка frontend и Caddy

`frontend/Dockerfile` состоит из двух этапов. На этапе `build` Node.js устанавливает зависимости через `npm ci` и запускает `npm run build`. В финальный образ Caddy копируется только `dist` в `/srv` и `frontend/Caddyfile`. При запуске контейнера компиляция не выполняется; Node.js, npm, Vite dev server и исходники frontend в финальном образе не нужны.

Сборка происходит при `docker compose build` или `up --build`. При неизменных исходниках Docker использует кеш. Обычный `docker compose up -d --wait` и `restart caddy` запускают уже собранный образ.

После изменения React-кода или Caddyfile пересоберите только этот сервис:

```bat
docker compose up -d --build --no-deps caddy
```

Маршруты `/api/*` всегда идут в FastAPI. Несуществующий `/assets/missing.js` получает 404; `/about` получает `index.html`, чтобы React восстановил SPA-маршрут. Сам React работает в браузере. `frontend/vite.config.js` остаётся конфигом локальной разработки и не управляет прокси Caddy.

При переходе со старого варианта `--remove-orphans` убирает контейнер сервиса `frontend`, заменённый сервисом `caddy`. Тома PostgreSQL и Redis остаются прежними.

```mermaid
flowchart TD
    browser["Браузер · React и опрос задач"]
    subgraph compose["Docker Compose"]
        caddy["caddy · статика и HTTP proxy · :80"]
        api["api · FastAPI / Uvicorn · :8000"]
        db[("db · PostgreSQL · публикации")]
        redis[("redis · DB 0: очередь / DB 1: результаты")]
        worker["worker · Celery · 2 исполнителя"]
        analysis["analysis · FastAPI · анализ текста"]
        caddy <-->|"/api и документация"| api
        api <-->|"SQL"| db
        api -->|"публикация задания"| redis
        redis -->|"получение задания"| worker
        worker <-->|"HTTP /analyze"| analysis
        worker -->|"статус и результат"| redis
        redis -->|"чтение результата"| api
        api -.->|"HTTP / BackgroundTasks"| analysis
    end
    browser <-->|"localhost:5174 → :80"| caddy
    db --- pgdata[("pgdata")]
    redis --- redisdata[("redisdata")]
```

## Каталог и постоянное хранение

Добавьте публикацию через форму. Поиск, создание, изменение через `PUT` в Swagger и удаление работают с PostgreSQL. Затем:

```bat
docker compose down
docker compose up -d --wait
```

Добавленная запись останется: PostgreSQL хранит данные в `pgdata`. `down` удаляет контейнеры и сеть, но сохраняет именованные тома. `stop/start` сохраняет даже сами контейнеры.

**Полный сброс только учебных данных этого проекта:** `docker compose down -v`. Это удалит и базу, и данные Redis. Обычно используйте `down` без `-v`.

## Три способа анализировать один текст

В UI выберите публикацию или введите текст. Analysis API делает паузу 4 секунды и возвращает число символов, слов и до пяти длинных слов как теги. Алгоритм детерминированный: внешние AI-сервисы и ключи не нужны.

| Кнопка | HTTP-контракт | Кто выполняет | Что наблюдать |
| --- | --- | --- | --- |
| HTTP | `POST /api/analyze` → 200 + результат | запрос API → Analysis API | HTTP-ответ приходит через 4 секунды |
| BackgroundTasks | `POST /api/background-jobs` → 202 + task_id; GET по ID | функция в процессе API вызывает Analysis API | ответ сразу; статусы вручную записываются в память API |
| Celery | `POST /api/jobs` → 202 + task_id; GET по ID | отдельный worker вызывает Analysis API | сообщение в Redis DB 0; состояния/результат в Redis DB 1 |

UI опрашивает статус раз в секунду. HTTP 202 означает принятие, а не успех. У BackgroundTasks нет встроенного реестра: здесь `local_jobs` создан явно и пропадает при перезапуске API. Запущен один Uvicorn-процесс; несколько процессов потребовали бы общего хранилища.

Для Celery включён `task_track_started`: видны `PENDING`, `STARTED`, `SUCCESS` или `FAILURE`. `PENDING` также возвращается для неизвестного UUID и после истечения срока хранения результата (1 час), поэтому он сам по себе не доказывает наличие задания в очереди. В проекте нет авторизации и отдельного реестра Celery-задач.

Проверка через Anaconda Prompt (в PowerShell удобнее использовать Swagger или `check_demo.py`):

```bat
curl.exe -i -X POST http://127.0.0.1:5174/api/jobs -H "Content-Type: application/json" -d "{\"text\":\"Analysis of scientific publications\"}"
```

Скопировать task_id в команду (без угловых скобок):

```bat
curl.exe http://127.0.0.1:5174/api/jobs/СЮДА_TASK_ID
```

## Главный эксперимент: worker остановлен, API работает

```bat
docker compose stop worker
```

1. Через UI создайте задачу кнопкой **Celery**. Она останется `PENDING`.
2. Добавьте публикацию: CRUD каталога продолжает работать.
3. Кнопка **HTTP** и **BackgroundTasks** тоже работают без Celery worker.
4. Чтобы вернуться к задаче после сравнения кнопок, запросите GET `/api/jobs/{task_id}` в Swagger.

```bat
docker compose start worker
docker compose logs -f worker
```

Задача перейдёт в `STARTED`, затем в `SUCCESS`. Ctrl+C останавливает просмотр логов, контейнер продолжает работать. Отдельно можно отправить Celery-задачу и выполнить `docker compose restart api`: выполнение worker от перезапуска API не зависит.

Сохранность при авариях зависит от настроек Redis и Celery. AOF и volume здесь включены, но это не гарантия выполнения ровно один раз. Автоматические повторы задач не настроены; ошибку анализатора видно как `FAILURE`. Задача не меняет каталог — она возвращает результат в Redis.

## Другие отказы — по одному

| Команда | Проверка | Восстановление |
| --- | --- | --- |
| `docker compose stop analysis` | HTTP-анализ → 502; новое Celery-задание → FAILURE; CRUD доступен | `docker compose start analysis` |
| `docker compose stop redis` | отправка Celery и чтение статуса → 503; прямой HTTP и CRUD доступны | `docker compose start redis` |
| `docker compose stop db` | запросы каталога и health → 503; сам frontend загружается | `docker compose start db` |
| `docker compose stop api` | Caddy отдаёт frontend, API возвращает 502 | `docker compose start api` |

После start подождите готовности сервиса (`docker compose ps`), затем повторите запрос. Задача с FAILURE не станет успешной сама: отправьте новую. Для диагностики:

```bat
docker compose logs --tail=100 api worker analysis
docker compose exec db psql -U course -d publications -c "SELECT id, title, year FROM publications ORDER BY id;"
docker compose exec redis redis-cli ping
docker compose exec redis redis-cli -n 0 LLEN celery
```

`LLEN celery` показывает ожидающие сообщения, но не все уже взятые worker задачи.

## Изменение на практике

Откройте `analysis/main.py`, найдите `analyze_text`. Например, добавьте `unique_word_count`, сохранив существующие поля. Затем:

```bat
docker compose up -d --build --no-deps analysis
docker compose logs --tail=30 analysis
```

Повторите анализ через UI/Swagger: новое поле появится в JSON результата. Пересобирать frontend/API/worker для такого добавления поля не нужно. Если изменили задачи в `backend/tasks.py`, пересоберите и API, и worker:

```bat
docker compose up -d --build --no-deps api worker
```

## Автоматическая проверка работающего стенда

Для проверки статики, SPA-маршрута, отсутствующих ресурсов и прокси документации выполните с хоста:

```bat
python check_web.py
```

Без Python на хосте проверку можно выполнить внутри API-контейнера, обращаясь к Caddy по внутреннему имени:

```bat
docker compose cp check_web.py api:/tmp/check_web.py
docker compose exec api python /tmp/check_web.py --url http://caddy
```

`check_demo.py` использует только стандартную библиотеку Python. Если Python на хосте не установлен, его можно выполнить внутри контейнера API:

```bat
docker compose cp check_demo.py api:/tmp/check_demo.py
docker compose exec api python /tmp/check_demo.py --url http://127.0.0.1:8000
```

Или с хоста: `python check_demo.py` — по умолчанию запросы проходят через Caddy на :5174. Проверка напрямую через API: `python check_demo.py --url http://127.0.0.1:8008`. Скрипт проверяет CRUD, валидацию, прямой анализ, BackgroundTasks, Celery и опрос результатов; созданную запись удаляет. Для проверки сценария с остановленным worker выполните отдельный параметр:

```bat
python check_demo.py --worker-cycle
```

Последняя команда управляет **только worker этого Compose-проекта** через Docker CLI: останавливает, ставит задание, подтверждает ожидание, запускает и дожидается результата. Запускайте из папки проекта с Docker CLI на хосте. В конце worker восстанавливается даже при ошибке проверки.

## Завершение и полезные файлы

```bat
docker compose down
```

`compose.yaml` — сеть и зависимости; `frontend/Dockerfile` — сборка React и образ Caddy; `frontend/Caddyfile` — статика, SPA fallback и reverse proxy; `backend/catalog.py` и `database.py` — CRUD; `backend/main.py` — три режима анализа; `backend/tasks.py` — Celery; `analysis/main.py` — независимый алгоритм; `frontend/src/App.jsx` — UI и polling. В каждом сервисе с собственным кодом есть Dockerfile и .dockerignore, для npm зафиксирован package-lock.json.

[Caddy: SPA и reverse proxy](https://caddyserver.com/docs/caddyfile/patterns#single-page-apps-spas) · [Docker multi-stage build](https://docs.docker.com/build/building/multi-stage/) · [Compose и готовность сервисов](https://docs.docker.com/compose/how-tos/startup-order/) · [Compose networking](https://docs.docker.com/compose/how-tos/networking/) · [Celery + Redis](https://docs.celeryq.dev/en/stable/getting-started/backends-and-brokers/redis.html) · [FastAPI BackgroundTasks](https://fastapi.tiangolo.com/tutorial/background-tasks/).
