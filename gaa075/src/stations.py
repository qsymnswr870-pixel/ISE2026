import math
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

from accounts import DATABASE_PATH

DEMO_LOCATIONS = {
    "Campus entrance": (0.0, 0.0),
    "Student residence": (1.2, 0.8),
}
DEMO_STATIONS = (
    (1, "Campus Gate", "ST-001", 4, 0.2, 0.0),
    (2, "Main Library", "ST-002", 2, 0.6, 0.2),
    (3, "Student Center", "ST-003", 3, 1.0, 0.7),
)
DEMO_POWER_BANKS = (
    ("PB-001", 1),
    ("PB-002", 1),
    ("PB-003", 2),
    ("PB-004", 2),
)


@dataclass(frozen=True)
class Station:
    id: int
    name: str
    qr_code: str
    x_km: float
    y_km: float
    available_banks: int
    free_slots: int

    def distance_from(self, location: tuple[float, float]) -> float:
        return math.hypot(self.x_km - location[0], self.y_km - location[1])


def initialize_stations(path: Path = DATABASE_PATH) -> None:
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS stations (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                qr_code TEXT NOT NULL UNIQUE,
                capacity INTEGER NOT NULL CHECK (capacity >= 0),
                x_km REAL NOT NULL,
                y_km REAL NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS power_banks (
                id TEXT PRIMARY KEY,
                station_id INTEGER REFERENCES stations(id),
                status TEXT NOT NULL CHECK (status IN ('Available', 'Rented', 'Sold')),
                CHECK ((status = 'Available') = (station_id IS NOT NULL))
            )
            """
        )
        connection.execute(
            """
            CREATE VIEW IF NOT EXISTS station_availability AS
            SELECT stations.id, stations.name, stations.qr_code, stations.x_km, stations.y_km,
                   COUNT(power_banks.id) AS available_banks,
                   stations.capacity - COUNT(power_banks.id) AS free_slots
            FROM stations
            LEFT JOIN power_banks ON power_banks.station_id = stations.id
            GROUP BY stations.id
            """
        )
        if connection.execute("SELECT 1 FROM stations LIMIT 1").fetchone() is None:
            connection.executemany(
                """
                INSERT INTO stations (id, name, qr_code, capacity, x_km, y_km)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                DEMO_STATIONS,
            )
            connection.executemany(
                "INSERT INTO power_banks (id, station_id, status) VALUES (?, ?, 'Available')",
                DEMO_POWER_BANKS,
            )


def nearby_stations(
    location: tuple[float, float], path: Path = DATABASE_PATH
) -> list[tuple[Station, float]]:
    with closing(sqlite3.connect(path)) as connection:
        return stations_by_distance(connection, location)


def stations_by_distance(
    connection: sqlite3.Connection, location: tuple[float, float]
) -> list[tuple[Station, float]]:
    stations = [Station(*row) for row in connection.execute("SELECT * FROM station_availability")]
    results = [(station, station.distance_from(location)) for station in stations]
    return sorted(results, key=lambda item: (item[1], item[0].name, item[0].id))


def find_station_by_qr(connection: sqlite3.Connection, qr_code: str) -> Station | None:
    row = connection.execute(
        "SELECT * FROM station_availability WHERE qr_code = ?",
        (qr_code.strip().upper(),),
    ).fetchone()
    return Station(*row) if row else None


def station_from_qr(qr_code: str, path: Path = DATABASE_PATH) -> Station | None:
    with closing(sqlite3.connect(path)) as connection:
        return find_station_by_qr(connection, qr_code)
