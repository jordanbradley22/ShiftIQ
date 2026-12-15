"""ShiftIQ: a local shift earnings tracker, built with Python's standard library."""
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
import argparse
import json
import sqlite3

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "shifts.db"


def connect(path):
    """Open a connection and create the table on first use."""
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.execute("""CREATE TABLE IF NOT EXISTS shifts (
        id INTEGER PRIMARY KEY, date TEXT NOT NULL, job TEXT NOT NULL,
        hours INTEGER NOT NULL CHECK(hours BETWEEN 1 AND 2400),
        earnings INTEGER NOT NULL CHECK(earnings >= 0)
    )""")
    return db


def validate_shift(data):
    """Return clean input; store hours and dollars in integer hundredths."""
    if not isinstance(data, dict):
        raise ValueError("Please provide shift details.")
    try:
        day = date.fromisoformat(str(data.get("date", "")))
    except ValueError:
        raise ValueError("Enter a valid shift date.") from None
    if day > date.today():
        raise ValueError("Choose today or a past date.")
    job = str(data.get("job", "")).strip()
    if not 1 <= len(job) <= 80:
        raise ValueError("Enter a job name (1–80 characters).")

    def hundredths(key, label, low, high):
        try:
            value = Decimal(str(data.get(key, "")))
            cents = value * 100
            if not value.is_finite() or not low <= value <= high or cents != cents.to_integral_value():
                raise ValueError
            return int(cents)
        except (InvalidOperation, TypeError, ValueError):
            raise ValueError(f"{label} must be between {low} and {high}, with at most two decimal places.") from None

    return (day.isoformat(), job, hundredths("hours", "Hours", Decimal("0.01"), 24),
            hundredths("earnings", "Earnings", 0, 100000))


def add_shift(db, data):
    with db:
        return db.execute("INSERT INTO shifts(date,job,hours,earnings) VALUES(?,?,?,?)",
                          validate_shift(data)).lastrowid


def update_shift(db, shift_id, data):
    with db:
        return db.execute("UPDATE shifts SET date=?,job=?,hours=?,earnings=? WHERE id=?",
                          (*validate_shift(data), shift_id)).rowcount != 0


def delete_shift(db, shift_id):
    with db:
        return db.execute("DELETE FROM shifts WHERE id=?", (shift_id,)).rowcount != 0


def hourly(earnings, hours):
    """Both values are stored in hundredths, so their ratio is dollars/hour."""
    return round(earnings / hours, 2) if hours else 0


def dashboard(db, period="7", today=None):
    today = today or date.today()
    if period not in ("7", "30", "all"):
        raise ValueError("Choose a valid date range.")
    start = today - timedelta(days=int(period) - 1) if period != "all" else None
    rows = db.execute("SELECT * FROM shifts WHERE date<=? AND (? IS NULL OR date>=?) ORDER BY date DESC,id DESC",
                      (today.isoformat(), start.isoformat() if start else None,
                       start.isoformat() if start else None)).fetchall()
    hours = sum(row["hours"] for row in rows)
    earnings = sum(row["earnings"] for row in rows)
    shifts = [dict(id=r["id"], date=r["date"], job=r["job"], hours=r["hours"]/100,
                   earnings=r["earnings"]/100, rate=hourly(r["earnings"], r["hours"])) for r in rows]

    # Aggregate by date and job; combining hours before calculating the rate
    # makes the average correctly weighted instead of averaging shift rates.
    daily, jobs = {}, {}
    for row in rows:
        daily[row["date"]] = daily.get(row["date"], 0) + row["earnings"]
        job = jobs.setdefault(row["job"].casefold(), {"name": row["job"], "hours": 0, "earnings": 0})
        job["hours"] += row["hours"]
        job["earnings"] += row["earnings"]

    if start:
        chart = [{"date": (start + timedelta(days=i)).isoformat(),
                  "earnings": daily.get((start + timedelta(days=i)).isoformat(), 0)/100}
                 for i in range(int(period))]
    else:
        # For all history, group by month to keep the chart readable.
        months = {}
        for day, amount in daily.items():
            months[day[:7]] = months.get(day[:7], 0) + amount
        chart = [{"date": month, "earnings": amount/100} for month, amount in sorted(months.items())]

    best = max(jobs.values(), key=lambda job: job["earnings"]/job["hours"], default=None)
    top_day = max(daily, key=daily.get, default=None)
    prior_start = today - timedelta(days=13)
    recent_start = today - timedelta(days=6)
    week = db.execute("SELECT date,earnings FROM shifts WHERE date BETWEEN ? AND ?",
                      (prior_start.isoformat(), today.isoformat())).fetchall()
    current = sum(r["earnings"] for r in week if r["date"] >= recent_start.isoformat())
    previous = sum(r["earnings"] for r in week if r["date"] < recent_start.isoformat())
    change = round(100 * (current - previous)/previous, 1) if previous > 0 else None
    return {"shifts": shifts, "total": earnings/100, "hours": hours/100,
            "rate": hourly(earnings, hours), "count": len(rows), "chart": chart,
            "best_job": {"name": best["name"], "rate": hourly(best["earnings"], best["hours"])} if best else None,
            "best_day": {"date": top_day, "earnings": daily[top_day]/100} if top_day else None,
            "week_change": change,
            "week_total": current / 100,
            "database_empty": db.execute("SELECT COUNT(*) FROM shifts").fetchone()[0] == 0}


