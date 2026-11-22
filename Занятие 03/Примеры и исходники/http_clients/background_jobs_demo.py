"""Запустить фоновый расчёт и наблюдать за его состоянием через HTTP."""
from time import monotonic, sleep

import httpx


def main() -> None:
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=5) as client:
        started = monotonic()
        response = client.post("/api/demo/statistics-jobs")
        response.raise_for_status()
        print(f"{monotonic() - started:5.2f} с · POST {response.status_code} · {response.json()}", flush=True)
        status_url = response.headers["Location"]

        while monotonic() - started < 15:
            response = client.get(status_url)
            response.raise_for_status()
            job = response.json()
            print(f"{monotonic() - started:5.2f} с · GET {response.status_code} · {job['status']}", flush=True)
            if job["status"] == "completed":
                print("Статистика каталога:", job["result"])
                return
            if job["status"] == "failed":
                raise SystemExit("Фоновая задача завершилась ошибкой. Проверьте терминал FastAPI.")
            sleep(1)

        raise SystemExit("За 15 секунд задача не завершилась.")


if __name__ == "__main__":
    main()
