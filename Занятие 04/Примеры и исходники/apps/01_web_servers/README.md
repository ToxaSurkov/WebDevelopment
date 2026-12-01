# 01. Кто раздаёт frontend: Vite, FastAPI, NGINX и Caddy

**Docker не нужен.** Одна React SPA, один API и несколько способов раздать готовую сборку. По умолчанию каталог хранится в SQLite (`backend/catalog.db`); ниже есть переключение на обычный локальный PostgreSQL.

## Один раз подготовить Python и frontend

В Anaconda Prompt создайте одну среду с Python, Node.js/npm и Caddy:

```bat
cd /d "C:\Users\toxayoga\WebDev\Занятие 04\Примеры и исходники\apps\01_web_servers"
conda env create -f environment.yml
conda activate webdevelopment-lesson4
python install_nginx.py
cd frontend
npm ci
npm run build
```

Все инструменты для Windows находятся внутри conda-среды: Python-библиотеки установлены через pip этой среды, Node.js и Caddy — через conda-forge. NGINX не имеет Windows-пакета в conda-forge: `install_nginx.py` скачивает официальный zip версии 1.28.0, проверяет SHA256 и распаковывает в `%CONDA_PREFIX%\Library\opt`. Системный PATH не изменяется.

Если эта среда уже создана, вместо create выполните из папки примера `conda env update -n webdevelopment-lesson4 -f environment.yml`, затем activate и остальные команды. В новом окне Anaconda Prompt каждый раз начинайте с `conda activate webdevelopment-lesson4`. Проверка: `python --version`, `node --version`, `npm --version`, `caddy version`.

Если имя пользователя содержит кириллицу, для Windows NGINX создайте среду с ASCII-путём: `conda env create -p C:\conda-envs\webdevelopment-lesson4 -f environment.yml` и активируйте её по этому полному пути. Остальные команды используют CONDA_PREFIX и от расположения среды не зависят.

В Linux/macOS этот же environment.yml устанавливает Python, Node.js и Caddy; NGINX устанавливается средствами ОС. React выполняется в браузере, Node.js нужен для разработки/сборки. `dist/` создаёт команда build.

## A. Vite dev server + Uvicorn

Окно A:

```bat
conda activate webdevelopment-lesson4
cd /d "C:\Users\toxayoga\WebDev\Занятие 04\Примеры и исходники\apps\01_web_servers\backend"
python -m uvicorn main:app --host 127.0.0.1 --port 8008
```

Окно B:

```bat
conda activate webdevelopment-lesson4
cd /d "C:\Users\toxayoga\WebDev\Занятие 04\Примеры и исходники\apps\01_web_servers\frontend"
npm run dev
```

