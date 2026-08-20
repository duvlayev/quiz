"""
Lokal tarmoq (LAN) jamoaviy viktorina dasturi - asosiy kirish nuqtasi.

Ishga tushirish:
    python app.py

Keyin boshqa kompyuterlardan quyidagi manzil orqali kirish mumkin:
    http://SERVER_IP:5077
"""
import database
import scheduler
import config
from ws_routes import register_ws
from routes.employee import employee_bp
from routes.admin import admin_bp

from flask import Flask


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = config.SECRET_KEY
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024  # 2 MB (CSV import uchun yetarli)

    app.register_blueprint(employee_bp)
    app.register_blueprint(admin_bp)
    register_ws(app)

    @app.context_processor
    def inject_globals():
        return {"app_port": config.PORT}

    return app


app = create_app()


if __name__ == "__main__":
    database.init_db()
    scheduler.start_scheduler()
    print("=" * 60)
    print("  LOKAL VIKTORINA SERVERI ISHGA TUSHDI")
    print(f"  Shu kompyuterda:   http://127.0.0.1:{config.PORT}")
    print(f"  Admin panel:       http://127.0.0.1:{config.PORT}/admin/login")
    print("  LAN tarmog'idagi boshqa kompyuterlar uchun ushbu")
    print("  kompyuterning IP manzilidan foydalaning, masalan:")
    print(f"  http://192.168.1.100:{config.PORT}")
    print("=" * 60)
    app.run(host=config.HOST, port=config.PORT, threaded=True, debug=False)
