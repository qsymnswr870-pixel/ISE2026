import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from accounts import Account, DATABASE_PATH
from pricing import DEPOSIT_CNY, OVERDUE_AFTER_SECONDS, PURCHASE_AT_SECONDS, rental_fee_cny
from stations import find_station_by_qr, stations_by_distance


def initialize_rentals(path: Path = DATABASE_PATH) -> None:
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS rentals (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL REFERENCES accounts(username),
                power_bank_id TEXT NOT NULL REFERENCES power_banks(id),
                pickup_station_id INTEGER NOT NULL REFERENCES stations(id),
                return_station_id INTEGER REFERENCES stations(id),
                started_at INTEGER NOT NULL,
                closed_at INTEGER CHECK (closed_at >= started_at),
                deposit_cny INTEGER NOT NULL CHECK (deposit_cny > 0),
                fee_cny INTEGER CHECK (fee_cny BETWEEN 0 AND deposit_cny),
                refund_cny INTEGER CHECK (refund_cny BETWEEN 0 AND deposit_cny),
                status TEXT NOT NULL CHECK (status IN ('Active', 'Overdue', 'Returned', 'Purchased')),
                CHECK ((closed_at IS NULL) = (status IN ('Active', 'Overdue'))),
                CHECK ((return_station_id IS NOT NULL) = (status = 'Returned')),
                CHECK ((fee_cny IS NULL) = (closed_at IS NULL)),
                CHECK ((refund_cny IS NULL) = (closed_at IS NULL)),
                CHECK (fee_cny + refund_cny = deposit_cny)
            )
            """
        )
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS one_open_rental_per_user ON rentals(username) WHERE closed_at IS NULL"
        )
        connection.execute(
            "CREATE UNIQUE INDEX IF NOT EXISTS one_open_rental_per_bank ON rentals(power_bank_id) WHERE closed_at IS NULL"
        )


def refresh_open_rentals(connection: sqlite3.Connection, now: int, username: str | None = None) -> None:
    """Persist time-driven changes inside the caller's transaction."""
    purchases = connection.execute(
        """
        UPDATE rentals
        SET status = 'Purchased', closed_at = started_at + ?, fee_cny = ?, refund_cny = 0
        WHERE closed_at IS NULL AND started_at <= ? AND (? IS NULL OR username = ?)
        RETURNING power_bank_id
        """,
        (PURCHASE_AT_SECONDS, DEPOSIT_CNY, now - PURCHASE_AT_SECONDS, username, username),
    ).fetchall()
    connection.executemany(
        "UPDATE power_banks SET status = 'Sold', station_id = NULL WHERE id = ?",
        purchases,
    )
    connection.execute(
        """
        UPDATE rentals SET status = 'Overdue'
        WHERE status = 'Active' AND started_at < ? AND (? IS NULL OR username = ?)
        """,
        (now - OVERDUE_AFTER_SECONDS, username, username),
    )


@dataclass(frozen=True)
class RentalResult:
    message: str
    rental_id: int | None = None


def start_rental(
    account: Account,
    qr_code: str,
    now: int,
    path: Path = DATABASE_PATH,
    *,
    simulate_deposit_failure: bool = False,
) -> RentalResult:
    if account.role != "User":
        return RentalResult("Sign in as a User to rent a power bank.")

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        station = find_station_by_qr(connection, qr_code)
        if station is None:
            return RentalResult("Invalid or unknown station QR code.")

        refresh_open_rentals(connection, now, account.username)
        open_rental = connection.execute(
            "SELECT 1 FROM rentals WHERE username = ? AND closed_at IS NULL",
            (account.username,),
        ).fetchone()
        if open_rental:
            return RentalResult("You already have an open rental.")

        bank = connection.execute(
            """
            SELECT id FROM power_banks
            WHERE station_id = ? AND status = 'Available'
            ORDER BY id LIMIT 1
            """,
            (station.id,),
        ).fetchone()
        if bank is None:
            return RentalResult(f"No power banks available at {station.name}.")
        if simulate_deposit_failure:
            return RentalResult("Simulated deposit charge failed. Please try again.")

        # The simulated charge has no external side effects. Save it with the rental and stock update.
        power_bank_id = bank[0]
        rental = connection.execute(
            """
            INSERT INTO rentals
                (username, power_bank_id, pickup_station_id, started_at, deposit_cny, status)
            VALUES (?, ?, ?, ?, ?, 'Active')
            """,
            (account.username, power_bank_id, station.id, now, DEPOSIT_CNY),
        )
        connection.execute(
            "UPDATE power_banks SET station_id = NULL, status = 'Rented' WHERE id = ?",
            (power_bank_id,),
        )
        return RentalResult(
            f"Rental confirmed: {power_bank_id} from {station.name}. Deposit: {DEPOSIT_CNY} CNY.",
            rental.lastrowid,
        )