Открыть [Vite :5174](http://127.0.0.1:5174). Vite раздаёт исходные модули и пересылает `/api/` на :8008. В DevTools посмотреть `/api/publications`: браузер обращается к :5174. CORS для этих относительных запросов не нужен.

## B. Готовая сборка через FastAPI

Остановить **только Vite** (Ctrl+C в окне B). Uvicorn из окна A уже раздаёт построенный `frontend/dist` через StaticFiles; Vite proxy здесь не участвует.

Открыть [FastAPI :8008](http://127.0.0.1:8008) и [Swagger](http://127.0.0.1:8008/docs). После изменения frontend нужно повторить `npm run build`. Если Uvicorn запустили до первой сборки, перезапустите его.

В `backend/main.py` все API-маршруты объявлены **до** `app.mount('/')`. Класс `SPAFiles` добавляет fallback на `index.html` для маршрутов React, например `/about`. Обычный `StaticFiles(html=True)` сам по себе не делает SPA fallback для произвольного пути.

## C. Caddy без Docker

Caddy уже установлен через environment.yml. Оставить Uvicorn работающим. В отдельном окне:

```bat
conda activate webdevelopment-lesson4
cd /d "C:\Users\toxayoga\WebDev\Занятие 04\Примеры и исходники\apps\01_web_servers"
caddy validate --config Caddyfile --adapter caddyfile
caddy run --config Caddyfile --adapter caddyfile
```

Открыть [Caddy :8081](http://127.0.0.1:8081). Порт отличается от слайда, чтобы Caddy и NGINX можно было сравнить одновременно. `handle` сохраняет `/api/`; `handle_path` удалил бы префикс. Локальная демонстрация использует HTTP. Для HTTPS и публичного домена потребуется отдельная конфигурация.

Остановка Caddy — Ctrl+C в его окне. В Linux/macOS из этой же папки: `caddy run --config Caddyfile --adapter caddyfile`.

## D. NGINX без Docker

`install_nginx.py` из шага подготовки уже поместил NGINX внутрь среды. Скрипт `prepare_nginx.py` копирует dist и создаёт полный конфиг и рабочие каталоги в `%CONDA_PREFIX%\var\webdev-lesson04-nginx`. Это позволяет запускать Windows NGINX при кириллице в пути репозитория.

```bat
conda activate webdevelopment-lesson4
cd /d "C:\Users\toxayoga\WebDev\Занятие 04\Примеры и исходники\apps\01_web_servers"
set "NGINX_HOME=%CONDA_PREFIX%\Library\opt\nginx-1.28.0"
set "NGINX_RUNTIME=%CONDA_PREFIX%\var\webdev-lesson04-nginx"
python prepare_nginx.py --nginx-dir "%NGINX_HOME%"
"%NGINX_HOME%\nginx.exe" -p "%NGINX_RUNTIME%/" -t -c nginx.conf
start "" /b "%NGINX_HOME%\nginx.exe" -p "%NGINX_RUNTIME%/" -c nginx.conf
```

После изменения frontend выполните `npm run build`, затем повторите `python prepare_nginx.py --nginx-dir "%NGINX_HOME%"`, чтобы обновить копию dist.

Открыть [NGINX :8080](http://127.0.0.1:8080). Остановка из этой же папки:

```bat
"%NGINX_HOME%\nginx.exe" -p "%NGINX_RUNTIME%/" -s quit -c nginx.conf
```

В Linux/macOS вместо генератора можно скопировать `nginx.conf.template` в отдельный конфиг, заменить `@DIST@`, `@MIME@`, `@LOGS@` на абсолютные пути и выполнить `nginx -t -c /полный/путь/nginx.conf`, затем `nginx -c /полный/путь/nginx.conf`. Для `@MIME@` обычно подходит `/etc/nginx/mime.types`. Убедитесь, что папка логов создана и доступна для записи.

## Эксперименты в браузере и curl

В Anaconda Prompt используйте `curl.exe` (в Linux/macOS — `curl`).

```bat
curl.exe -i http://127.0.0.1:8080/
curl.exe -i http://127.0.0.1:8080/api/publications
curl.exe -i http://127.0.0.1:8080/api/not-found
curl.exe -i http://127.0.0.1:8080/assets/missing.js
```

Первые два ответа — HTML и JSON со статусом 200; следующие — 404. Проверить те же адреса на :8081. Открыть `/about` и обновить страницу — SPA-маршрут остаётся доступен. Статика и запрос API должны отображаться отдельно в DevTools → Network.

Остановить Uvicorn. Через NGINX/Caddy HTML и JS продолжают загружаться, а `/api/publications` возвращает 502. В React нажать «Найти» — появится ошибка. Запустить Uvicorn снова и повторить поиск. Если остановить единственный Uvicorn в варианте B, недоступны и HTML, и API.

В `nginx.conf.template` сравнить `proxy_pass http://127.0.0.1:8008;` и вариант с `/` в конце. Во втором случае `/api/publications` превратится в `/publications`. Конфиг проекта сохраняет исходный URI.

## Тот же API с локальным PostgreSQL

Если PostgreSQL из занятия 3 уже запущен и в нём есть БД `publications` с пользователем `course`, остановить Uvicorn и перед запуском указать:

```bat
set "DATABASE_URL=postgresql+psycopg://course:course_dev_only@127.0.0.1:5432/publications"
python -m uvicorn main:app --host 127.0.0.1 --port 8008
```

Команды выполняются из `backend`. Используется существующая таблица публикаций; можно создать отдельную БД, чтобы не менять данные занятия 3. Вернуться к SQLite: остановить сервер, выполнить `set DATABASE_URL=` и запустить его снова. В Linux/macOS переменную задают через `export DATABASE_URL=...`, очищают через `unset DATABASE_URL`.

## Где смотреть код

- `frontend/vite.config.js` — proxy сервера разработки; конфиг не входит в dist.
- `backend/catalog.py` — HTTP-маршруты CRUD и валидация; `database.py` — SQLAlchemy и данные.
- `backend/main.py` — StaticFiles и fallback; `nginx.conf.template`, `Caddyfile` — раздача файлов и HTTP proxy.
- [NGINX proxy_pass](https://nginx.org/en/docs/http/ngx_http_proxy_module.html#proxy_pass) · [Caddy handle](https://caddyserver.com/docs/caddyfile/directives/handle) · [Vite static deploy](https://vite.dev/guide/static-deploy.html).
