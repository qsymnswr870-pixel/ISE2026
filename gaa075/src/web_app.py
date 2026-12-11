import argparse
import json
import logging
import secrets
import sqlite3
import webbrowser
from dataclasses import asdict
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from accounts import DATABASE_PATH, authenticate, initialize_database
from inventory import inventory_snapshot, save_power_bank, save_station
from pricing import DAILY_CAP_CNY, DEPOSIT_CNY, FREE_SECONDS, HOURLY_RATE_CNY
from rental_clock import RentalClock, TEST_DATABASE_PATH
from rentals import initialize_rentals, rental_history, return_rental, start_rental
from stations import DEMO_LOCATIONS, initialize_stations, nearby_stations, station_from_qr


ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
}
WEB_ROOT = Path(__file__).with_name("web")
EMAIL_SUFFIX = "@powerbank.example"
CLOCK_STEPS = {1, 60, 3600, 86400, 172800}
COOKIE = "pb_session"


class RentalServer(ThreadingHTTPServer):
    def __init__(self, port, database, *, test_mode=False):
        initialize_database(database)
        initialize_stations(database)
        initialize_rentals(database)
        self.database = database
        self.clock = RentalClock(database, test_mode=test_mode)
        self.sessions = {}
        super().__init__(("127.0.0.1", port), RentalHandler)

    @property
    def origin(self):
        return f"http://127.0.0.1:{self.server_port}"


