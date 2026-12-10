import math
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from accounts import Account
from rentals import refresh_open_rentals
from stations import Station, find_station_by_qr


@dataclass(frozen=True)
class PowerBankRecord:
    id: str
    status: str
    station_code: str | None
    station_name: str | None


def require_admin(account: Account) -> None:
    if account.role != "Admin":
        raise PermissionError("Sign in as an Admin to manage inventory.")


def inventory_snapshot(
    account: Account, now: int, path: Path
) -> tuple[list[Station], list[PowerBankRecord]]:
    require_admin(account)
    with closing(sqlite3.connect(path)) as connection, connection:
        refresh_open_rentals(connection, now)
        stations = [
            Station(*row) for row in connection.execute(
                "SELECT * FROM station_availability ORDER BY name, id"
            )
        ]
        banks = [
            PowerBankRecord(*row) for row in connection.execute(
                """
                SELECT power_banks.id, power_banks.status, stations.qr_code, stations.name
                FROM power_banks LEFT JOIN stations ON stations.id = power_banks.station_id
                ORDER BY power_banks.id
                """
            )
        ]
    return stations, banks


def save_station(
    account: Account, path: Path, station_id: int | None,
    name: str, qr_code: str, capacity: int, x_km: float, y_km: float,
) -> None:
    require_admin(account)
    name, qr_code = name.strip(), qr_code.strip().upper()
    if not name or not qr_code:
        raise ValueError("Station name and QR code are required.")
    if capacity < 0 or capacity > 2**63 - 1:
        raise ValueError("Enter a valid non-negative station capacity.")
    if not math.isfinite(x_km) or not math.isfinite(y_km):
        raise ValueError("Enter finite numbers for both coordinates.")

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        existing_code = find_station_by_qr(connection, qr_code)
        if existing_code is not None and existing_code.id != station_id:
            raise ValueError("This station QR code is already in use.")

        fields = (name, qr_code, capacity, x_km, y_km)
        if station_id is None:
            connection.execute(
                "INSERT INTO stations (name, qr_code, capacity, x_km, y_km) VALUES (?, ?, ?, ?, ?)",
                fields,
            )
            return

        occupancy = connection.execute(
            "SELECT available_banks FROM station_availability WHERE id = ?", (station_id,)
        ).fetchone()
        if occupancy is None:
            raise ValueError("Station record was not found.")
        if capacity < occupancy[0]:
            raise ValueError(f"Capacity cannot be below the {occupancy[0]} occupied slots.")
        connection.execute(
            "UPDATE stations SET name=?, qr_code=?, capacity=?, x_km=?, y_km=? WHERE id=?",
            (*fields, station_id),
        )


def save_power_bank(
    account: Account, path: Path, power_bank_id: str, station_code: str, *, add: bool
) -> None:
    require_admin(account)
    power_bank_id = power_bank_id.strip().upper()
    if not power_bank_id:
        raise ValueError("Power bank ID is required.")

    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        station = find_station_by_qr(connection, station_code)
        if station is None:
            raise ValueError("Enter a valid station QR code.")
        bank = connection.execute(
            "SELECT station_id, status FROM power_banks WHERE id = ?", (power_bank_id,)
        ).fetchone()

        if add and bank is not None:
            raise ValueError("This power bank ID already exists.")
        if not add:
            if bank is None:
                raise ValueError("Power bank record was not found.")
            if bank[1] != "Available":
                raise ValueError("A rented or sold power bank cannot be moved or made available.")
            if bank[0] == station.id:
                return

        if station.free_slots <= 0:
            raise ValueError(f"{station.name} is full. Choose a station with a free slot.")
        if add:
            connection.execute(
                "INSERT INTO power_banks (id, station_id, status) VALUES (?, ?, 'Available')",
                (power_bank_id, station.id),
            )
        else:
            connection.execute(
                "UPDATE power_banks SET station_id = ? WHERE id = ?", (station.id, power_bank_id)
            )
