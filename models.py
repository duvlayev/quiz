"""
Ma'lumotlar bazasi bilan ishlash uchun barcha funksiyalar shu yerda joylashgan.
Boshqa modullar (routes, game_engine) to'g'ridan-to'g'ri SQL yozmaydi,
faqat shu modul funksiyalaridan foydalanadi.
"""
import random

from database import get_conn, get_write_conn


def _rows_to_dicts(rows):
    return [dict(r) for r in rows]


# ---------------------------------------------------------------- guruhlar
def get_all_groups(active_only=False):
    q = "SELECT * FROM groups"
    if active_only:
        q += " WHERE active = 1"
    q += " ORDER BY id"
    with get_conn() as conn:
        return _rows_to_dicts(conn.execute(q).fetchall())


def get_group(group_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM groups WHERE id = ?", (group_id,)).fetchone()
        return dict(row) if row else None


def create_group(name, color):
    with get_write_conn() as conn:
        cur = conn.execute(
            "INSERT INTO groups (name, color, active) VALUES (?, ?, 1)", (name, color)
        )
        return cur.lastrowid


def update_group(group_id, name=None, color=None, active=None):
    fields, values = [], []
    if name is not None and name != "":
        fields.append("name = ?")
        values.append(name)
    if color is not None and color != "":
        fields.append("color = ?")
        values.append(color)
    if active is not None:
        fields.append("active = ?")
        values.append(1 if active else 0)
    if not fields:
        return
    values.append(group_id)
    with get_write_conn() as conn:
        conn.execute(f"UPDATE groups SET {', '.join(fields)} WHERE id = ?", values)


def toggle_group_active(group_id):
    with get_write_conn() as conn:
        conn.execute("UPDATE groups SET active = 1 - active WHERE id = ?", (group_id,))


def get_group_members(group_id):
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM users WHERE group_id = ? ORDER BY name", (group_id,)
        ).fetchall()
        return _rows_to_dicts(rows)


# ----------------------------------------------------------------- xodimlar
def create_user(name, group_id):
    with get_write_conn() as conn:
        cur = conn.execute(
            "INSERT INTO users (name, group_id) VALUES (?, ?)", (name, group_id)
        )
        return cur.lastrowid


def get_user(user_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return dict(row) if row else None


def get_all_users():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT * FROM users ORDER BY created_at DESC"
        ).fetchall()
        return _rows_to_dicts(rows)


def update_user_group(user_id, new_group_id):
    user = get_user(user_id)
    if not user:
        return
    old_group_id = user["group_id"]
    if old_group_id == new_group_id:
        return
    with get_write_conn() as conn:
        conn.execute(
            "UPDATE users SET group_id = ?, updated_at = datetime('now') WHERE id = ?",
            (new_group_id, user_id),
        )
        conn.execute(
            """INSERT INTO group_change_log (user_id, old_group_id, new_group_id)
               VALUES (?, ?, ?)""",
            (user_id, old_group_id, new_group_id),
        )


def delete_user(user_id):
    with get_write_conn() as conn:
        conn.execute("DELETE FROM users WHERE id = ?", (user_id,))


def get_group_change_log(limit=50):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT gcl.*, u.name AS user_name,
                      og.name AS old_group_name, ng.name AS new_group_name
               FROM group_change_log gcl
               JOIN users u ON u.id = gcl.user_id
               LEFT JOIN groups og ON og.id = gcl.old_group_id
               LEFT JOIN groups ng ON ng.id = gcl.new_group_id
               ORDER BY gcl.changed_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
        return _rows_to_dicts(rows)


# ---------------------------------------------------------------- savollar
def list_questions(active_only=False):
    q = "SELECT * FROM questions"
    if active_only:
        q += " WHERE active = 1"
    q += " ORDER BY id DESC"
    with get_conn() as conn:
        return _rows_to_dicts(conn.execute(q).fetchall())


def get_question(question_id):
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
        return dict(row) if row else None


def create_question(question, a, b, c, d, correct, category="", difficulty=""):
    with get_write_conn() as conn:
        cur = conn.execute(
            """INSERT INTO questions
               (question, option_a, option_b, option_c, option_d, correct_option, category, difficulty, active)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)""",
            (question, a, b, c, d, correct, category, difficulty),
        )
        return cur.lastrowid


def update_question(question_id, **fields):
    allowed = {"question", "option_a", "option_b", "option_c", "option_d",
               "correct_option", "category", "difficulty"}
    sets, values = [], []
    for k, v in fields.items():
        if k in allowed and v is not None:
            sets.append(f"{k} = ?")
            values.append(v)
    if not sets:
        return
    values.append(question_id)
    with get_write_conn() as conn:
        conn.execute(f"UPDATE questions SET {', '.join(sets)} WHERE id = ?", values)


