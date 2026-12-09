import hashlib
import hmac
import secrets
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

DATABASE_PATH = Path(__file__).with_name("powerbank.sqlite3")
HASH_ITERATIONS = 600_000
DEMO_ACCOUNTS = (
    ("user", "UserDemo123!", "User"),
    ("admin", "AdminDemo123!", "Admin"),
)


@dataclass(frozen=True)
class Account:
    username: str
    role: str


def password_hash(password: str, salt: bytes, iterations: int) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)


def initialize_database(path: Path = DATABASE_PATH) -> None:
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS accounts (
                username TEXT PRIMARY KEY,
                role TEXT NOT NULL CHECK (role IN ('User', 'Admin')),
                password_salt BLOB NOT NULL,
                password_hash BLOB NOT NULL,
                hash_iterations INTEGER NOT NULL
            )
            """
        )
        for username, password, role in DEMO_ACCOUNTS:
            exists = connection.execute(
                "SELECT 1 FROM accounts WHERE username = ?", (username,)
            ).fetchone()
            if exists:
                continue
            salt = secrets.token_bytes(16)
            connection.execute(
                """
                INSERT OR IGNORE INTO accounts
                    (username, role, password_salt, password_hash, hash_iterations)
                VALUES (?, ?, ?, ?, ?)
                """,
                (username, role, salt, password_hash(password, salt, HASH_ITERATIONS), HASH_ITERATIONS),
            )


def authenticate(username: str, password: str, path: Path = DATABASE_PATH) -> Account | None:
    with closing(sqlite3.connect(path)) as connection:
        row = connection.execute(
            """
            SELECT username, role, password_salt, password_hash, hash_iterations
            FROM accounts
            WHERE username = ?
            """,
            (username.strip().lower(),),
        ).fetchone()

    if row is None:
        return None

    stored_username, role, salt, expected_hash, iterations = row
    if not hmac.compare_digest(password_hash(password, salt, iterations), expected_hash):
        return None
    return Account(stored_username, role)
