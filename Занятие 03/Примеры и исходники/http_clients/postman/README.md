# Тесты каталога в Postman

1. Запустите [FastAPI-каталог с SQLite](../../apps/03_react_fastapi_catalog/README.md#запуск) на порту 8000.
2. В Postman выберите **Import** и откройте [коллекцию](catalog.postman_collection.json).
3. Откройте первый GET и нажмите **Send**. В **Test Results** появятся проверки статуса и JSON.
4. Откройте **Scripts → Post-response**, чтобы увидеть `pm.test` и `pm.expect`.
5. В меню коллекции выберите **Run collection** и запустите семь запросов по порядку.
   POST сохранит `publication_id`. Остальные запросы изменят и удалят созданную запись.

При другом порте измените переменную коллекции `base_url`. Для локального API можно использовать
настольный Postman или веб-версию с Desktop Agent. Из терминала ту же коллекцию запускает Newman:

    npx --yes newman run catalog.postman_collection.json
