"""
Markaziy konfiguratsiya fayli.
Barcha muhim sozlamalar shu yerda: portlar, papkalar, ball tizimi va vaqt sozlamalari.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "quiz.db")
ADMIN_CONFIG_PATH = os.path.join(DATA_DIR, "admin_config.json")

# Server manzili. Muhit o'zgaruvchilari orqali o'zgartirish mumkin.
HOST = os.environ.get("QUIZ_HOST", "0.0.0.0")
PORT = int(os.environ.get("QUIZ_PORT", "5077"))

# Flask session imzosi uchun maxfiy kalit. Productionda buni albatta
# QUIZ_SECRET_KEY muhit o'zgaruvchisi orqali o'zgartiring.
SECRET_KEY = os.environ.get("QUIZ_SECRET_KEY", "lokal-viktorina-maxfiy-kalit-ozgartiring")

# Kunlik / haftalik g'olibni avtomatik e'lon qilish vaqti (server lokal vaqti bo'yicha)
DAILY_ANNOUNCE_HOUR = 17
DAILY_ANNOUNCE_MINUTE = 0
WEEKLY_ANNOUNCE_WEEKDAY = 4  # Dushanba=0 ... Juma=4

# Ball tizimi (standart qiymatlar, "Yangi o'yin" oynasida o'zgartirish mumkin)
DEFAULT_POINTS_CORRECT = 10
DEFAULT_POINTS_WRONG = 0

# Savol tugagach keyingisiga avtomatik o'tish uchun kutish vaqti (soniya)
AUTO_ADVANCE_DELAY_SECONDS = 4

# Standart savol vaqti va soni (Yangi o'yin oynasidagi default qiymatlar)
DEFAULT_QUESTION_COUNT = 10
DEFAULT_TIME_PER_QUESTION = 15
