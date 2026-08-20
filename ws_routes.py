"""
WebSocket endpointlari.

Brauzerning o'zidagi native WebSocket API ishlatiladi (`new WebSocket(...)`),
shuning uchun hech qanday tashqi JS kutubxona (masalan socket.io.js) shart
emas - bu internet/CDN'ga bog'liqlikni butunlay yo'q qiladi.
"""
import json

from flask import session
from flask_sock import Sock

import game_engine
import models
import ws_manager

sock = Sock()


def register_ws(app):
    sock.init_app(app)

    @sock.route("/ws/employee")
    def ws_employee(ws):
        user_id = session.get("user_id")
        if not user_id:
            ws.close()
            return
        user = models.get_user(user_id)
        if not user:
            ws.close()
            return

        ws_manager.register(ws, role="employee", group_id=user["group_id"], user_id=user_id)
        try:
            ws.send(json.dumps(game_engine.engine.get_state_payload(), ensure_ascii=False))
            while True:
                raw = ws.receive()
                if raw is None:
                    break
                try:
                    data = json.loads(raw)
                except (ValueError, TypeError):
                    continue

                msg_type = data.get("type")
                if msg_type == "submit_answer":
                    fresh_user = models.get_user(user_id)
                    if not fresh_user or not fresh_user["group_id"]:
                        ws.send(json.dumps({"type": "answer_ack", "status": "no_group"}))
                        continue
                    result = game_engine.engine.submit_answer(
                        fresh_user["group_id"], user_id, data.get("option", "")
                    )
                    ws.send(json.dumps({"type": "answer_ack", **result}, ensure_ascii=False))
                elif msg_type == "ping":
                    ws.send(json.dumps({"type": "pong"}))
        except Exception:
            pass
        finally:
            ws_manager.unregister(ws)

    @sock.route("/ws/admin")
    def ws_admin(ws):
        if not session.get("is_admin"):
            ws.close()
            return

        ws_manager.register(ws, role="admin")
        try:
            ws.send(json.dumps(game_engine.engine.get_state_payload(), ensure_ascii=False))
            employee_count = ws_manager.connected_employee_count()
            ws.send(json.dumps({"type": "employee_count", "count": employee_count}))
            while True:
                raw = ws.receive()
                if raw is None:
                    break
                try:
                    data = json.loads(raw)
                except (ValueError, TypeError):
                    continue

                cmd = data.get("type")
                try:
                    if cmd == "next_question":
                        game_engine.engine.admin_next()
                    elif cmd == "pause":
                        game_engine.engine.admin_pause()
                    elif cmd == "resume":
                        game_engine.engine.admin_resume()
                    elif cmd == "finish":
                        game_engine.engine.admin_finish()
                    elif cmd == "ping":
                        ws.send(json.dumps({"type": "pong"}))
                except Exception as exc:
                    ws.send(json.dumps({"type": "error", "message": str(exc)}, ensure_ascii=False))
        except Exception:
            pass
        finally:
            ws_manager.unregister(ws)