def return_rental(
    account: Account,
    qr_code: str,
    now: int,
    location: tuple[float, float],
    path: Path = DATABASE_PATH,
) -> RentalResult:
    if account.role != "User":
        return RentalResult("Sign in as a User to return a power bank.")

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        station = find_station_by_qr(connection, qr_code)
        if station is None:
            return RentalResult("Invalid or unknown station QR code.")

        refresh_open_rentals(connection, now, account.username)
        rental = connection.execute(
            """
            SELECT id, power_bank_id, started_at, deposit_cny, status
            FROM rentals WHERE username = ? ORDER BY id DESC LIMIT 1
            """,
            (account.username,),
        ).fetchone()
        if rental is None:
            return RentalResult("You have no rental to return.")

        rental_id, power_bank_id, started_at, deposit, status = rental
        if status == "Purchased":
            return RentalResult("Return rejected: the rental reached 99 CNY and the power bank was purchased.")
        if status == "Returned":
            return RentalResult("This power bank has already been returned.")

        if station.free_slots <= 0:
            alternative = next(
                (candidate for candidate, _ in stations_by_distance(connection, location) if candidate.free_slots > 0),
                None,
            )
            if alternative is None:
                return RentalResult(f"{station.name} is full. No free return slots are available. Your rental stays open.")
            return RentalResult(
                f"{station.name} is full. Try {alternative.name} ({alternative.qr_code}). Your rental stays open."
            )

        final_fee = rental_fee_cny(now - started_at)
        refund = deposit - final_fee
        # The refund is simulated. Save the settlement and inventory change together.
        connection.execute(
            """
            UPDATE rentals
            SET return_station_id = ?, closed_at = ?, fee_cny = ?, refund_cny = ?, status = 'Returned'
            WHERE id = ?
            """,
            (station.id, now, final_fee, refund, rental_id),
        )
        connection.execute(
            "UPDATE power_banks SET station_id = ?, status = 'Available' WHERE id = ?",
            (station.id, power_bank_id),
        )
        return RentalResult(
            f"Returned at {station.name}. Fee: {final_fee} CNY. Simulated refund: {refund} CNY.",
            rental_id,
        )



@dataclass(frozen=True)
class RentalRecord:
    id: int
    username: str
    power_bank_id: str
    status: str
    started_at: int
    closed_at: int | None
    fee_cny: int
    refund_cny: int | None


def rental_history(
    account: Account, now: int, path: Path = DATABASE_PATH, *, overdue_only: bool = False
) -> list[RentalRecord]:
    if account.role not in ("User", "Admin"):
        raise PermissionError("Sign in to view rental records.")
    if overdue_only and account.role != "Admin":
        raise PermissionError("Only an Admin can filter all overdue rentals.")

    username = account.username if account.role == "User" else None
    with closing(sqlite3.connect(path)) as connection, connection:
        refresh_open_rentals(connection, now, username)
        rows = connection.execute(
            """
            SELECT id, username, power_bank_id, status, started_at, closed_at, fee_cny, refund_cny
            FROM rentals
            WHERE (? IS NULL OR username = ?) AND (? = 0 OR status = 'Overdue')
            ORDER BY id DESC
            """,
            (username, username, overdue_only),
        ).fetchall()
    return [
        RentalRecord(
            rental_id, owner, bank, status, started, closed,
            rental_fee_cny(now - started) if fee is None else fee, refund,
        )
        for rental_id, owner, bank, status, started, closed, fee, refund in rows
    ]
