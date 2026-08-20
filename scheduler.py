"""
Kunlik (har kuni 17:00) va haftalik (juma 17:00) g'olibni avtomatik
e'lon qilish uchun sodda background thread.

Cron talab qilinmaydi - bu oddiy Python thread bo'lib, server ishga
tushgan paytdan boshlab har 20 soniyada joriy vaqtni tekshirib turadi.
Server qayta ishga tushirilsa ham, announcements jadvali tufayli bir xil
kun/hafta uchun ikki marta e'lon qilinmaydi.
"""
import threading
import time
from datetime import datetime

import config
import models
import ws_manager


def _week_key(dt):
    iso = dt.isocalendar()
    return f"{iso[0]}-W{iso[1]:02d}"


def _announce_daily(dt):
    date_str = dt.date().isoformat()
    if models.is_announced("daily", date_str):
        return
    results = models.get_daily_results(date_str)
    if results:
        top = max(r["points"] for r in results)
        winners = [r for r in results if r["points"] == top]
        ws_manager.broadcast_all({
            "type": "daily_winner",
            "date": date_str,
            "winners": winners,
            "results": results,
        })
    models.mark_announced("daily", date_str)


def _announce_weekly(dt):
    key = _week_key(dt)
    if models.is_announced("weekly", key):
        return
    results = models.get_weekly_results(key)
    if results:
        top = max(r["points"] for r in results)
        winners = [r for r in results if r["points"] == top]
        ws_manager.broadcast_all({
            "type": "weekly_winner",
            "week": key,
            "winners": winners,
            "results": results,
        })
    models.mark_announced("weekly", key)


def _loop():
    while True:
        try:
            now = datetime.now()
            if now.hour == config.DAILY_ANNOUNCE_HOUR and now.minute == config.DAILY_ANNOUNCE_MINUTE:
                _announce_daily(now)
                if now.weekday() == config.WEEKLY_ANNOUNCE_WEEKDAY:
                    _announce_weekly(now)
                time.sleep(61)  # shu daqiqadan o'tib ketamiz, qayta ishga tushmasin
                continue
        except Exception as exc:  # pragma: no cover - defensiv, thread o'lib qolmasin
            print(f"[scheduler] xatolik: {exc}")
        time.sleep(20)


def start_scheduler():
    t = threading.Thread(target=_loop, daemon=True)
    t.start()
    return t
