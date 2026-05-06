import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "precision_alpha.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        email TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL,
        plan TEXT NOT NULL DEFAULT 'elite_ai',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS risk_settings (
        user_id INTEGER PRIMARY KEY,
        account_size REAL NOT NULL DEFAULT 500,
        risk_percent REAL NOT NULL DEFAULT 1,
        daily_loss_percent REAL NOT NULL DEFAULT 3,
        max_open_trades INTEGER NOT NULL DEFAULT 3,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS paper_trades (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        ticker TEXT NOT NULL,
        entry REAL NOT NULL,
        stop REAL NOT NULL,
        target REAL NOT NULL,
        shares INTEGER NOT NULL,
        risk_amount REAL NOT NULL,
        score INTEGER NOT NULL,
        status TEXT NOT NULL DEFAULT 'OPEN',
        pnl REAL DEFAULT 0,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        closed_at TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS broker_settings (
        user_id INTEGER PRIMARY KEY,
        broker_name TEXT NOT NULL DEFAULT 'Alpaca Paper',
        api_key_saved INTEGER NOT NULL DEFAULT 0,
        api_secret_saved INTEGER NOT NULL DEFAULT 0,
        paper_only INTEGER NOT NULL DEFAULT 1,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cur.execute("INSERT OR IGNORE INTO users (id, email, password, plan) VALUES (1, 'master', 'alpha2026', 'elite_ai')")
    cur.execute("INSERT OR IGNORE INTO risk_settings (user_id, account_size, risk_percent, daily_loss_percent, max_open_trades) VALUES (1, 500, 1, 3, 3)")
    conn.commit()
    conn.close()
