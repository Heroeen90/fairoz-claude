"""
db.py — قاعدة بيانات نظام إدارة محل فيروز
SQLite database layer for Fairoz Store Management System
"""

import sqlite3
import json
from datetime import datetime, date, timedelta

DB_PATH = "fairoz.db"


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db():
    """Initialize all database tables."""
    conn = get_connection()
    c = conn.cursor()

    # ── Settings ──────────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS settings (
        key   TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )""")
    defaults = [
        ("pin",          "1234"),
        ("store_name",   "محل فيروز"),
        ("owner_name",   "تحسين"),
        ("currency",     "د.ع"),
        ("open_balance", "0"),
    ]
    for k, v in defaults:
        c.execute("INSERT OR IGNORE INTO settings VALUES (?,?)", (k, v))

    # ── Employees ─────────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS employees (
        id         INTEGER PRIMARY KEY AUTOINCREMENT,
        name       TEXT NOT NULL UNIQUE,
        phone      TEXT,
        is_active  INTEGER DEFAULT 1,
        notes      TEXT,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    # ── Transactions ──────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS transactions (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        date        TEXT NOT NULL,
        type        TEXT NOT NULL,
        amount      REAL NOT NULL CHECK(amount > 0),
        category    TEXT,
        employee_id INTEGER,
        notes       TEXT,
        shift       TEXT,
        created_at  TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (employee_id) REFERENCES employees(id)
    )""")

    # ── Debts ────────────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS debts (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        date        TEXT NOT NULL,
        debt_type   TEXT NOT NULL,          -- 'on_store' | 'for_store'
        party_name  TEXT NOT NULL,
        amount      REAL NOT NULL,
        paid_amount REAL DEFAULT 0,
        is_paid     INTEGER DEFAULT 0,
        notes       TEXT,
        created_at  TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    # ── Days ─────────────────────────────────────────────────────
    c.execute("""CREATE TABLE IF NOT EXISTS days (
        id            INTEGER PRIMARY KEY AUTOINCREMENT,
        date          TEXT UNIQUE NOT NULL,
        status        TEXT DEFAULT 'open',   -- open | closed
        expected_cash REAL DEFAULT 0,
        actual_cash   REAL,
        difference    REAL,
        notes         TEXT,
        closed_at     TEXT,
        created_at    TEXT DEFAULT CURRENT_TIMESTAMP
    )""")

    conn.commit()
    conn.close()


# ═══════════════════════════════ SETTINGS ════════════════════════════════

def get_setting(key, default=None):
    conn = get_connection()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_connection()
    conn.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (key, str(value)))
    conn.commit()
    conn.close()


# ═══════════════════════════════ EMPLOYEES ════════════════════════════════

def get_employees(active_only=True):
    conn = get_connection()
    q = "SELECT * FROM employees"
    if active_only:
        q += " WHERE is_active=1"
    q += " ORDER BY name"
    rows = conn.execute(q).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_employee(name, phone=None, notes=None):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO employees (name, phone, notes) VALUES (?,?,?)",
            (name.strip(), phone, notes),
        )
        conn.commit()
        return True, "تم إضافة العامل بنجاح ✅"
    except sqlite3.IntegrityError:
        return False, "اسم العامل موجود مسبقاً"
    except Exception as e:
        return False, str(e)
    finally:
        conn.close()


def update_employee(emp_id, name, phone, notes, is_active):
    conn = get_connection()
    conn.execute(
        "UPDATE employees SET name=?, phone=?, notes=?, is_active=? WHERE id=?",
        (name, phone, notes, is_active, emp_id),
    )
    conn.commit()
    conn.close()


def deactivate_employee(emp_id):
    conn = get_connection()
    conn.execute("UPDATE employees SET is_active=0 WHERE id=?", (emp_id,))
    conn.commit()
    conn.close()


def get_employee_summary(emp_id, start_date=None, end_date=None):
    """Return salary/advance totals for an employee."""
    conn = get_connection()
    q = """SELECT type, SUM(amount) as total
           FROM transactions
           WHERE employee_id=? AND type IN ('SALARY','ADVANCE')"""
    params = [emp_id]
    if start_date:
        q += " AND date>=?"; params.append(start_date)
    if end_date:
        q += " AND date<=?"; params.append(end_date)
    q += " GROUP BY type"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return {r["type"]: r["total"] for r in rows}


# ═══════════════════════════════ TRANSACTIONS ═════════════════════════════

