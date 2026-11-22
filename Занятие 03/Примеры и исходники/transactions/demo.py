"""Сравнить два сохранения CSV с одной транзакцией SQLite."""
import csv
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

INITIAL = {"А": 100, "Б": 100}
TRANSFER = 20


class SimulatedFailure(Exception):
    """Сбой после списания со счёта А."""


def write_csv(path: Path, balances: dict[str, int]) -> None:
    with path.open("w", encoding="utf-8", newline="") as file:
        csv.writer(file).writerows(balances.items())


def read_csv(path: Path) -> dict[str, int]:
    with path.open(encoding="utf-8", newline="") as file:
        return {name: int(balance) for name, balance in csv.reader(file)}


def transfer_csv(path: Path, fail: bool) -> None:
    balances = read_csv(path)
    balances["А"] -= TRANSFER
    write_csv(path, balances)
    if fail:
        raise SimulatedFailure("Сбой до зачисления на счёт Б")
    balances["Б"] += TRANSFER
    write_csv(path, balances)


def transfer_sqlite(conn: sqlite3.Connection, fail: bool) -> None:
    with conn:  # COMMIT при успехе, ROLLBACK при исключении
        conn.execute("BEGIN")
        conn.execute("UPDATE accounts SET balance = balance - ? WHERE name = 'А'", (TRANSFER,))
        if fail:
            raise SimulatedFailure("Сбой до зачисления на счёт Б")
        conn.execute("UPDATE accounts SET balance = balance + ? WHERE name = 'Б'", (TRANSFER,))


def show(label: str, balances: dict[str, int]) -> None:
    print(f"{label}: А = {balances['А']}, Б = {balances['Б']}, всего = {sum(balances.values())}")


def main() -> None:
    with TemporaryDirectory() as folder:
        csv_path = Path(folder) / "accounts.csv"
        db_path = Path(folder) / "accounts.sqlite3"
        show("До перевода", INITIAL)
        write_csv(csv_path, INITIAL)
        try:
            transfer_csv(csv_path, fail=True)
        except SimulatedFailure:
            show("CSV после сбоя", read_csv(csv_path))

        with closing(sqlite3.connect(db_path)) as conn:
            with conn:
                conn.execute("CREATE TABLE accounts (name TEXT PRIMARY KEY, balance INTEGER NOT NULL)")
                conn.executemany("INSERT INTO accounts VALUES (?, ?)", INITIAL.items())

            try:
                transfer_sqlite(conn, fail=True)
            except SimulatedFailure:
                show("SQLite после сбоя", dict(conn.execute("SELECT * FROM accounts")))

            transfer_sqlite(conn, fail=False)
            show("SQLite после успешного перевода", dict(conn.execute("SELECT * FROM accounts")))


if __name__ == "__main__":
    main()
