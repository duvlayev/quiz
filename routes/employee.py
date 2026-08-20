"""Xodimlar uchun sahifalar: ismini kiritish, guruh tanlash, o'yin ekrani."""
from flask import Blueprint, redirect, render_template, request, session, url_for

import models

employee_bp = Blueprint("employee", __name__)


@employee_bp.route("/")
def index():
    user_id = session.get("user_id")
    if user_id:
        user = models.get_user(user_id)
        if user:
            return redirect(url_for("employee.play"))
        session.pop("user_id", None)
    groups = models.get_all_groups(active_only=True)
    return render_template("employee_join.html", groups=groups)


@employee_bp.route("/join", methods=["POST"])
def join():
    name = (request.form.get("name") or "").strip()
    group_id = request.form.get("group_id", type=int)
    groups = models.get_all_groups(active_only=True)
    valid_ids = [g["id"] for g in groups]

    if not name:
        return render_template("employee_join.html", groups=groups, error="Iltimos, ismingizni kiriting."), 400
    if len(name) > 50:
        name = name[:50]
    if not group_id or group_id not in valid_ids:
        return render_template("employee_join.html", groups=groups, error="Iltimos, guruhingizni tanlang."), 400

    user_id = models.create_user(name, group_id)
    session["user_id"] = user_id
    return redirect(url_for("employee.play"))


@employee_bp.route("/play")
def play():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("employee.index"))
    user = models.get_user(user_id)
    if not user:
        session.pop("user_id", None)
        return redirect(url_for("employee.index"))
    groups = models.get_all_groups(active_only=True)
    group = models.get_group(user["group_id"]) if user["group_id"] else None
    return render_template("employee_play.html", user=user, group=group, groups=groups)


@employee_bp.route("/change-group", methods=["GET", "POST"])
def change_group():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("employee.index"))
    user = models.get_user(user_id)
    if not user:
        session.pop("user_id", None)
        return redirect(url_for("employee.index"))
    groups = models.get_all_groups(active_only=True)

    if request.method == "POST":
        new_group_id = request.form.get("group_id", type=int)
        valid_ids = [g["id"] for g in groups]
        if new_group_id and new_group_id in valid_ids:
            models.update_user_group(user_id, new_group_id)
        return redirect(url_for("employee.play"))

    return render_template("employee_change_group.html", user=user, groups=groups)