def add_transaction(date, type_, amount, category=None, employee_id=None,
                    notes=None, shift=None):
    conn = get_connection()
    conn.execute(
        """INSERT INTO transactions
           (date, type, amount, category, employee_id, notes, shift)
           VALUES (?,?,?,?,?,?,?)""",
        (date, type_, amount, category, employee_id, notes, shift),
    )
    conn.commit()
    conn.close()


def get_transactions(date=None, type_=None, start_date=None, end_date=None,
                     employee_id=None, limit=None):
    conn = get_connection()
    q = """SELECT t.*, e.name AS employee_name
           FROM transactions t
           LEFT JOIN employees e ON t.employee_id = e.id
           WHERE 1=1"""
    params = []

    if date:
        q += " AND t.date=?"; params.append(date)
    if type_:
        if isinstance(type_, list):
            ph = ",".join("?" * len(type_))
            q += f" AND t.type IN ({ph})"; params.extend(type_)
        else:
            q += " AND t.type=?"; params.append(type_)
    if start_date:
        q += " AND t.date>=?"; params.append(start_date)
    if end_date:
        q += " AND t.date<=?"; params.append(end_date)
    if employee_id:
        q += " AND t.employee_id=?"; params.append(employee_id)

    q += " ORDER BY t.date DESC, t.id DESC"
    if limit:
        q += f" LIMIT {int(limit)}"

    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_transaction(tx_id):
    conn = get_connection()
    conn.execute("DELETE FROM transactions WHERE id=?", (tx_id,))
    conn.commit()
    conn.close()


def get_summary(start_date, end_date):
    """Totals by transaction type for a date range."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT type, SUM(amount) AS total
           FROM transactions
           WHERE date BETWEEN ? AND ?
           GROUP BY type""",
        (start_date, end_date),
    ).fetchall()
    conn.close()
    return {r["type"]: r["total"] for r in rows}


def get_daily_series(start_date, end_date):
    """Day-by-day breakdown: {date: {type: total}}"""
    conn = get_connection()
    rows = conn.execute(
        """SELECT date, type, SUM(amount) AS total
           FROM transactions
           WHERE date BETWEEN ? AND ?
           GROUP BY date, type
           ORDER BY date""",
        (start_date, end_date),
    ).fetchall()
    conn.close()
    result = {}
    for r in rows:
        result.setdefault(r["date"], {})[r["type"]] = r["total"]
    return result


def get_monthly_series(year):
    """Month-by-month breakdown for a year: {month: {type: total}}"""
    conn = get_connection()
    rows = conn.execute(
        """SELECT strftime('%m', date) AS month, type, SUM(amount) AS total
           FROM transactions
           WHERE strftime('%Y', date)=?
           GROUP BY month, type
           ORDER BY month""",
        (str(year),),
    ).fetchall()
    conn.close()
    result = {}
    for r in rows:
        result.setdefault(r["month"], {})[r["type"]] = r["total"]
    return result


# ═══════════════════════════════ DEBTS ═══════════════════════════════════

def add_debt(date, debt_type, party_name, amount, notes=None):
    conn = get_connection()
    conn.execute(
        "INSERT INTO debts (date, debt_type, party_name, amount, notes) VALUES (?,?,?,?,?)",
        (date, debt_type, party_name, amount, notes),
    )
    conn.commit()
    conn.close()


def get_debts(debt_type=None, is_paid=None):
    conn = get_connection()
    q = "SELECT * FROM debts WHERE 1=1"
    params = []
    if debt_type:
        q += " AND debt_type=?"; params.append(debt_type)
    if is_paid is not None:
        q += " AND is_paid=?"; params.append(int(is_paid))
    q += " ORDER BY date DESC"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def pay_debt(debt_id, payment):
    conn = get_connection()
    debt = conn.execute("SELECT * FROM debts WHERE id=?", (debt_id,)).fetchone()
    if debt:
        new_paid = (debt["paid_amount"] or 0) + payment
        is_paid = 1 if new_paid >= debt["amount"] else 0
        conn.execute(
            "UPDATE debts SET paid_amount=?, is_paid=? WHERE id=?",
            (new_paid, is_paid, debt_id),
        )
        conn.commit()
    conn.close()


def delete_debt(debt_id):
    conn = get_connection()
    conn.execute("DELETE FROM debts WHERE id=?", (debt_id,))
    conn.commit()
    conn.close()


# ═══════════════════════════════ DAYS ════════════════════════════════════

