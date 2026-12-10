import sqlite3
import tkinter as tk
from tkinter import simpledialog, ttk


def make_table(parent: tk.Widget, columns: tuple[tuple[str, int], ...]) -> ttk.Treeview:
    frame = ttk.Frame(parent)
    frame.pack(expand=True, fill="both")
    frame.columnconfigure(0, weight=1)
    frame.rowconfigure(0, weight=1)
    keys = tuple(str(index) for index in range(len(columns)))
    table = ttk.Treeview(frame, columns=keys, show="headings", selectmode="browse")
    for key, (label, width) in zip(keys, columns):
        table.heading(key, text=label)
        table.column(key, width=width, minwidth=width, anchor="w")
    vertical = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
    horizontal = ttk.Scrollbar(frame, orient="horizontal", command=table.xview)
    table.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
    table.grid(row=0, column=0, sticky="nsew")
    vertical.grid(row=0, column=1, sticky="ns")
    horizontal.grid(row=1, column=0, sticky="ew")
    return table


class InventoryDialog(simpledialog.Dialog):
    def __init__(self, parent, title, fields, save) -> None:
        self.fields = fields
        self.save = save
        self.saved = False
        super().__init__(parent, title)

    def body(self, master):
        self.entries = []
        for index, (label, initial) in enumerate(self.fields):
            ttk.Label(master, text=label).grid(row=index, column=0, sticky="w", padx=8, pady=4)
            entry = ttk.Entry(master, width=26)
            entry.insert(0, str(initial))
            entry.grid(row=index, column=1, sticky="ew", padx=8, pady=4)
            self.entries.append(entry)
        self.error = ttk.Label(master, wraplength=310, foreground="#a32132")
        self.error.grid(row=len(self.fields), column=0, columnspan=2, sticky="w", padx=8, pady=4)
        return self.entries[0]

    def validate(self) -> bool:
        try:
            self.save(*(entry.get() for entry in self.entries))
        except (ValueError, PermissionError, sqlite3.Error) as error:
            self.error.configure(text=str(error))
            return False
        self.saved = True
        return True