class RentalHandler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        self.connection.settimeout(10)

    def send_body(self, status, body, content_type, *, cookie=None):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        )
        if cookie is not None:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def reply(self, status, payload, *, cookie=None):
        self.send_body(
            status, json.dumps(payload).encode("utf-8"),
            "application/json; charset=utf-8", cookie=cookie,
        )

    def token(self):
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", ""))
        except CookieError:
            return None
        return cookie[COOKIE].value if COOKIE in cookie else None

    def read_object(self):
        size = int(self.headers.get("Content-Length", "0"))
        if not 0 < size <= 8192:
            raise ValueError("Invalid request size.")
        data = json.loads(self.rfile.read(size).decode("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("Expected a JSON object.")
        return data

    def do_GET(self):
        self.handle_request()

    def do_POST(self):
        self.handle_request()

    def handle_request(self):
        if self.headers.get("Host") != urlsplit(self.server.origin).netloc:
            self.reply(403, {"message": "Open the local URL shown in the terminal."})
            return
        route = urlsplit(self.path)
        if self.command == "GET" and route.path in ASSETS:
            name, content_type = ASSETS[route.path]
            self.send_body(200, (WEB_ROOT / name).read_bytes(), content_type)
            return
        if route.path not in ("/api/state", "/api/action"):
            self.reply(404, {"message": "Page not found."})
            return
        try:
            if self.command == "GET" and route.path == "/api/state":
                self.get_state(parse_qs(route.query))
            elif self.command == "POST" and route.path == "/api/action":
                if (self.headers.get("Origin") != self.server.origin
                        or self.headers.get_content_type() != "application/json"):
                    self.reply(403, {"message": "This request must come from the local app."})
                    return
                self.perform_action(self.read_object())
            else:
                self.reply(405, {"message": "Method not allowed."})
        except PermissionError as error:
            self.reply(403, {"message": str(error)})
        except (ValueError, TypeError, KeyError, OverflowError) as error:
            self.reply(400, {"message": str(error)})
        except sqlite3.Error:
            logging.exception("Database operation failed")
            self.reply(500, {"message": "The database operation failed. Check the terminal and try again."})

    def account(self):
        return self.server.sessions.get(self.token())

    def sign_in(self, data):
        if not isinstance(data["email"], str) or not isinstance(data["password"], str):
            raise ValueError("Enter an email address and a password.")
        email = data["email"].strip().lower()
        account = authenticate(email.removesuffix(EMAIL_SUFFIX), data["password"], self.server.database) \
            if email.endswith(EMAIL_SUFFIX) else None
        if account is None:
            self.reply(401, {"message": "Email address or password is incorrect."})
            return
        self.server.sessions.pop(self.token(), None)
        token = secrets.token_urlsafe(32)
        self.server.sessions[token] = account
        self.reply(200, {"role": account.role}, cookie=f"{COOKIE}={token}; Path=/; HttpOnly; SameSite=Strict")

    def get_state(self, query):
        account = self.account()
        if account is None:
            self.reply(401, {"message": "Sign in to continue."})
            return
        db, clock = self.server.database, self.server.clock
        now = clock.now()
        state = {"role": account.role, "now": now, "test_mode": clock.test_mode}
        if account.role == "User":
            location = DEMO_LOCATIONS[query.get("location", ["Campus entrance"])[0]]
            records = rental_history(account, now, db)
            state["stations"] = [
                {**asdict(station), "distance": distance}
                for station, distance in nearby_stations(location, db)
            ]
            state["active"] = next((asdict(record) for record in records if record.closed_at is None), None)
            state["pricing"] = {
                "deposit": DEPOSIT_CNY, "free_minutes": FREE_SECONDS // 60,
                "hourly_rate": HOURLY_RATE_CNY, "daily_cap": DAILY_CAP_CNY,
            }
        else:
            records = rental_history(account, now, db, overdue_only=query.get("overdue") == ["1"])
            stations, banks = inventory_snapshot(account, now, db)
            state["stations"] = [asdict(station) for station in stations]
            state["banks"] = [asdict(bank) for bank in banks]
        state["records"] = [asdict(record) for record in records]
        self.reply(200, state)

    def perform_action(self, data):
        action = data["action"]
        if action == "sign-in":
            self.sign_in(data)
            return
        account = self.account()
        if account is None:
            self.reply(401, {"message": "Sign in to continue."})
            return
        if action == "sign-out":
            self.server.sessions.pop(self.token(), None)
            self.reply(200, {}, cookie=f"{COOKIE}=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict")
            return
        db, clock = self.server.database, self.server.clock
        if action in ("check-qr", "rent", "return"):
            if account.role != "User":
                raise PermissionError("Sign in as a User for rental actions.")
            code = data["code"]
            if not isinstance(code, str):
                raise ValueError("Enter a station QR code.")
            if action == "check-qr":
                station = station_from_qr(code, db)
                if station is None:
                    raise ValueError("Invalid or unknown station QR code.")
                message = f"Station identified: {station.name}."
            else:
                if action == "rent":
                    result = start_rental(
                        account, code, clock.now(), db,
                        simulate_deposit_failure=clock.test_mode and data.get("simulate_failure") is True,
                    )
                else:
                    result = return_rental(account, code, clock.now(), DEMO_LOCATIONS[data["location"]], db)
                self.reply(200 if result.rental_id is not None else 409, asdict(result))
                return
        elif action in ("advance-clock", "save-station", "save-bank"):
            if account.role != "Admin":
                raise PermissionError("Sign in as an Admin to manage inventory.")
            if action == "advance-clock":
                seconds = int(data["seconds"])
                if seconds not in CLOCK_STEPS:
                    raise ValueError("Choose a listed clock advance.")
                clock.advance(seconds)
                message = "Simulated clock updated."
            elif action == "save-station":
                station_id = int(data["id"]) if data.get("id") else None
                save_station(account, db, station_id, data["name"], data["code"],
                             int(data["capacity"]), float(data["x"]), float(data["y"]))
                message = "Station saved."
            else:
                save_power_bank(account, db, data["id"], data["code"], add=data.get("add") is True)
                message = "Power bank saved."
        else:
            raise ValueError("Unknown action.")
        self.reply(200, {"message": message})


def main(*, test_mode=False, port=8765, open_browser=True):
    database = TEST_DATABASE_PATH if test_mode else DATABASE_PATH
    try:
        server = RentalServer(port, database, test_mode=test_mode)
    except (OSError, sqlite3.Error) as error:
        raise SystemExit(f"Could not start the app: {error}. If the port is in use, choose --port 8766.") from error
    with server:
        url = server.origin + "/"
        print(f"Power Bank Rental System: {url}", flush=True)
        if open_browser:
            webbrowser.open(url)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            print("\nPower Bank Rental System stopped.")
