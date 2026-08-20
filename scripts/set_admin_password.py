"""
Admin login/parolini o'rnatish yoki o'zgartirish uchun buyruq qatori vositasi.

Ishlatish:
    python scripts/set_admin_password.py
"""
import getpass
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import admin_auth  # noqa: E402


def main():
    print("=== Admin parolini o'rnatish ===")
    username = input("Admin login [admin]: ").strip() or "admin"
    password = getpass.getpass("Yangi parol: ")
    confirm = getpass.getpass("Parolni tasdiqlang: ")

    if password != confirm:
        print("Xatolik: parollar bir-biriga mos emas.")
        sys.exit(1)
    if len(password) < 4:
        print("Xatolik: parol kamida 4 belgidan iborat bo'lishi kerak.")
        sys.exit(1)

    admin_auth.set_admin_password(username, password)
    print(f"Tayyor! Admin login: '{username}' uchun yangi parol o'rnatildi.")


if __name__ == "__main__":
    main()
