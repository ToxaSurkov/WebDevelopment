# 02. Готовый контейнер и собственный Dockerfile

Docker Desktop должен быть запущен в режиме Linux containers. Команды ниже — однострочные, подходят для Anaconda Prompt, PowerShell и bash. Закройте NGINX первого примера, использующий :8080.

## Готовый NGINX

```bat
docker pull nginx:alpine
docker run -d --name lesson04-nginx -p 127.0.0.1:8080:80 nginx:alpine
docker ps
docker logs lesson04-nginx
```

Открыть [127.0.0.1:8080](http://127.0.0.1:8080). Это стандартная стартовая страница NGINX. Внутри контейнера порт 80; на компьютере — 8080. Затем:

```bat
docker stop lesson04-nginx
docker rm lesson04-nginx
```

Обновить страницу после stop — она не открывается. Повторный run требует удалить старый контейнер или выбрать другое имя.

## Собственный FastAPI

```bat
cd /d "C:\Users\toxayoga\WebDev\Занятие 04\Примеры и исходники\apps\02_docker_fastapi"
docker build -t course-api:1 .
docker run --rm --name lesson04-api -p 127.0.0.1:8000:8000 course-api:1
```

В другом окне:

```bat
curl.exe http://127.0.0.1:8000/health
docker logs lesson04-api
docker image ls
```

Открыть [Swagger](http://127.0.0.1:8000/docs). `/health` возвращает status, имя контейнера и PID процесса. Dockerfile: `RUN` устанавливает библиотеки при сборке, `CMD` запускает Uvicorn в контейнере. Нативный Python на компьютере не используется. Для изменения кода пересоберите образ.

Остановка — Ctrl+C в окне run; `--rm` удалит контейнер. Чтобы показать переназначение порта, повторить запуск:

```bat
docker run --rm --name lesson04-api -p 127.0.0.1:8012:8000 course-api:1
```

Теперь [health на :8012](http://127.0.0.1:8012/health), а Uvicorn внутри всё ещё слушает :8000. Остановить через Ctrl+C перед следующим примером.

В macOS/Linux заменить `cd /d` на `cd`, `curl.exe` на `curl`. Остальные команды одинаковы.
