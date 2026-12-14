# Занятие 04. Веб-серверы, Docker Compose и фоновые задачи

Примеры идут в порядке двух лекций: сначала веб-серверы **без Docker**, затем контейнер, затем каталог из шести сервисов. Команды для Windows выполняются в **Anaconda Prompt**. Для серверов без Docker нужны отдельные окна; остановка — **Ctrl+C**.

| Порядок | Пример | Что показать | Адрес |
| --- | --- | --- | --- |
| 1 | [Веб-серверы без Docker](apps/01_web_servers/README.md) | Vite → сборка → FastAPI StaticFiles → NGINX/Caddy, SPA fallback и отказ API | Vite :5174, FastAPI :8008, NGINX :8080, Caddy :8081 |
| 2 | [Первый контейнер и Dockerfile](apps/02_docker_fastapi/README.md) | Готовый NGINX, собственный образ FastAPI, порты хоста и контейнера | NGINX :8080, FastAPI :8000 |
| 3 | [Каталог в Compose](apps/03_compose_catalog/README.md) | Caddy + React-сборка + FastAPI + PostgreSQL + Analysis API + Redis + Celery worker | Каталог :5174, Swagger :8008 |

## Презентации

1. [Веб-серверы и размещение frontend](https://docs.google.com/presentation/d/1kgY8Do9Ie86AeJuO5xYolPYpooAJ-qPniRh32clyulU/edit?usp=drivesdk) — первая часть, без Docker.
2. [Docker, Compose, Redis и Celery](https://docs.google.com/presentation/d/18teDEogzKpl1GyFqhiXq1IRF8GVQtLQlDiZMkKuGR34/edit?usp=drivesdk) — контейнеры и фоновые задачи.

Доступ к презентациям пока ограничен; для студентов он будет открыт перед занятием.

## Подготовить заранее

Для примера 1 используйте `apps/01_web_servers/environment.yml`: одна conda-среда содержит Python 3.12, Node.js 22 и Caddy. Windows NGINX устанавливается скриптом в эту же среду. PostgreSQL необязателен: по умолчанию используется SQLite. Подробные команды установки и запуска — в README примера.

Для примеров 2–3 нужен запущенный **Docker Desktop в режиме Linux containers** и Compose v2. Устанавливать Python, Node.js, Redis, Celery или PostgreSQL на хост для них не требуется. В терминале должны работать:

```bat
docker version
docker compose version
```

В `docker version` должны быть и Client, и Server. Одна команда `docker --version` не проверяет доступность Engine. Первая загрузка образов и сборка требуют интернета; выполните их до занятия.

## Самый короткий запуск итогового проекта

```bat
cd /d "C:\Users\toxayoga\WebDev\lesson-04\examples\apps\03_compose_catalog"
docker compose up -d --build --wait
docker compose ps
```

Открыть [каталог](http://127.0.0.1:5174) и [Swagger UI через Caddy](http://127.0.0.1:5174/docs). React собирается в Docker, Caddy раздаёт готовую статику и проксирует API. После занятия выполнить `docker compose down` из той же папки. Тома с данными сохранятся.

**Порты переиспользуются между этапами.** Перед примером 2 остановите NGINX первого примера. Перед примером 3 остановите локальные Vite и Uvicorn первого примера. Не запускайте старые примеры занятия 3 на :5174/:8008 одновременно с Compose.

## Привязка к презентациям

Номера ниже — порядок слайдов в файле, без учёта заметок докладчика.

| Лекция и слайды | Код / эксперимент |
| --- | --- |
| Веб-серверы, 3–6 | `01_web_servers/frontend/vite.config.js`, `backend/main.py`: dev proxy и раздача dist |
| Веб-серверы, 11–18 | `nginx.conf.template`, `prepare_nginx.py`, `Caddyfile`: статика, proxy, SPA fallback |
| Веб-серверы, 21 | Остановить Uvicorn: HTML остаётся доступен через NGINX/Caddy, `/api/publications` получает 502 |
| Docker, 8–12 | `02_docker_fastapi/Dockerfile`, команды `docker run`, переназначение порта |
| Docker, 13–19 | `03_compose_catalog/compose.yaml`: db/api/caddy, DNS сервисов, healthcheck, volume |
| Docker, 21–24 | `analysis/main.py`, `backend/main.py`: прямой HTTP-вызов `/api/analyze` |
| Docker, 25–35 | `/api/background-jobs`, `backend/tasks.py`, `/api/jobs`, кнопки в React |
| Docker, 36–40 | Все шесть сервисов, остановка worker, отказы зависимостей, изменение алгоритма анализа |

Веб-серверы в первой части используют маленький каталог с тем же контрактом полей `id/title/year/topic`, что и занятие 3. Это самостоятельные учебные копии: код и данные предыдущих занятий не изменяются. Данные синтетические.
