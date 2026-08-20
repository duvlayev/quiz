"""
O'yinning markaziy "miyasi".

MUHIM PRINSIP: barcha muhim hisob-kitob (birinchi javobni aniqlash,
to'g'ri/noto'g'ri tekshirish, ball berish, guruhni lock qilish) faqat
shu modulda, ya'ni SERVER tomonida amalga oshiriladi. Client faqat
holatni ko'rsatadi, hech narsani hisoblamaydi.

Bitta jarayonda faqat bitta faol o'yin bo'lishi mumkin (state machine).
"""
import threading
import time
from datetime import date

import config
import models
import ws_manager


class GameState:
    IDLE = "IDLE"                      # hali hech qanday o'yin boshlanmagan
    QUESTION_ACTIVE = "QUESTION_ACTIVE"
    PAUSED = "PAUSED"
    QUESTION_FINISHED = "QUESTION_FINISHED"
    GAME_FINISHED = "GAME_FINISHED"


class GameEngine:
    def __init__(self):
        self.lock = threading.RLock()
        self._reset_state()

    # ---------------------------------------------------------- yordamchi
    def _reset_state(self):
        self.game_id = None
        self.status = GameState.IDLE
        self.question_ids = []
        self.current_index = -1
        self.current_question = None
        self.time_per_question = config.DEFAULT_TIME_PER_QUESTION
        self.points_correct = config.DEFAULT_POINTS_CORRECT
        self.time_left = 0
        self.locked_groups = set()
        self.winner_group_id = None
        self._stop_timer = threading.Event()
        self.game_scores = {}
        self._advance_token = 0

    # -------------------------------------------------------- admin: start
    def start_game(self, question_count, time_per_question, points_correct=None):
        with self.lock:
            if self.status in (GameState.QUESTION_ACTIVE, GameState.PAUSED):
                raise RuntimeError("Boshqa o'yin allaqachon faol. Avval uni yakunlang.")
            q_ids = models.pick_random_questions(question_count)
            if not q_ids:
                raise RuntimeError("Aktiv savollar mavjud emas. Avval savollar qo'shing.")
            time_per_question = max(3, int(time_per_question or config.DEFAULT_TIME_PER_QUESTION))
            points_correct = int(points_correct or config.DEFAULT_POINTS_CORRECT)
            game_id = models.create_game(q_ids, time_per_question, points_correct)

            self._reset_state()
            self.game_id = game_id
            self.question_ids = q_ids
            self.time_per_question = time_per_question
            self.points_correct = points_correct
            self.game_scores = {g["id"]: 0 for g in models.get_all_groups(active_only=True)}
            self._advance_to_question(0)

    # ------------------------------------------------------- savol o'tishi
    def _advance_to_question(self, index):
        """self.lock ushlab turilgan holda chaqirilishi kerak."""
        self._stop_timer.set()
        self.current_index = index
        if index >= len(self.question_ids):
            self._finish_game()
            return
        qid = self.question_ids[index]
        self.current_question = models.get_question(qid)
        self.locked_groups = set()
        self.winner_group_id = None
        self.time_left = self.time_per_question
        self.status = GameState.QUESTION_ACTIVE

        ws_manager.broadcast_all({
            "type": "question",
            "index": index + 1,
            "total": len(self.question_ids),
            "question": self._public_question_payload(),
            "time_left": self.time_left,
            "scoreboard": self._scoreboard_payload(),
        })
        self._start_timer()

    def _public_question_payload(self):
        q = self.current_question
        return {
            "id": q["id"],
            "text": q["question"],
            "option_a": q["option_a"],
            "option_b": q["option_b"],
            "option_c": q["option_c"],
            "option_d": q["option_d"],
            "category": q.get("category") or "",
        }

    # ------------------------------------------------------------- timer
    def _start_timer(self):
        stop_event = threading.Event()
        self._stop_timer = stop_event
        t = threading.Thread(target=self._timer_loop, args=(stop_event,), daemon=True)
        t.start()

    def _timer_loop(self, stop_event):
        while True:
            time.sleep(1)
            if stop_event.is_set():
                return
            with self.lock:
                if self.status != GameState.QUESTION_ACTIVE or stop_event.is_set():
                    return
                self.time_left -= 1
                tl = self.time_left
            if stop_event.is_set():
                return
            ws_manager.broadcast_all({"type": "tick", "time_left": max(tl, 0)})
            if tl <= 0:
                with self.lock:
                    if self.status == GameState.QUESTION_ACTIVE and not stop_event.is_set():
                        self._finish_question(timeout=True)
                return

    # --------------------------------------------------- xodim javob beradi
    def submit_answer(self, group_id, user_id, option):
        option = (option or "").strip().upper()
        if option not in ("A", "B", "C", "D"):
            return {"status": "invalid"}
        with self.lock:
            if self.status != GameState.QUESTION_ACTIVE:
                return {"status": "not_active"}
            if group_id in self.locked_groups:
                return {"status": "locked"}

            q = self.current_question
            is_correct = option == q["correct_option"]
            models.record_answer(self.game_id, q["id"], group_id, user_id, option, is_correct)
            self.locked_groups.add(group_id)

            if is_correct:
                points = self.points_correct
                self.winner_group_id = group_id
                self.game_scores[group_id] = self.game_scores.get(group_id, 0) + points
                models.add_score(group_id, self.game_id, points)
                self._finish_question(timeout=False, winner_group_id=group_id, points=points)
                return {"status": "correct", "points": points}
            else:
                ws_manager.broadcast_group(group_id, {"type": "group_wrong"})
                if self._all_active_groups_locked():
                    self._finish_question(timeout=False, all_wrong=True)
                return {"status": "wrong"}

    def _all_active_groups_locked(self):
        active_ids = [g["id"] for g in models.get_all_groups(active_only=True)]
        return len(active_ids) > 0 and all(gid in self.locked_groups for gid in active_ids)

    # ------------------------------------------------------- savol tugashi
    def _finish_question(self, timeout=False, winner_group_id=None, points=0, all_wrong=False):
        """self.lock ushlab turilgan holda chaqiriladi."""
        self._stop_timer.set()
        self.status = GameState.QUESTION_FINISHED
        reveal = bool(winner_group_id) or all_wrong or timeout
        payload = {
            "type": "question_result",
            "timeout": timeout,
            "all_wrong": all_wrong,
            "winner_group_id": winner_group_id,
            "points": points,
            "correct_option": self.current_question["correct_option"] if reveal else None,
            "scoreboard": self._scoreboard_payload(),
        }
        ws_manager.broadcast_all(payload)

        self._advance_token += 1
        token = self._advance_token
        game_id = self.game_id
        threading.Thread(
            target=self._auto_advance, args=(game_id, token), daemon=True
        ).start()

    def _auto_advance(self, game_id, token):
        time.sleep(config.AUTO_ADVANCE_DELAY_SECONDS)
        with self.lock:
            if self.game_id != game_id or self._advance_token != token:
                return
            if self.status != GameState.QUESTION_FINISHED:
                return
            self._advance_to_question(self.current_index + 1)

    # -------------------------------------------------------- admin: boshqaruv
    def admin_next(self):
        with self.lock:
            if self.status not in (
                GameState.QUESTION_ACTIVE, GameState.PAUSED, GameState.QUESTION_FINISHED,
            ):
                return
            self._advance_token += 1
            self._advance_to_question(self.current_index + 1)

    def admin_pause(self):
        with self.lock:
            if self.status == GameState.QUESTION_ACTIVE:
                self._stop_timer.set()
                self.status = GameState.PAUSED
                ws_manager.broadcast_all({"type": "paused"})

    def admin_resume(self):
        with self.lock:
            if self.status == GameState.PAUSED:
                self.status = GameState.QUESTION_ACTIVE
                self._start_timer()
                ws_manager.broadcast_all({"type": "resumed", "time_left": self.time_left})

    def admin_finish(self):
        with self.lock:
            if self.status == GameState.IDLE:
                return
            self._stop_timer.set()
            self._finish_game()

    # ------------------------------------------------------------ yakun
    def _finish_game(self):
        """self.lock ushlab turilgan holda chaqiriladi."""
        self.status = GameState.GAME_FINISHED
        if self.game_id:
            models.update_game_status(self.game_id, "FINISHED", finished=True)
            today = date.today().isoformat()
            iso = date.today().isocalendar()
            week_key = f"{iso[0]}-W{iso[1]:02d}"
            for group_id, pts in self.game_scores.items():
                if pts > 0:
                    models.update_daily_result(today, group_id, pts)
                    models.update_weekly_result(week_key, group_id, pts)
        ws_manager.broadcast_all({
            "type": "game_finished",
            "scoreboard": self._scoreboard_payload(),
        })

    def back_to_idle(self):
        with self.lock:
            self._stop_timer.set()
            self._reset_state()
            ws_manager.broadcast_all({"type": "state", "status": GameState.IDLE, "scoreboard": []})

    # -------------------------------------------------------------- holat
    def _scoreboard_payload(self):
        groups = models.get_all_groups(active_only=True)
        board = [
            {
                "id": g["id"],
                "name": g["name"],
                "color": g["color"],
                "points": self.game_scores.get(g["id"], 0),
                "locked": g["id"] in self.locked_groups,
            }
            for g in groups
        ]
        board.sort(key=lambda x: -x["points"])
        return board

    def get_state_payload(self):
        with self.lock:
            payload = {
                "type": "state",
                "status": self.status,
                "scoreboard": self._scoreboard_payload(),
            }
            if self.current_question and self.status in (
                GameState.QUESTION_ACTIVE, GameState.PAUSED, GameState.QUESTION_FINISHED,
            ):
                payload["index"] = self.current_index + 1
                payload["total"] = len(self.question_ids)
                payload["question"] = self._public_question_payload()
                payload["time_left"] = self.time_left
                payload["locked_groups"] = list(self.locked_groups)
            return payload


engine = GameEngine()
