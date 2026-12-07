# 08 — Каталог публикаций: PostgreSQL как отдельный процесс (без Docker)

Этот проект повторяет приложение **№ 03 (React + FastAPI + SQLite)**, но вместо файла SQLite используется **запущенный на этом же компьютере сервер PostgreSQL**. Мы не изучаем контейнеры и не разворачиваем сервис в интернете.

**Что увидим:** FastAPI и PostgreSQL — разные процессы ОС. Python выполняет `psycopg.connect(...)` по TCP (`127.0.0.1:5432`), а SQL исполняется в PostgreSQL. Реакт получает тот же HTTP API, что и в примере № 03. Нужны установленный PostgreSQL, Python 3.11+, Node.js/npm.

## 1. Установить и запустить локальный PostgreSQL

PostgreSQL устанавливается как обычная программа, независимо от FastAPI. Официальные инструкции: https://www.postgresql.org/download/ .

**Windows.** Установите PostgreSQL по установщику с официальной страницы (можно оставить порт **5432**); запомните пароль администратора `postgres`. Вместе с сервером доступен **pgAdmin** (графическое управление) и `psql` (командная строка). После установки сервер обычно работает как служба Windows. Проверить через приложение **«Службы»** (`services.msc`), найдите службу с названием `postgresql-x64-...`, состояние «Выполняется». Если `psql` не находится в PATH, откройте **SQL Shell (psql)** через меню «Пуск» или Query Tool в pgAdmin.

**macOS.** Установите PostgreSQL с https://www.postgresql.org/download/macosx/ (например, Postgres.app; запустите приложение, затем используйте `psql`) либо установленный через Homebrew сервер (`brew services start postgresql@17`, если установлена именно эта версия; подставьте свою). Команда `psql -d postgres` обычно подключается от локального администратора, созданного при установке.

**Linux Ubuntu/Debian.** `sudo apt install postgresql postgresql-client`, затем `sudo systemctl start postgresql`; для административной консоли используйте `sudo -u postgres psql`.

Для Windows в `psql` можно подключиться к административной базе: `psql -h 127.0.0.1 -U postgres -d postgres` (с паролем, выбранным при установке). macOS/Linux способы подключения описаны выше.

## 2. Создать учебного пользователя и БД (выполнить один раз)

В окне **psql** под администратором или в **Query Tool** pgAdmin, подключённом к базе `postgres`, выполните последовательно:

```sql
CREATE USER course WITH PASSWORD 'course_dev_only';
CREATE DATABASE publications OWNER course;
```

Если роль или база уже существует, повторно создавать её не нужно. Это **учебный пароль, только для локальной машины**. Доступ к серверу не открывайте наружу. PostgreSQL самостоятельно хранит файлы данных в своём *data directory*, не в `backend/`.

Проверить соединение в **другом терминале** (будет запрошен пароль `course_dev_only`):

```bash
psql -h 127.0.0.1 -p 5432 -U course -d publications -c "SELECT current_database(), pg_backend_pid();"
```

Если `psql` в Windows не находится, можно использовать SQL Shell (psql) или pgAdmin для тех же запросов. Запрос `pg_backend_pid()` возвращает PID **серверного процесса, выполняющего конкретное соединение** PostgreSQL. Это не PID Python.

## 3. Запустить FastAPI в отдельном терминале

Войти в **`08_fastapi_postgresql_catalog/backend`**:

```bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8008
```

При первом старте FastAPI создаёт таблицу `publications` внутри PostgreSQL и добавляет пять записей, если таблица пуста. По умолчанию в `main.py` указан локальный URL:

```python
postgresql://course:course_dev_only@127.0.0.1:5432/publications
```

При других настройках используйте переменную окружения `DATABASE_URL` (например, в Anaconda Prompt: `set "DATABASE_URL=postgresql://course:пароль@127.0.0.1:5432/publications"`; в macOS/Linux: `export DATABASE_URL='postgresql://course:пароль@127.0.0.1:5432/publications'`). Для реальных проектов пароль нельзя хранить в коде.