def seed_demo(db):
    if db.execute("SELECT COUNT(*) FROM shifts").fetchone()[0]:
        raise ValueError("Sample shifts can only be loaded into an empty tracker.")
    examples = [(0, "Cafe", 5.5, 145), (1, "Restaurant", 6, 215),
                (3, "Restaurant", 5, 185), (4, "Delivery", 2.5, 58),
                (5, "Cafe", 5, 127), (7, "Restaurant", 5, 160),
                (9, "Delivery", 3, 70), (11, "Cafe", 4.5, 95)]
    with db:
        db.executemany("INSERT INTO shifts(date,job,hours,earnings) VALUES(?,?,?,?)",
                       [validate_shift({"date": (date.today()-timedelta(days=offset)).isoformat(),
                                        "job": job, "hours": hours, "earnings": amount})
                        for offset, job, hours, amount in examples])


def handler_for(db_path):
    class Handler(BaseHTTPRequestHandler):
        def reply(self, payload, status=200):
            body = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed = urlsplit(self.path)
            files = {"/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
                     "/app.js": ("app.js", "text/javascript")}
            if parsed.path in files:
                file, mime = files[parsed.path]
                body = (ROOT / "static" / file).read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", mime + "; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif parsed.path == "/api/dashboard":
                db = connect(db_path)
                try:
                    self.reply(dashboard(db, parse_qs(parsed.query).get("period", ["7"])[0]))
                except ValueError as error:
                    self.reply({"error": str(error)}, 400)
                finally:
                    db.close()
            else:
                self.reply({"error": "Not found."}, 404)

        def change(self, action):
            path = urlsplit(self.path).path
            # Only accept JSON changes from our local web app.
            if self.headers.get("Content-Type", "").split(";")[0] != "application/json":
                return self.reply({"error": "Expected JSON."}, 415)
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 0 < length <= 16384:
                    raise ValueError("Invalid request size.")
                data = json.loads(self.rfile.read(length))
                db = connect(db_path)
                try:
                    if action == "POST" and path == "/api/shifts":
                        self.reply({"id": add_shift(db, data)}, 201)
                    elif action == "POST" and path == "/api/demo":
                        seed_demo(db)
                        self.reply({"ok": True}, 201)
                    elif action in ("PUT", "DELETE") and path.startswith("/api/shifts/"):
                        shift_id = int(path.rsplit("/", 1)[1])
                        found = update_shift(db, shift_id, data) if action == "PUT" else delete_shift(db, shift_id)
                        self.reply({"ok": True} if found else {"error": "Shift not found."}, 200 if found else 404)
                    else:
                        self.reply({"error": "Not found."}, 404)
                finally:
                    db.close()
            except (ValueError, UnicodeError) as error:
                self.reply({"error": str(error)}, 400)

        def do_POST(self):
            self.change("POST")

        def do_PUT(self):
            self.change("PUT")

        def do_DELETE(self):
            self.change("DELETE")

    return Handler


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run your local ShiftIQ tracker.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--demo", action="store_true", help="Use a separate database for practice/demos.")
    args = parser.parse_args()
    path = ROOT / "demo.db" if args.demo else DB_PATH
    with connect(path) as db:
        if args.demo and not db.execute("SELECT COUNT(*) FROM shifts").fetchone()[0]:
            seed_demo(db)
    db.close()
    server = ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(path))
    print(f"ShiftIQ is running at http://127.0.0.1:{args.port} — press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShiftIQ stopped.")
    finally:
        server.server_close()