def get_day(date_str):
    conn = get_connection()
    row = conn.execute("SELECT * FROM days WHERE date=?", (date_str,)).fetchone()
    conn.close()
    return dict(row) if row else None


def close_day(date_str, actual_cash, expected_cash, notes=None):
    diff = actual_cash - expected_cash
    now = datetime.now().isoformat()
    conn = get_connection()
    conn.execute(
        """INSERT INTO days (date, status, actual_cash, expected_cash, difference, notes, closed_at)
           VALUES (?, 'closed', ?, ?, ?, ?, ?)
           ON CONFLICT(date) DO UPDATE SET
               status='closed',
               actual_cash   = excluded.actual_cash,
               expected_cash = excluded.expected_cash,
               difference    = excluded.difference,
               notes         = excluded.notes,
               closed_at     = excluded.closed_at""",
        (date_str, actual_cash, expected_cash, diff, notes, now),
    )
    conn.commit()
    conn.close()


def get_incomplete_days(look_back=14):
    """Recent days (excluding today) with no SALE record."""
    today = date.today()
    missing = []
    conn = get_connection()
    for i in range(1, look_back + 1):
        d = (today - timedelta(days=i)).isoformat()
        cnt = conn.execute(
            "SELECT COUNT(*) AS c FROM transactions WHERE date=? AND type='SALE'", (d,)
        ).fetchone()["c"]
        if cnt == 0:
            missing.append(d)
    conn.close()
    return missing[:10]


# ═══════════════════════════════ BACKUP ══════════════════════════════════

def export_backup():
    conn = get_connection()
    data = {
        "version":     "1.0",
        "exported_at": datetime.now().isoformat(),
        "settings":    [dict(r) for r in conn.execute("SELECT * FROM settings").fetchall()],
        "employees":   [dict(r) for r in conn.execute("SELECT * FROM employees").fetchall()],
        "transactions":[dict(r) for r in conn.execute("SELECT * FROM transactions").fetchall()],
        "debts":       [dict(r) for r in conn.execute("SELECT * FROM debts").fetchall()],
        "days":        [dict(r) for r in conn.execute("SELECT * FROM days").fetchall()],
    }
    conn.close()
    return json.dumps(data, ensure_ascii=False, indent=2)


def import_backup(json_str):
    data = json.loads(json_str)
    conn = get_connection()
    c = conn.cursor()
    try:
        c.execute("BEGIN")
        c.execute("DELETE FROM transactions")
        c.execute("DELETE FROM debts")
        c.execute("DELETE FROM days")
        c.execute("DELETE FROM employees")

        for r in data.get("employees", []):
            c.execute(
                "INSERT INTO employees (id,name,phone,is_active,notes,created_at) VALUES (?,?,?,?,?,?)",
                (r["id"], r["name"], r.get("phone"), r.get("is_active", 1),
                 r.get("notes"), r.get("created_at")),
            )
        for r in data.get("transactions", []):
            c.execute(
                """INSERT INTO transactions
                   (id,date,type,amount,category,employee_id,notes,shift,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (r["id"], r["date"], r["type"], r["amount"], r.get("category"),
                 r.get("employee_id"), r.get("notes"), r.get("shift"), r.get("created_at")),
            )
        for r in data.get("debts", []):
            c.execute(
                """INSERT INTO debts
                   (id,date,debt_type,party_name,amount,paid_amount,is_paid,notes,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (r["id"], r["date"], r["debt_type"], r["party_name"], r["amount"],
                 r.get("paid_amount", 0), r.get("is_paid", 0), r.get("notes"), r.get("created_at")),
            )
        for r in data.get("days", []):
            c.execute(
                """INSERT OR IGNORE INTO days
                   (id,date,status,expected_cash,actual_cash,difference,notes,closed_at,created_at)
                   VALUES (?,?,?,?,?,?,?,?,?)""",
                (r["id"], r["date"], r.get("status", "open"), r.get("expected_cash", 0),
                 r.get("actual_cash"), r.get("difference"), r.get("notes"),
                 r.get("closed_at"), r.get("created_at")),
            )
        for r in data.get("settings", []):
            if r["key"] != "pin":
                c.execute("INSERT OR REPLACE INTO settings VALUES (?,?)", (r["key"], r["value"]))

        conn.commit()
        return True, "تمت الاستعادة بنجاح ✅"
    except Exception as e:
        conn.rollback()
        return False, f"خطأ: {e}"
    finally:
        conn.close()
