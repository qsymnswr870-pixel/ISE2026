import sqlite3
import time
from contextlib import closing
from pathlib import Path

from accounts import DATABASE_PATH

TEST_DATABASE_PATH = DATABASE_PATH.with_name("powerbank-test.sqlite3")


class RentalClock:
    def __init__(self, path: Path, *, test_mode: bool = False) -> None:
        self.path = path
        self.test_mode = test_mode
        if not test_mode:
            return
        with closing(sqlite3.connect(path)) as connection, connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS simulated_clock (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    timestamp INTEGER NOT NULL
                )
                """
            )
            connection.execute(
                "INSERT OR IGNORE INTO simulated_clock (id, timestamp) VALUES (1, ?)",
                (int(time.time()),),
            )

    def now(self) -> int:
        if not self.test_mode:
            return int(time.time())
        with closing(sqlite3.connect(self.path)) as connection:
            return connection.execute("SELECT timestamp FROM simulated_clock WHERE id = 1").fetchone()[0]

    def advance(self, seconds: int) -> int:
        if not self.test_mode or seconds <= 0:
            raise ValueError("Advance the simulated clock with a positive duration in test mode.")
        with closing(sqlite3.connect(self.path)) as connection, connection:
            return connection.execute(
                "UPDATE simulated_clock SET timestamp = timestamp + ? WHERE id = 1 RETURNING timestamp",
                (seconds,),
            ).fetchone()[0]
