import sqlite3
import hashlib
from datetime import datetime

def init_db():
    conn = sqlite3.connect("history.db")
    conn.execute("""CREATE TABLE IF NOT EXISTS history
                    (id INTEGER PRIMARY KEY AUTOINCREMENT,
                     check_type TEXT,
                     result TEXT,
                     date TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS users
                    (id INTEGER PRIMARY KEY AUTOINCREMENT,
                     username TEXT UNIQUE,
                     password TEXT)""")
    conn.commit()
    conn.close()

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def register_user(username, password):
    try:
        conn = sqlite3.connect("history.db")
        conn.execute("INSERT INTO users (username, password) VALUES (?, ?)",
                     (username, hash_password(password)))
        conn.commit()
        conn.close()
        return True
    except sqlite3.IntegrityError:
        return False

def login_user(username, password):
    conn = sqlite3.connect("history.db")
    row = conn.execute("SELECT * FROM users WHERE username=? AND password=?",
                       (username, hash_password(password))).fetchone()
    conn.close()
    return row is not None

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
