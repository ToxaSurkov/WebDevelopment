# Один сервер — разные HTTP-клиенты

В **Anaconda Prompt** на Windows:

```bat
curl.exe -i http://127.0.0.1:8000/api/publications
curl.exe -i --get http://127.0.0.1:8000/api/publications --data-urlencode "q=AI" --data "year=2026"
curl.exe -i -X POST http://127.0.0.1:8000/api/publications -H "Content-Type: application/json" -d "{\"title\":\"New publication\",\"year\":2026,\"topic\":\"API\"}"
curl.exe -i http://127.0.0.1:8000/api/publications/999999
```

В терминале macOS/Linux:

```bash
curl -i http://127.0.0.1:8000/api/publications
curl -i --get http://127.0.0.1:8000/api/publications --data-urlencode 'q=визуализация' --data 'year=2025'
curl -i -X POST http://127.0.0.1:8000/api/publications -H 'Content-Type: application/json' -d '{"title":"Новое исследование","year":2026,"topic":"Разработка"}'
curl -i http://127.0.0.1:8000/api/publications/99999
```

Создание через `POST` вернёт статус **201** и JSON. Если в теле указать `"year":100`, сервер вернёт **422**. Чтобы удалить созданную запись, возьмите `id` из ответа и отправьте `DELETE /api/publications/{id}`. Ожидается **204** с пустым телом.
