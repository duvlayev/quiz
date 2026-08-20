"""
Ulangan WebSocket clientlarini kuzatib boruvchi va ularga xabar
yuboruvchi (broadcast) yordamchi modul.

Bu Socket.IO emas - brauzerning o'zidagi native WebSocket API bilan
ishlaydi, shuning uchun hech qanday tashqi JS kutubxona kerak emas.
"""
import json
import threading

_lock = threading.Lock()
_connections = {}  # id(ws) -> connection info dict


def register(ws, role, group_id=None, user_id=None):
    with _lock:
        _connections[id(ws)] = {
            "ws": ws,
            "role": role,
            "group_id": group_id,
            "user_id": user_id,
            "send_lock": threading.Lock(),
        }


def unregister(ws):
    with _lock:
        _connections.pop(id(ws), None)


def update_group(ws, group_id):
    with _lock:
        conn = _connections.get(id(ws))
        if conn:
            conn["group_id"] = group_id


def _send(conn, payload):
    try:
        data = json.dumps(payload, ensure_ascii=False)
    except (TypeError, ValueError):
        return
    try:
        with conn["send_lock"]:
            conn["ws"].send(data)
    except Exception:
        # Ulanish uzilgan bo'lishi mumkin - jim o'tkazib yuboramiz,
        # tozalash unregister() orqali amalga oshadi.
        pass


def broadcast_all(payload):
    with _lock:
        conns = list(_connections.values())
    for c in conns:
        _send(c, payload)


def broadcast_group(group_id, payload):
    with _lock:
        conns = [c for c in _connections.values() if c["group_id"] == group_id]
    for c in conns:
        _send(c, payload)


def broadcast_admins(payload):
    with _lock:
        conns = [c for c in _connections.values() if c["role"] == "admin"]
    for c in conns:
        _send(c, payload)


def send_to_user(user_id, payload):
    with _lock:
        conns = [c for c in _connections.values() if c["user_id"] == user_id]
    for c in conns:
        _send(c, payload)


def connected_employee_count():
    with _lock:
        return len([c for c in _connections.values() if c["role"] == "employee"])
