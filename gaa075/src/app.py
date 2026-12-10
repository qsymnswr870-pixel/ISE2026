import argparse
import sqlite3
import tkinter as tk
from datetime import datetime, timezone
from pathlib import Path
from tkinter import messagebox, ttk

from accounts import Account, DATABASE_PATH, authenticate, initialize_database
from pricing import DAILY_CAP_CNY, DAY_SECONDS, DEPOSIT_CNY, FREE_SECONDS, HOURLY_RATE_CNY, HOUR_SECONDS
from rental_clock import RentalClock, TEST_DATABASE_PATH
from rentals import RentalResult, initialize_rentals, return_rental, start_rental
from stations import DEMO_LOCATIONS, initialize_stations, nearby_stations, station_from_qr


class RentalApp:
    def __init__(self, root: tk.Tk, database_path: Path | None = None, *, test_mode: bool = False) -> None:
        self.root = root
        default_path = TEST_DATABASE_PATH if test_mode else DATABASE_PATH
        self.database_path = default_path if database_path is None else database_path
        self.account: Account | None = None
        initialize_database(self.database_path)
        initialize_stations(self.database_path)
        initialize_rentals(self.database_path)
        self.clock = RentalClock(self.database_path, test_mode=test_mode)

        root.title("Power Bank Rental System")
        root.geometry("780x620")
        root.minsize(700, 560)
        root.configure(background="#eaf0f8")

        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("Panel.TFrame", background="#ffffff")
        style.configure("Panel.TLabel", background="#ffffff", foreground="#20304a", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#ffffff", foreground="#17263d", font=("Segoe UI", 19, "bold"))
        style.configure("Error.TLabel", background="#ffffff", foreground="#a32132", font=("Segoe UI", 10))
        style.configure("Primary.TButton", background="#215db4", foreground="#ffffff", padding=(16, 8))
        style.map("Primary.TButton", background=[("pressed", "#174480"), ("active", "#1b519d")])

        self.panel = ttk.Frame(root, style="Panel.TFrame", padding=30)
        self.panel.pack(expand=True, fill="both", padx=32, pady=28)
        self.show_sign_in()

    def clear_panel(self) -> None:
        for child in self.panel.winfo_children():
            child.destroy()

    def show_sign_in(self) -> None:
        self.clear_panel()
        ttk.Label(self.panel, text="Power Bank Rental System", style="Title.TLabel").pack(anchor="w")
        ttk.Label(self.panel, text="Sign in with a demo account.", style="Panel.TLabel").pack(anchor="w", pady=(5, 22))

        ttk.Label(self.panel, text="Username", style="Panel.TLabel").pack(anchor="w")
        self.username_entry = ttk.Entry(self.panel)
        self.username_entry.pack(fill="x", pady=(4, 12))
        ttk.Label(self.panel, text="Password", style="Panel.TLabel").pack(anchor="w")
        self.password_entry = ttk.Entry(self.panel, show="*")
        self.password_entry.pack(fill="x", pady=(4, 12))

        self.error = ttk.Label(self.panel, style="Error.TLabel")
        self.error.pack(anchor="w", pady=(0, 8))
        ttk.Button(self.panel, text="Sign in", style="Primary.TButton", command=self.sign_in).pack(anchor="w")
        self.username_entry.bind("<Return>", self.sign_in)
        self.password_entry.bind("<Return>", self.sign_in)
        self.username_entry.focus_set()

    def sign_in(self, _event: tk.Event | None = None) -> None:
        account = authenticate(self.username_entry.get(), self.password_entry.get(), self.database_path)
        self.password_entry.delete(0, tk.END)
        if account is None:
            self.error.configure(text="Invalid username or password.")
            self.password_entry.focus_set()
            return
        self.account = account
        self.show_workspace()

    def show_workspace(self) -> None:
        if self.account is None:
            self.show_sign_in()
            return
        self.clear_panel()
        ttk.Label(self.panel, text=f"{self.account.role} workspace", style="Title.TLabel").pack(anchor="w")
        ttk.Label(self.panel, text=f"Signed in as {self.account.username}.", style="Panel.TLabel").pack(anchor="w", pady=(6, 24))
        if self.account.role == "User":
            self.show_stations()
        elif self.clock.test_mode:
            self.show_demo_clock()
        ttk.Button(self.panel, text="Sign out", command=self.sign_out).pack(anchor="w", pady=(12, 0))

    def show_stations(self) -> None:
        location_row = ttk.Frame(self.panel, style="Panel.TFrame")
        location_row.pack(fill="x", pady=(0, 10))
        ttk.Label(location_row, text="Simulated location", style="Panel.TLabel").pack(side="left")
        self.location = ttk.Combobox(location_row, values=tuple(DEMO_LOCATIONS), state="readonly")
        self.location.current(0)
        self.location.pack(side="left", padx=(10, 0))
        self.location.bind("<<ComboboxSelected>>", self.refresh_stations)

        table_row = ttk.Frame(self.panel, style="Panel.TFrame")
        table_row.pack(fill="both", expand=True, pady=(0, 12))
        headings = (
            ("station", "Station", 140),
            ("distance", "Distance", 75),
            ("available", "Available banks", 110),
            ("slots", "Free slots", 75),
            ("qr", "Demo QR code", 94),
        )
        columns = tuple(column for column, _, _ in headings)
        self.station_table = ttk.Treeview(table_row, columns=columns, show="headings", height=5)
        for column, title, width in headings:
            self.station_table.heading(column, text=title)
            self.station_table.column(column, width=width, minwidth=width, anchor="w")
        scrollbar = ttk.Scrollbar(table_row, orient="vertical", command=self.station_table.yview)
        self.station_table.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.station_table.pack(side="left", expand=True, fill="both")

        qr_row = ttk.Frame(self.panel, style="Panel.TFrame")
        qr_row.pack(fill="x")
        ttk.Label(qr_row, text="Simulated QR scan", style="Panel.TLabel").pack(side="left")
        self.qr_entry = ttk.Entry(qr_row, width=17)
        self.qr_entry.pack(side="left", padx=10)
        self.qr_entry.bind("<Return>", self.check_station_qr)
        ttk.Button(qr_row, text="Check QR code", command=self.check_station_qr).pack(side="left")
        self.qr_result = ttk.Label(
            self.panel, style="Panel.TLabel", text="Enter a demo QR code from the table.", wraplength=560
        )
        self.qr_result.pack(anchor="w", pady=(5, 8))
        ttk.Label(
            self.panel,
            text=(
                f"First {FREE_SECONDS // 60} minutes free. Then {HOURLY_RATE_CNY} CNY per started hour, "
                f"up to {DAILY_CAP_CNY} CNY per 24 hours.\nSimulated deposit: {DEPOSIT_CNY} CNY."
            ),
            style="Panel.TLabel",
            wraplength=540,
        ).pack(anchor="w")
        rental_actions = ttk.Frame(self.panel, style="Panel.TFrame")
        rental_actions.pack(fill="x", pady=(7, 0))
        ttk.Button(
            rental_actions, text="Rent power bank", style="Primary.TButton", command=self.rent_power_bank
        ).pack(side="left")
        ttk.Button(
            rental_actions, text="Return power bank", command=self.return_power_bank
        ).pack(side="left", padx=(8, 0))
        self.deposit_failure = tk.BooleanVar(master=self.root, value=False)
        if self.clock.test_mode:
            ttk.Checkbutton(
                rental_actions, text="Simulate deposit failure", variable=self.deposit_failure
            ).pack(side="left", padx=(12, 0))
        self.refresh_stations()

    def refresh_stations(self, _event: tk.Event | None = None) -> None:
        for item in self.station_table.get_children():
            self.station_table.delete(item)
        for station, distance in nearby_stations(DEMO_LOCATIONS[self.location.get()], self.database_path):
            self.station_table.insert(
                "", "end", iid=str(station.id),
                values=(station.name, f"{distance:.2f} km", station.available_banks, station.free_slots, station.qr_code),
            )

    def check_station_qr(self, _event: tk.Event | None = None) -> None:
        if self.account is None or self.account.role != "User":
            return
        station = station_from_qr(self.qr_entry.get(), self.database_path)
        if station is None:
            self.station_table.selection_set(())
            self.qr_result.configure(style="Error.TLabel", text="Invalid or unknown station QR code.")
            return
        row = str(station.id)
        if self.station_table.exists(row):
            self.station_table.selection_set(row)
            self.station_table.see(row)
        self.qr_result.configure(
            style="Panel.TLabel", text=f"Station identified: {station.name} ({station.available_banks} available)"
        )

    def rent_power_bank(self) -> None:
        if self.account is None or self.account.role != "User":
            return
        result = start_rental(
            self.account, self.qr_entry.get(), self.clock.now(), self.database_path,
            simulate_deposit_failure=self.clock.test_mode and self.deposit_failure.get(),
        )
        self.show_rental_result(result)

    def return_power_bank(self) -> None:
        if self.account is None or self.account.role != "User":
            return
        result = return_rental(
            self.account, self.qr_entry.get(), self.clock.now(),
            DEMO_LOCATIONS[self.location.get()], self.database_path,
        )
        self.show_rental_result(result)

    def show_rental_result(self, result: RentalResult) -> None:
        if result.rental_id is not None:
            self.refresh_stations()
        style = "Panel.TLabel" if result.rental_id is not None else "Error.TLabel"
        self.qr_result.configure(style=style, text=result.message)

    def show_demo_clock(self) -> None:
        clock_panel = ttk.LabelFrame(self.panel, text="Simulated clock", padding=12)
        clock_panel.pack(fill="x")
        self.clock_display = ttk.Label(clock_panel, text=self.clock_text())
        self.clock_display.pack(anchor="w", pady=(0, 8))
        advances = ttk.Frame(clock_panel)
        advances.pack(anchor="w")
        for label, seconds in (("+1 second", 1), ("+1 minute", 60),
                               ("+1 hour", HOUR_SECONDS), ("+24 hours", DAY_SECONDS)):
            ttk.Button(advances, text=label, command=lambda value=seconds: self.advance_clock(value)).pack(
                side="left", padx=(0, 6)
            )

    def clock_text(self) -> str:
        return datetime.fromtimestamp(self.clock.now(), timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")

    def advance_clock(self, seconds: int) -> None:
        if self.account is None or self.account.role != "Admin" or not self.clock.test_mode:
            return
        self.clock.advance(seconds)
        self.clock_display.configure(text=self.clock_text())

    def sign_out(self) -> None:
        self.account = None
        self.show_sign_in()


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the Power Bank Rental System.")
    parser.add_argument(
        "--test-mode", "--demo-mode", action="store_true",
        help="Use a separate test database with a persistent simulated clock.",
    )
    args = parser.parse_args()
    root = tk.Tk()
    try:
        RentalApp(root, test_mode=args.test_mode)
    except (OSError, sqlite3.Error) as error:
        messagebox.showerror("Startup failed", str(error), parent=root)
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
