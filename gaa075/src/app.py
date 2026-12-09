import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from accounts import Account, DATABASE_PATH, authenticate, initialize_database
from stations import DEMO_LOCATIONS, initialize_stations, nearby_stations, station_from_qr


class RentalApp:
    def __init__(self, root: tk.Tk, database_path: Path = DATABASE_PATH) -> None:
        self.root = root
        self.database_path = database_path
        self.account: Account | None = None
        initialize_database(database_path)
        initialize_stations(database_path)

        root.title("Power Bank Rental System")
        root.geometry("760x560")
        root.minsize(680, 510)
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
        self.qr_result = ttk.Label(self.panel, style="Panel.TLabel", text="Enter a demo QR code from the table.")
        self.qr_result.pack(anchor="w", pady=(5, 0))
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
        self.qr_result.configure(style="Panel.TLabel", text=f"Station identified: {station.name}")

    def sign_out(self) -> None:
        self.account = None
        self.show_sign_in()


def main() -> None:
    root = tk.Tk()
    try:
        RentalApp(root)
    except (OSError, sqlite3.Error) as error:
        messagebox.showerror("Startup failed", str(error), parent=root)
        root.destroy()
        return
    root.mainloop()


if __name__ == "__main__":
    main()
