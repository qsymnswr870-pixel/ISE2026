import sqlite3
import sys
import tempfile
import tkinter as tk
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from accounts import Account, authenticate, initialize_database
from app import RentalApp
from inventory import inventory_snapshot, save_power_bank, save_station
from pricing import DAY_SECONDS, HOUR_SECONDS, PURCHASE_AT_SECONDS, rental_fee_cny
from rental_clock import RentalClock
from rentals import initialize_rentals, rental_history, return_rental, start_rental
from stations import DEMO_LOCATIONS, initialize_stations, nearby_stations, station_from_qr


class PrototypeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = Path(folder.name) / "test.sqlite3"
        self.user = Account("user", "User")
        self.admin = Account("admin", "Admin")
        self.now = 1_800_000_000
        self.location = DEMO_LOCATIONS["Campus entrance"]
        self.initialize()

    def initialize(self):
        initialize_database(self.db)
        initialize_stations(self.db)
        initialize_rentals(self.db)

    def snapshot(self):
        with closing(sqlite3.connect(self.db)) as database:
            return tuple(
                database.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
                for table in ("stations", "power_banks", "rentals")
            )

    def rent(self, code="ST-001", **options):
        return start_rental(self.user, code, self.now, self.db, **options)

    def return_bank(self, code, elapsed=0, location=None):
        point = self.location if location is None else location
        return return_rental(self.user, code, self.now + elapsed, point, self.db)

    def test_01_station_order_and_qr(self):
        """FR-01, FR-02: Sort by distance and resolve a supported QR code."""
        ordered = nearby_stations(self.location, self.db)
        self.assertEqual(
            [(station.qr_code, station.available_banks, station.free_slots) for station, _ in ordered],
            [("ST-001", 2, 2), ("ST-002", 2, 0), ("ST-003", 0, 3)],
        )
        self.assertEqual(
            nearby_stations(DEMO_LOCATIONS["Student residence"], self.db)[0][0].qr_code, "ST-003"
        )
        self.assertEqual(station_from_qr(" st-002 ", self.db).name, "Main Library")
        before = self.snapshot()
        self.assertIsNone(station_from_qr("ST-999", self.db))
        self.assertIn("Invalid", self.rent("ST-999").message)
        self.assertIn("Invalid", self.return_bank("ST-999").message)
        self.assertEqual(self.snapshot(), before)

    def test_02_start_and_duplicate_rental(self):
        """FR-03, FR-04, NFR-04: Record the deposit and allow one open rental."""
        result = self.rent()
        self.assertIsNotNone(result.rental_id)
        record = rental_history(self.user, self.now, self.db)[0]
        self.assertEqual((record.power_bank_id, record.status, record.started_at), ("PB-001", "Active", self.now))
        self.assertEqual(self.snapshot()[2][0][7], 99)
        station = station_from_qr("ST-001", self.db)
        self.assertEqual((station.available_banks, station.free_slots), (1, 3))
        before = self.snapshot()
        self.assertIn("already have an open rental", self.rent().message)
        self.assertEqual(self.snapshot(), before)

    def test_03_failed_deposit_and_empty_station(self):
        """FR-03, FR-04, NFR-04: Failures leave rental and stock records untouched."""
        before = self.snapshot()
        self.assertIn("charge failed", self.rent(simulate_deposit_failure=True).message)
        self.assertIn("No power banks", self.rent("ST-003").message)
        self.assertEqual(self.snapshot(), before)

    def test_04_fee_boundaries(self):
        """FR-05: Verify both sides of the billing thresholds."""
        cases = (
            (0, 0), (300, 0), (301, 3), (HOUR_SECONDS, 3), (HOUR_SECONDS + 1, 6),
            (DAY_SECONDS - 1, 30), (DAY_SECONDS, 30), (DAY_SECONDS + 1, 33),
            (2 * DAY_SECONDS, 60), (2 * DAY_SECONDS + 1, 63),
            (PURCHASE_AT_SECONDS - 1, 96), (PURCHASE_AT_SECONDS, 99), (10 * DAY_SECONDS, 99),
        )
        for elapsed, expected in cases:
            with self.subTest(elapsed=elapsed):
                self.assertEqual(rental_fee_cny(elapsed), expected)

    def test_05_return_and_refund(self):
        """FR-06, FR-08, NFR-04: Settle a paid return and reject a repeat."""
        self.rent()
        result = self.return_bank("ST-003", elapsed=301)
        self.assertIsNotNone(result.rental_id)
        record = rental_history(self.user, self.now + 301, self.db)[0]
        self.assertEqual((record.status, record.closed_at, record.fee_cny, record.refund_cny),
                         ("Returned", self.now + 301, 3, 96))
        station = station_from_qr("ST-003", self.db)
        self.assertEqual((station.available_banks, station.free_slots), (1, 2))
        before = self.snapshot()
        self.assertIn("already been returned", self.return_bank("ST-003", elapsed=302).message)
        self.assertEqual(self.snapshot(), before)

    def test_06_full_station_and_no_alternative(self):
        """FR-07, NFR-04: Choose the closest free slot and keep rental open."""
        self.rent()
        before = self.snapshot()
        self.assertIn("Campus Gate (ST-001)", self.return_bank("ST-002").message)
        self.assertIn("Student Center (ST-003)", self.return_bank(
            "ST-002", location=DEMO_LOCATIONS["Student residence"]
        ).message)
        self.assertEqual(self.snapshot(), before)
        save_station(self.admin, self.db, 1, "Campus Gate", "ST-001", 1, .2, 0)
        save_station(self.admin, self.db, 3, "Student Center", "ST-003", 0, 1, .7)
        self.assertIn("No free return slots", self.return_bank("ST-002", elapsed=301).message)
        record = rental_history(self.user, self.now + 301, self.db)[0]
        self.assertEqual((record.status, record.fee_cny, record.refund_cny), ("Active", 3, None))

    def test_07_overdue_and_purchased(self):
        """FR-09: Use strict overdue timing and record the actual purchase threshold."""
        self.rent()
        self.assertEqual(rental_history(self.user, self.now + 2 * DAY_SECONDS, self.db)[0].status, "Active")
        late = self.now + 2 * DAY_SECONDS + 1
        result = start_rental(self.user, "ST-001", late, self.db)
        self.assertIsNone(result.rental_id)
        record = rental_history(self.user, late, self.db)[0]
        self.assertEqual((record.status, record.fee_cny), ("Overdue", 63))
        stock = self.snapshot()[1]
        rejected = self.return_bank("ST-003", elapsed=PURCHASE_AT_SECONDS + 1000)
        self.assertIsNone(rejected.rental_id)
        record = rental_history(self.user, self.now + PURCHASE_AT_SECONDS + 1000, self.db)[0]
        self.assertEqual((record.status, record.closed_at, record.fee_cny, record.refund_cny),
                         ("Purchased", self.now + PURCHASE_AT_SECONDS, 99, 0))
        self.assertEqual(self.snapshot()[1], [("PB-001", None, "Sold"), *stock[1:]])

    def test_08_history_scope_and_overdue_filter(self):
        """FR-10, FR-11, NFR-01: Isolate users and filter updated statuses."""
        self.rent()
        self.return_bank("ST-001")
        with closing(sqlite3.connect(self.db)) as database, database:
            database.execute(
                """INSERT INTO accounts
                   SELECT 'second-user', role, password_salt, password_hash, hash_iterations
                   FROM accounts WHERE username='user'"""
            )
        start_rental(Account("second-user", "User"), "ST-002", self.now, self.db)
        late = self.now + 2 * DAY_SECONDS + 1
        self.assertEqual([record.username for record in rental_history(self.user, late, self.db)], ["user"])
        self.assertEqual(len(rental_history(self.admin, late, self.db)), 2)
        overdue = rental_history(self.admin, late, self.db, overdue_only=True)
        self.assertEqual([(record.username, record.status) for record in overdue], [("second-user", "Overdue")])
        with self.assertRaises(PermissionError):
            inventory_snapshot(self.user, late, self.db)
        with self.assertRaises(PermissionError):
            rental_history(self.user, late, self.db, overdue_only=True)

    def test_09_desktop_authentication_and_sign_out(self):
        """FR-12, NFR-01: Reject bad credentials and clear protected views on sign-out."""
        root, app = self.open_app()
        app.rent_power_bank()
        self.assertEqual(self.snapshot()[2], [])
        self.sign_in(app, "user", "invalid")
        self.assertIsNone(app.account)
        self.assertIn("Invalid", app.error.cget("text"))
        self.sign_in(app, "user", "UserDemo123!")
        self.assertEqual(app.account.role, "User")
        self.assertNotIn("Power banks", [app.workspace_tabs.tab(tab, "text") for tab in app.workspace_tabs.tabs()])
        app.sign_out()
        self.assertIsNone(app.account)
        self.assertFalse(app.history_table.winfo_exists())
        self.sign_in(app, "admin", "AdminDemo123!")
        self.assertEqual(app.account.role, "Admin")
        self.assertTrue(app.inventory_bank_table.winfo_exists())
        app.sign_out()
        self.assertFalse(app.inventory_bank_table.winfo_exists())
        root.update_idletasks()

    def test_10_inventory_validation(self):
        """FR-13, NFR-04: Edit inventory and reject invalid changes atomically."""
        save_station(self.admin, self.db, None, "Demo desk", "ST-004", 1, 0.7, 0.2)
        desk = station_from_qr("ST-004", self.db)
        save_station(self.admin, self.db, desk.id, "Updated desk", "ST-004", 1, 0.7, 0.2)
        save_power_bank(self.admin, self.db, "PB-010", "ST-004", add=True)
        before = self.snapshot()
        for action, message in (
            (lambda: save_power_bank(self.admin, self.db, "PB-011", "ST-004", add=True), "full"),
            (lambda: save_power_bank(self.admin, self.db, "PB-002", "ST-004", add=False), "full"),
            (lambda: save_power_bank(self.admin, self.db, "PB-010", "ST-003", add=True), "already exists"),
            (lambda: save_station(self.admin, self.db, desk.id, "Updated desk", "ST-004", 0, 0, 0), "occupied"),
        ):
            with self.assertRaisesRegex(ValueError, message):
                action()
            self.assertEqual(self.snapshot(), before)
        self.rent()
        with self.assertRaisesRegex(ValueError, "rented or sold"):
            save_power_bank(self.admin, self.db, "PB-001", "ST-003", add=False)
        self.return_bank("ST-003", elapsed=PURCHASE_AT_SECONDS)
        with self.assertRaisesRegex(ValueError, "rented or sold"):
            save_power_bank(self.admin, self.db, "PB-001", "ST-003", add=False)
        save_power_bank(self.admin, self.db, "PB-010", "ST-003", add=False)
        self.assertEqual(station_from_qr("ST-004", self.db).free_slots, 1)
        self.assertEqual(station_from_qr("ST-003", self.db).available_banks, 1)

    def test_11_clock_and_restart_persistence(self):
        """FR-14, NFR-05: Keep time, rentals, settlements, and inventory on reopening."""
        root, app = self.open_app(test_mode=True)
        started = app.clock.now()
        self.sign_in(app, "user", "UserDemo123!")
        app.advance_clock(60)
        self.assertEqual(app.clock.now(), started)
        app.qr_entry.insert(0, "ST-001")
        app.rent_power_bank()
        app.sign_out()
        self.sign_in(app, "admin", "AdminDemo123!")
        app.advance_clock(301)
        app.sign_out()
        self.sign_in(app, "user", "UserDemo123!")
        app.qr_entry.insert(0, "ST-003")
        app.return_power_bank()
        before = self.snapshot()
        root.destroy()
        self.initialize()
        self.assertEqual(RentalClock(self.db, test_mode=True).now(), started + 301)
        self.assertEqual(self.snapshot(), before)
        record = rental_history(self.user, started + 301, self.db)[0]
        self.assertEqual((record.started_at, record.closed_at, record.refund_cny),
                         (started, started + 301, 96))
        self.assertEqual(station_from_qr("ST-003", self.db).available_banks, 1)
        with self.assertRaises(ValueError):
            RentalClock(self.db).advance(1)

    def test_12_password_storage(self):
        """NFR-06: Every demo account has a salted hash and no stored cleartext."""
        with closing(sqlite3.connect(self.db)) as database:
            rows = database.execute("SELECT password_salt, password_hash FROM accounts").fetchall()
        self.assertEqual(len(rows), 2)
        self.assertEqual(len({salt for salt, _ in rows}), len(rows))
        self.assertTrue(all(len(salt) == 16 and len(digest) == 32 for salt, digest in rows))
        for password in (b"UserDemo123!", b"AdminDemo123!"):
            self.assertNotIn(password, self.db.read_bytes())
        self.assertEqual(authenticate("admin", "AdminDemo123!", self.db), self.admin)

    def test_13_concurrent_return(self):
        """NFR-04: Two return attempts produce one return and one full refund."""
        self.rent()
        with ThreadPoolExecutor(max_workers=2) as workers:
            results = list(workers.map(lambda _: self.return_bank("ST-003", elapsed=300), range(2)))
        self.assertEqual(sum(result.rental_id is not None for result in results), 1)
        record = rental_history(self.user, self.now + 300, self.db)[0]
        self.assertEqual((record.fee_cny, record.refund_cny), (0, 99))
        self.assertEqual(station_from_qr("ST-003", self.db).available_banks, 1)

    def test_14_list_performance(self):
        """NFR-02: Measure 20 refreshes for each desktop list with 20 stations and 500 rentals."""
        with closing(sqlite3.connect(self.db)) as database, database:
            database.executemany(
                "INSERT INTO stations (name, qr_code, capacity, x_km, y_km) VALUES (?, ?, 2, 1, 1)",
                [(f"Station {index}", f"ST-{index:03}") for index in range(4, 21)],
            )
            database.executemany(
                """INSERT INTO rentals (username, power_bank_id, pickup_station_id, return_station_id,
                                        started_at, closed_at, deposit_cny, fee_cny, refund_cny, status)
                   VALUES ('user', 'PB-001', 1, 1, ?, ?, 99, 3, 96, 'Returned')""",
                [(self.now + i, self.now + i + 301) for i in range(500)],
            )

        root, app = self.open_app()
        self.sign_in(app, "user", "UserDemo123!")
        station_seconds = self.measure(root, app.refresh_stations)
        self.assertEqual(len(app.station_table.get_children()), 20)
        app.sign_out()
        self.sign_in(app, "admin", "AdminDemo123!")
        app.workspace_tabs.select(app.history_page)
        root.update()
        admin_seconds = self.measure(root, app.refresh_history)
        self.assertEqual(len(app.history_table.get_children()), 500)

        for name, runs in (("Stations", station_seconds), ("Admin rentals", admin_seconds)):
            passed = sum(seconds <= 2 for seconds in runs)
            print(f"\n{name}: {passed}/20 within 2 s (slowest {max(runs):.3f} s)")
            self.assertGreaterEqual(passed, 19)

    def open_app(self, *, test_mode=False):
        root = tk.Tk()
        self.addCleanup(lambda: self.destroy_root(root))
        root.withdraw()
        return root, RentalApp(root, self.db, test_mode=test_mode)

    @staticmethod
    def destroy_root(root):
        try:
            root.destroy()
        except tk.TclError:
            pass

    @staticmethod
    def sign_in(app, username, password):
        app.username_entry.delete(0, tk.END)
        app.username_entry.insert(0, username)
        app.password_entry.insert(0, password)
        app.sign_in()
        app.root.update()

    @staticmethod
    def measure(root, refresh):
        readings = []
        for _ in range(20):
            before = perf_counter()
            refresh()
            root.update_idletasks()
            readings.append(perf_counter() - before)
        return readings