def toggle_question_active(question_id):
    with get_write_conn() as conn:
        conn.execute("UPDATE questions SET active = 1 - active WHERE id = ?", (question_id,))


def delete_question(question_id):
    with get_write_conn() as conn:
        conn.execute("DELETE FROM questions WHERE id = ?", (question_id,))


def pick_random_questions(count):
    with get_conn() as conn:
        rows = conn.execute("SELECT id FROM questions WHERE active = 1").fetchall()
    ids = [r["id"] for r in rows]
    random.shuffle(ids)
    if count and count > 0:
        ids = ids[:count]
    return ids


def import_questions_csv(rows):
    """rows: har biri (question, a, b, c, d, correct, category, difficulty) tuple."""
    inserted = 0
    with get_write_conn() as conn:
        for r in rows:
            conn.execute(
                """INSERT INTO questions
                   (question, option_a, option_b, option_c, option_d, correct_option, category, difficulty, active)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1)""",
                r,
            )
            inserted += 1
    return inserted


# ------------------------------------------------------------------- o'yin
def create_game(question_ids, time_per_question, points_correct):
    with get_write_conn() as conn:
        cur = conn.execute(
            """INSERT INTO games (status, question_count, time_per_question, points_correct)
               VALUES ('RUNNING', ?, ?, ?)""",
            (len(question_ids), time_per_question, points_correct),
        )
        game_id = cur.lastrowid
        for idx, qid in enumerate(question_ids):
            conn.execute(
                "INSERT INTO game_questions (game_id, question_id, order_index) VALUES (?, ?, ?)",
                (game_id, qid, idx),
            )
        return game_id


def update_game_status(game_id, status, finished=False):
    with get_write_conn() as conn:
        if finished:
            conn.execute(
                "UPDATE games SET status = ?, finished_at = datetime('now') WHERE id = ?",
                (status, game_id),
            )
        else:
            conn.execute("UPDATE games SET status = ? WHERE id = ?", (status, game_id))


def record_answer(game_id, question_id, group_id, user_id, option, is_correct):
    with get_write_conn() as conn:
        try:
            conn.execute(
                """INSERT INTO answers (game_id, question_id, group_id, user_id, option, is_correct)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (game_id, question_id, group_id, user_id, option, 1 if is_correct else 0),
            )
        except Exception:
            # Bu guruh shu savolga allaqachon javob bergan (UNIQUE cheklovi) - e'tibor bermaymiz
            pass


def add_score(group_id, game_id, points):
    with get_write_conn() as conn:
        conn.execute(
            "INSERT INTO scores (group_id, game_id, points) VALUES (?, ?, ?)",
            (group_id, game_id, points),
        )


def update_daily_result(date_str, group_id, points_delta):
    with get_write_conn() as conn:
        conn.execute(
            """INSERT INTO daily_results (date, group_id, points) VALUES (?, ?, ?)
               ON CONFLICT(date, group_id) DO UPDATE SET points = points + excluded.points""",
            (date_str, group_id, points_delta),
        )


def update_weekly_result(week_key, group_id, points_delta):
    with get_write_conn() as conn:
        conn.execute(
            """INSERT INTO weekly_results (week, group_id, points) VALUES (?, ?, ?)
               ON CONFLICT(week, group_id) DO UPDATE SET points = points + excluded.points""",
            (week_key, group_id, points_delta),
        )


def get_daily_results(date_str):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT dr.group_id, g.name, g.color, dr.points
               FROM daily_results dr JOIN groups g ON g.id = dr.group_id
               WHERE dr.date = ? ORDER BY dr.points DESC""",
            (date_str,),
        ).fetchall()
        return _rows_to_dicts(rows)


def get_weekly_results(week_key):
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT wr.group_id, g.name, g.color, wr.points
               FROM weekly_results wr JOIN groups g ON g.id = wr.group_id
               WHERE wr.week = ? ORDER BY wr.points DESC""",
            (week_key,),
        ).fetchall()
        return _rows_to_dicts(rows)


def is_announced(type_, key):
    with get_conn() as conn:
        row = conn.execute(
            "SELECT 1 FROM announcements WHERE type = ? AND announce_key = ?", (type_, key)
        ).fetchone()
        return row is not None


def mark_announced(type_, key):
    with get_write_conn() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO announcements (type, announce_key) VALUES (?, ?)",
            (type_, key),
        )
