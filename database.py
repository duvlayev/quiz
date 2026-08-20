"""
SQLite ulanish yordamchilari va sxema yaratish.

Har bir amal uchun qisqa umrli ulanish ochiladi (WAL rejimida), yozish
amallari esa global lock bilan ketma-ket bajariladi. Bu kichik LAN dastur
uchun eng sodda va barqaror yechim.
"""
import os
import sqlite3
import threading
from contextlib import contextmanager

import config

_write_lock = threading.Lock()


def _connect():
    os.makedirs(config.DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, timeout=15, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=15000")
    return conn


@contextmanager
def get_conn():
    """Faqat o'qish uchun ulanish."""
    conn = _connect()
    try:
        yield conn
    finally:
        conn.close()


@contextmanager
def get_write_conn():
    """Yozish amallari uchun ulanish (ketma-ket, lock bilan)."""
    with _write_lock:
        conn = _connect()
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


SCHEMA = """
CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    color TEXT NOT NULL DEFAULT '#3b82f6',
    active INTEGER NOT NULL DEFAULT 1
);

CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    group_id INTEGER REFERENCES groups(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    option_a TEXT NOT NULL,
    option_b TEXT NOT NULL,
    option_c TEXT NOT NULL,
    option_d TEXT NOT NULL,
    correct_option TEXT NOT NULL CHECK (correct_option IN ('A','B','C','D')),
    category TEXT DEFAULT '',
    difficulty TEXT DEFAULT '',
    active INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    status TEXT NOT NULL DEFAULT 'RUNNING',
    question_count INTEGER NOT NULL,
    time_per_question INTEGER NOT NULL,
    points_correct INTEGER NOT NULL DEFAULT 10,
    started_at TEXT NOT NULL DEFAULT (datetime('now')),
    finished_at TEXT
);

CREATE TABLE IF NOT EXISTS game_questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(id),
    order_index INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS answers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(id),
    group_id INTEGER NOT NULL REFERENCES groups(id),
    user_id INTEGER NOT NULL REFERENCES users(id),
    option TEXT NOT NULL,
    is_correct INTEGER NOT NULL,
    answered_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(game_id, question_id, group_id)
);

CREATE TABLE IF NOT EXISTS scores (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    group_id INTEGER NOT NULL REFERENCES groups(id),
    game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    points INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT NOT NULL,
    group_id INTEGER NOT NULL REFERENCES groups(id),
    points INTEGER NOT NULL DEFAULT 0,
    UNIQUE(date, group_id)
);

CREATE TABLE IF NOT EXISTS weekly_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    week TEXT NOT NULL,
    group_id INTEGER NOT NULL REFERENCES groups(id),
    points INTEGER NOT NULL DEFAULT 0,
    UNIQUE(week, group_id)
);

CREATE TABLE IF NOT EXISTS group_change_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id),
    old_group_id INTEGER,
    new_group_id INTEGER,
    changed_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS announcements (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,
    announce_key TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(type, announce_key)
);
"""

DEFAULT_GROUPS = [
    ("Alfa", "#ef4444"),
    ("Beta", "#3b82f6"),
    ("Gamma", "#22c55e"),
    ("Delta", "#eab308"),
    ("Omega", "#a855f7"),
]

SAMPLE_QUESTIONS = [
    ("Python qaysi turdagi dasturlash tilidir?", "Kompilyator", "Interpretator", "Operatsion tizim", "Brauzer", "B", "Umumiy", "Oson"),
    ("Python dasturlash tilini kim yaratgan?", "Bill Gates", "Guido van Rossum", "Elon Musk", "Steve Jobs", "B", "Tarix", "O'rta"),
    ("HTML nima uchun ishlatiladi?", "Web sahifa tuzilishi", "Ma'lumotlar bazasi", "Server sozlash", "Rasm tahriri", "A", "Web", "Oson"),
    ("SQLite nima?", "Dasturlash tili", "Yengil ma'lumotlar bazasi", "Brauzer", "Operatsion tizim", "B", "Baza", "Oson"),
    ("Flask nima?", "Python web freymvorki", "Java kutubxonasi", "Ma'lumotlar bazasi", "Dizayn dasturi", "A", "Web", "O'rta"),
    ("1 baytda nechta bit bor?", "4", "8", "16", "32", "B", "Umumiy", "Oson"),
    ("WebSocket nima uchun kerak?", "Statik sahifa yaratish", "Real-time ikki tomonlama aloqa", "Rasm siqish", "Video render qilish", "B", "Web", "O'rta"),
    ("O'zbekiston poytaxti qaysi shahar?", "Samarqand", "Buxoro", "Toshkent", "Andijon", "C", "Geografiya", "Oson"),
    ("CSS nima uchun ishlatiladi?", "Sahifani stillashtirish", "Server dasturlash", "Ma'lumot saqlash", "Video yaratish", "A", "Web", "Oson"),
    ("JSON nimaning qisqartmasi?", "Java Standard Object Notation", "JavaScript Object Notation", "Java Source Open Network", "JavaScript Simple Output", "B", "Umumiy", "O'rta"),
    ("Git nima uchun ishlatiladi?", "Versiyalarni boshqarish", "Rasm tahrirlash", "Video montaj", "Musiqa yaratish", "A", "DevOps", "Oson"),
    ("API nimaning qisqartmasi?", "Application Programming Interface", "Automated Program Input", "Application Process Integration", "Advanced Programming Index", "A", "Umumiy", "O'rta"),
    ("Qaysi sayyora Quyosh tizimida eng katta?", "Yer", "Mars", "Yupiter", "Venera", "C", "Fan", "Oson"),
    ("RAM nima uchun ishlatiladi?", "Doimiy ma'lumot saqlash", "Vaqtinchalik xotira", "Video kartani sozlash", "Internetga ulanish", "B", "Umumiy", "O'rta"),
    ("Bir haftada nechta kun bor?", "5", "6", "7", "8", "C", "Umumiy", "Oson"),
]


def init_db():
    with get_write_conn() as conn:
        conn.executescript(SCHEMA)
        cur = conn.execute("SELECT COUNT(*) AS c FROM groups")
        if cur.fetchone()["c"] == 0:
            conn.executemany(
                "INSERT INTO groups (name, color, active) VALUES (?, ?, 1)",
                DEFAULT_GROUPS,
            )
        cur = conn.execute("SELECT COUNT(*) AS c FROM questions")
        if cur.fetchone()["c"] == 0:
            conn.executemany(
                """INSERT INTO questions
                   (question, option_a, option_b, option_c, option_d, correct_option, category, difficulty, active)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                SAMPLE_QUESTIONS,
            )