Открыть **http://127.0.0.1:8008/docs** и **http://127.0.0.1:8008/api/db-info**. Во втором ответе — версия PostgreSQL, имя базы и PID postgres-процесса для данного соединения. Если БД остановлена, FastAPI не сможет начать работу: это ключевое отличие от SQLite, не требующего отдельного сервера.

## 4. Запустить React в третьем терминале

Откройте папку [общего React-клиента](../03_react_fastapi_catalog/frontend/). Если зависимости уже установлены для SQLite, выполните только `npm run dev:postgres`.

```bash
npm ci
npm run dev:postgres
```

Открыть **http://127.0.0.1:5174/**. Добавить публикацию, найти её, удалить. React отправляет HTTP на порт **8008**. Используется тот же React-клиент и тот же контракт API. Режим `dev:postgres` направляет прокси Vite к FastAPI на порту 8008.

## Короткая демонстрация для лекции (3–4 минуты)

1. Открыть № 03 (SQLite, `sqlite3.connect(файл)`), затем № 08 (`psycopg.connect(...)`). Показать, что обе программы выполняют SQL, но PostgreSQL — **другой процесс**.
2. В № 08 открыть `/api/db-info`; затем в отдельной консоли `psql` выполнить `SELECT pg_backend_pid(), count(*) FROM publications;` — запросы обслуживает сервер PostgreSQL.
3. Добавить запись в React. В `psql` выполнить `SELECT id, title, year FROM publications ORDER BY id DESC LIMIT 5;` — второй клиент видит то же хранилище, без чтения файлов Python.
4. Остановить Uvicorn (`Ctrl+C`), проверить, что PostgreSQL продолжает работать и записи доступны из `psql`. Снова запустить Uvicorn: записи остаются.
5. Для контраста остановить **только PostgreSQL** через «Службы» (Windows), Postgres.app (macOS) или `systemctl` (Linux) и показать ошибку подключения в FastAPI. Затем сразу запустить PostgreSQL снова.

**Различие:** при SQLite API вызывает библиотеку, которая работает с файлом; при PostgreSQL API подключается к отдельному серверу, который может обслуживать много приложений и подключений, управляет ролями и конкурентными транзакциями. SQLite тоже поддерживает транзакции! Сравнение не означает, что PostgreSQL всегда быстрее.

## Где искать код

| Файл | Что показывает |
|---|---|
| `backend/main.py` | FastAPI и Pydantic, `psycopg.connect`, SQL, транзакции, `/api/db-info` |
| `backend/requirements.txt` | Python-драйвер `psycopg` |
| [Общий React-клиент](../03_react_fastapi_catalog/frontend/src/App.tsx) | Интерфейс на `:5174` в режиме `dev:postgres`, с типами OpenAPI для маршрутов каталога |
| `test_api.py` | API-тесты с работающей БД |

Для [проверки повторного POST](../03_react_fastapi_catalog/README.md#повтор-post-после-таймаута) используйте тот же пример с портом **8008**. PostgreSQL сохраняет ключ и публикацию в одной транзакции.

**Проверка тестов** (после запуска PostgreSQL и FastAPI): `python -m pip install -r requirements-test.txt` и `python -m pytest -q` из корня проекта.

**Порты:** PostgreSQL **5432**; FastAPI **8008**; React **5174**. Одновременно могут работать пример № 03 и № 08. Транзакции SQLite показывает [консольный пример](../../transactions/demo.py).

**Ограничение:** учебный API без авторизации; SQL-пользователь `course` и пароль заданы только для локальной демонстрации. Не размещайте этот пример публично и не используйте пароль в других системах.

Источник: https://www.postgresql.org/download/ · https://www.psycopg.org/psycopg3/docs/basic/usage.html
