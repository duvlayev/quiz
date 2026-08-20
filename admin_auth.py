"""
Admin login/parolni boshqarish.

Parol kod ichida ochiq saqlanmaydi - u data/admin_config.json faylida
hash ko'rinishida saqlanadi. Birinchi marta ishga tushirilganda standart
"admin / admin123" yaratiladi va uni scripts/set_admin_password.py orqali
albatta o'zgartirish tavsiya etiladi.
"""
import json
import os

from werkzeug.security import check_password_hash, generate_password_hash

import config

DEFAULT_USERNAME = "admin"
DEFAULT_PASSWORD = "admin123"


def _ensure_config():
    if os.path.exists(config.ADMIN_CONFIG_PATH):
        return
    os.makedirs(config.DATA_DIR, exist_ok=True)
    data = {
        "username": DEFAULT_USERNAME,
        "password_hash": generate_password_hash(DEFAULT_PASSWORD),
    }
    with open(config.ADMIN_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(
        "!!! DIQQAT: standart admin login/parol -> admin / admin123\n"
        "!!! Iltimos, uni darhol 'python scripts/set_admin_password.py' orqali o'zgartiring."
    )


def _load():
    _ensure_config()
    with open(config.ADMIN_CONFIG_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def verify_admin(username, password):
    data = _load()
    if not username or username != data.get("username"):
        return False
    return check_password_hash(data.get("password_hash", ""), password or "")


def set_admin_password(username, new_password):
    _ensure_config()
    data = _load()
    data["username"] = username or data.get("username", DEFAULT_USERNAME)
    data["password_hash"] = generate_password_hash(new_password)
    with open(config.ADMIN_CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
