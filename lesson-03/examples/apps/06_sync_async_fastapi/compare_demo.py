"""Измерить три ожидания внутри одного запроса двумя способами."""
import argparse

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description="Сравнение последовательных и конкурентных ожиданий")
    parser.add_argument("--seconds", type=float, default=1, help="0..5 секунд на операцию")
    args = parser.parse_args()
    if not 0 <= args.seconds <= 5:
        parser.error("--seconds должен быть между 0 и 5")

    with httpx.Client(base_url="http://127.0.0.1:8001", timeout=20) as client:
        for mode in ("sync", "async"):
            response = client.get(f"/api/demo/{mode}", params={"seconds": args.seconds})
            response.raise_for_status()
            result = response.json()
            print(f"{mode:5s} | {result['operations']} ожидания | {result['elapsed_seconds']:.2f} с")


if __name__ == "__main__":
    main()
