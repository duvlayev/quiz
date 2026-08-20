"""Admin panel yo'llari (routes)."""
import csv
import io
from datetime import date
from functools import wraps

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

import admin_auth
import config
import game_engine
import models

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin.login"))
        return f(*args, **kwargs)
    return wrapper


# --------------------------------------------------------------- login/logout
@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if session.get("is_admin"):
        return redirect(url_for("admin.dashboard"))
    error = None
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        if admin_auth.verify_admin(username, password):
            session["is_admin"] = True
            return redirect(url_for("admin.dashboard"))
        error = "Login yoki parol noto'g'ri."
    return render_template("admin_login.html", error=error)


@admin_bp.route("/logout")
def logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin.login"))


# ------------------------------------------------------------------- dashboard
@admin_bp.route("/")
@login_required
def dashboard():
    groups = models.get_all_groups(active_only=True)
    today = date.today().isoformat()
    daily_rows = models.get_daily_results(today)
    daily = {r["group_id"]: r["points"] for r in daily_rows}
    state = game_engine.engine.get_state_payload()
    employee_count = len(models.get_all_users())
    return render_template(
        "admin_dashboard.html",
        groups=groups,
        daily=daily,
        state=state,
        employee_count=employee_count,
    )


# --------------------------------------------------------------------- guruhlar
@admin_bp.route("/groups", methods=["GET", "POST"])
@login_required
def groups():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "create":
            name = (request.form.get("name") or "").strip()
            color = request.form.get("color") or "#3b82f6"
            if name:
                models.create_group(name, color)
            else:
                flash("Guruh nomini kiriting.")
        elif action == "update":
            gid = request.form.get("group_id", type=int)
            models.update_group(gid, name=request.form.get("name"), color=request.form.get("color"))
        elif action == "toggle":
            gid = request.form.get("group_id", type=int)
            models.toggle_group_active(gid)
        return redirect(url_for("admin.groups"))

    all_groups = models.get_all_groups()
    members = {g["id"]: models.get_group_members(g["id"]) for g in all_groups}
    return render_template("admin_groups.html", groups=all_groups, members=members)


# --------------------------------------------------------------------- xodimlar
@admin_bp.route("/employees", methods=["GET", "POST"])
@login_required
def employees():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "delete":
            models.delete_user(request.form.get("user_id", type=int))
        elif action == "move":
            uid = request.form.get("user_id", type=int)
            gid = request.form.get("group_id", type=int)
            if uid and gid:
                models.update_user_group(uid, gid)
        return redirect(url_for("admin.employees"))

    users = models.get_all_users()
    groups = {g["id"]: g for g in models.get_all_groups()}
    all_groups = models.get_all_groups(active_only=True)
    logs = models.get_group_change_log(50)
    return render_template(
        "admin_employees.html", users=users, groups=groups, all_groups=all_groups, logs=logs
    )


# --------------------------------------------------------------------- savollar
@admin_bp.route("/questions", methods=["GET", "POST"])
@login_required
def questions():
    if request.method == "POST":
        action = request.form.get("action")
        if action == "create":
            models.create_question(
                (request.form.get("question") or "").strip(),
                (request.form.get("option_a") or "").strip(),
                (request.form.get("option_b") or "").strip(),
                (request.form.get("option_c") or "").strip(),
                (request.form.get("option_d") or "").strip(),
                (request.form.get("correct_option") or "A").strip().upper(),
                (request.form.get("category") or "").strip(),
                (request.form.get("difficulty") or "").strip(),
            )
        elif action == "update":
            qid = request.form.get("question_id", type=int)
            models.update_question(
                qid,
                question=request.form.get("question"),
                option_a=request.form.get("option_a"),
                option_b=request.form.get("option_b"),
                option_c=request.form.get("option_c"),
                option_d=request.form.get("option_d"),
                correct_option=(request.form.get("correct_option") or "A").upper(),
                category=request.form.get("category"),
                difficulty=request.form.get("difficulty"),
            )
        elif action == "toggle":
            models.toggle_question_active(request.form.get("question_id", type=int))
        elif action == "delete":
            models.delete_question(request.form.get("question_id", type=int))
        elif action == "import_csv":
            file = request.files.get("csv_file")
            if file and file.filename:
                content = file.read().decode("utf-8-sig", errors="ignore")
                reader = csv.reader(io.StringIO(content))
                rows = []
                for row in reader:
                    if not row or row[0].strip().lower() == "question":
                        continue  # header yoki bo'sh qatorni o'tkazib yuboramiz
                    if len(row) < 6:
                        continue
                    q, a, b, c, d, correct = row[:6]
                    category = row[6] if len(row) > 6 else ""
                    difficulty = row[7] if len(row) > 7 else ""
                    rows.append((q.strip(), a.strip(), b.strip(), c.strip(), d.strip(),
                                  correct.strip().upper()[:1] or "A", category.strip(), difficulty.strip()))
                if rows:
                    models.import_questions_csv(rows)
                    flash(f"{len(rows)} ta savol import qilindi.")
        return redirect(url_for("admin.questions"))

    qs = models.list_questions()
    return render_template("admin_questions.html", questions=qs)


# -------------------------------------------------------------------------- o'yin
@admin_bp.route("/game/new", methods=["GET", "POST"])
@login_required
def new_game():
    active_count = len(models.list_questions(active_only=True))
    if request.method == "POST":
        count = request.form.get("question_count", type=int) or config.DEFAULT_QUESTION_COUNT
        time_per_q = request.form.get("time_per_question", type=int) or config.DEFAULT_TIME_PER_QUESTION
        points = request.form.get("points_correct", type=int) or config.DEFAULT_POINTS_CORRECT
        try:
            game_engine.engine.start_game(count, time_per_q, points)
        except RuntimeError as exc:
            return render_template(
                "admin_new_game.html", active_count=active_count, error=str(exc), config=config
            )
        return redirect(url_for("admin.game_control"))
    return render_template("admin_new_game.html", active_count=active_count, error=None, config=config)


@admin_bp.route("/game")
@login_required
def game_control():
    return render_template("admin_game_control.html")


@admin_bp.route("/game/reset", methods=["POST"])
@login_required
def game_reset():
    game_engine.engine.back_to_idle()
    return redirect(url_for("admin.dashboard"))


# ----------------------------------------------------------------------- natijalar
@admin_bp.route("/results")
@login_required
def results():
    today = date.today().isoformat()
    iso = date.today().isocalendar()
    week_key = f"{iso[0]}-W{iso[1]:02d}"
    daily = models.get_daily_results(today)
    weekly = models.get_weekly_results(week_key)
    return render_template(
        "admin_results.html", daily=daily, weekly=weekly, today=today, week_key=week_key
    )
