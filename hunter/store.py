"""SQLite history: detects new listings, price drops, and cars that disappeared."""
import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS listings (
  vin TEXT PRIMARY KEY, first_seen TEXT, last_seen TEXT,
  first_price REAL, last_price REAL, min_price REAL, active INTEGER, payload TEXT);
CREATE TABLE IF NOT EXISTS price_history (vin TEXT, seen_date TEXT, price REAL,
  PRIMARY KEY (vin, seen_date));
CREATE TABLE IF NOT EXISTS vin_cache (vin TEXT PRIMARY KEY, decode TEXT, mc_price REAL, mc_price_date TEXT);
CREATE TABLE IF NOT EXISTS runs (run_at TEXT, api_calls INTEGER, matches INTEGER, note TEXT);
"""


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.executescript(SCHEMA)
        cols = [r[1] for r in self.db.execute("PRAGMA table_info(vin_cache)")]
        if "details" not in cols:
            self.db.execute("ALTER TABLE vin_cache ADD COLUMN details TEXT")
        self.today = date.today().isoformat()

    def upsert(self, l: dict) -> dict:
        """Returns {'status': new|price_drop|price_up|seen, 'prev_price', 'first_seen', 'first_price'}."""
        row = self.db.execute("SELECT first_seen, last_price, first_price, min_price FROM listings WHERE vin=?",
                              (l["vin"],)).fetchone()
        price = l["price"]
        if row is None:
            self.db.execute("INSERT INTO listings VALUES (?,?,?,?,?,?,1,?)",
                            (l["vin"], self.today, self.today, price, price, price, json.dumps(l)))
            info = {"status": "new", "prev_price": None, "first_seen": self.today, "first_price": price}
        else:
            first_seen, last_price, first_price, min_price = row
            status = "seen"
            if last_price and price < last_price - 1:
                status = "price_drop"
            elif last_price and price > last_price + 1:
                status = "price_up"
            self.db.execute("UPDATE listings SET last_seen=?, last_price=?, min_price=?, active=1, payload=? WHERE vin=?",
                            (self.today, price, min(min_price or price, price), json.dumps(l), l["vin"]))
            info = {"status": status, "prev_price": last_price, "first_seen": first_seen, "first_price": first_price}
        self.db.execute("INSERT OR REPLACE INTO price_history VALUES (?,?,?)", (l["vin"], self.today, price))
        return info

    def mark_gone(self, active_vins: set[str]) -> list[dict]:
        rows = self.db.execute("SELECT vin, payload FROM listings WHERE active=1").fetchall()
        gone = [json.loads(p) for v, p in rows if v not in active_vins]
        for g in gone:
            self.db.execute("UPDATE listings SET active=0 WHERE vin=?", (g["vin"],))
        return gone

    def get_decode(self, vin: str) -> dict | None:
        r = self.db.execute("SELECT decode FROM vin_cache WHERE vin=? AND decode IS NOT NULL", (vin,)).fetchone()
        return json.loads(r[0]) if r else None

    def put_decode(self, vin: str, decode: dict):
        self.db.execute("INSERT INTO vin_cache (vin, decode) VALUES (?,?) "
                        "ON CONFLICT(vin) DO UPDATE SET decode=excluded.decode", (vin, json.dumps(decode)))

    def get_details(self, vin: str) -> dict | None:
        r = self.db.execute("SELECT details FROM vin_cache WHERE vin=? AND details IS NOT NULL", (vin,)).fetchone()
        return json.loads(r[0]) if r else None

    def put_details(self, vin: str, details: dict):
        self.db.execute("INSERT INTO vin_cache (vin, details) VALUES (?,?) "
                        "ON CONFLICT(vin) DO UPDATE SET details=excluded.details", (vin, json.dumps(details)))

    def get_mc_price(self, vin: str, max_age_days: int = 7) -> tuple[bool, float | None]:
        r = self.db.execute("SELECT mc_price, mc_price_date FROM vin_cache WHERE vin=?", (vin,)).fetchone()
        if r and r[1] and r[1] >= (date.today() - timedelta(days=max_age_days)).isoformat():
            return True, r[0]
        return False, None

    def put_mc_price(self, vin: str, price: float | None):
        self.db.execute("INSERT INTO vin_cache (vin, mc_price, mc_price_date) VALUES (?,?,?) "
                        "ON CONFLICT(vin) DO UPDATE SET mc_price=excluded.mc_price, mc_price_date=excluded.mc_price_date",
                        (vin, price, self.today))

    def log_run(self, calls: int, matches: int, note: str = ""):
        self.db.execute("INSERT INTO runs VALUES (datetime('now','localtime'),?,?,?)", (calls, matches, note))

    def record_call(self):
        self.db.execute("INSERT INTO runs VALUES (datetime('now','localtime'),1,0,'api call')")
        self.db.commit()

    def calls_this_month(self) -> int:
        r = self.db.execute("SELECT COALESCE(SUM(api_calls),0) FROM runs WHERE run_at >= ?",
                            (date.today().replace(day=1).isoformat(),)).fetchone()
        return r[0]

    def commit(self):
        self.db.commit()
