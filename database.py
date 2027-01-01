import sqlite3
from datetime import datetime

def init_db():
    conn = sqlite3.connect("history.db")
    conn.execute("""CREATE TABLE IF NOT EXISTS history
                    (id INTEGER PRIMARY KEY AUTOINCREMENT,
                     check_type TEXT,
                     result TEXT,
                     date TEXT)""")
    conn.commit()
    conn.close()

def save_history(check_type, result):
    conn = sqlite3.connect("history.db")
    conn.execute("INSERT INTO history (check_type, result, date) VALUES (?, ?, ?)",
                 (check_type, result, datetime.now().strftime("%d-%m-%Y %H:%M")))
    conn.commit()
    conn.close()

def get_history():
    conn = sqlite3.connect("history.db")
    rows = conn.execute("SELECT check_type, result, date FROM history ORDER BY id DESC").fetchall()
    conn.close()
    return rows
