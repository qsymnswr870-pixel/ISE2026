import sqlite3
import tkinter as tk
from pathlib import Path
from tkinter import messagebox, ttk

from accounts import Account, DATABASE_PATH, authenticate, initialize_database


class RentalApp:
    def __init__(self, root: tk.Tk, database_path: Path = DATABASE_PATH) -> None:
        self.root = root
        self.database_path = database_path
        self.account: Account | None = None
        initialize_database(database_path)

        root.title("Power Bank Rental System")
        root.geometry("620x440")
        root.minsize(500, 380)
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
        ttk.Button(self.panel, text="Sign out", style="Primary.TButton", command=self.sign_out).pack(anchor="w")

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
