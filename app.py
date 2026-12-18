"""Онлайн китоб дўкони — Flask иловасининг кириш нуқтаси."""
import getpass
import os
from flask import Flask, render_template
from flask_wtf.csrf import CSRFError, CSRFProtect
import admin
import auth
import shop
from book_validation import validate_password
from config import Config
from db import close_db, get_db, init_db
from seed import seed_books

csrf = CSRFProtect()


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config.update(overrides or {})
    app.config.from_object(Config)
    app.config.update(overrides or {})

    db_path = app.config.get("DATABASE")
    if db_path and db_path != ":memory:":
        db_dir = os.path.dirname(db_path)
        if db_dir:
            os.makedirs(db_dir, exist_ok=True)

    with app.app_context():
        db = get_db()
        exists = db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='books'"
        ).fetchone()
        if not exists:
            init_db()
            seed_books(db)

    csrf.init_app(app)

    csrf.init_app(app)
    app.teardown_appcontext(close_db)

    for blueprint in (auth.bp, shop.bp, admin.bp):
        app.register_blueprint(blueprint)

    @app.after_request
    def security_headers(response):
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "same-origin"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response

    @app.errorhandler(CSRFError)
    def csrf_error(_error):
        return render_template("error.html", message="CSRF токени нотўғри ёки йўқ"), 400

    @app.errorhandler(403)
    def forbidden(_error):
        return render_template("error.html", message="Бу саҳифага рухсатингиз йўқ"), 403

    @app.errorhandler(404)
    def not_found(_error):
        return render_template("error.html", message="Саҳифа топилмади"), 404

    @app.cli.command("init-db")
    def init_db_command():
        """Жадвалларни яратади ва намунавий китобларни қўшади."""
        init_db()
        seed_books(get_db())
        print("Маълумотлар базаси тайёр")

    @app.cli.command("create-admin")
    def create_admin_command():
        """Администратор ҳисобини яратади (парол кодда сақланмайди)."""
        email = input("Email: ").strip().lower()
        password = os.environ.get("ADMIN_PASSWORD") or getpass.getpass("Парол: ")
        error = validate_password(password)
        if error:
            raise SystemExit(error)
        db = get_db()
        db.execute(
            "INSERT INTO users (full_name, email, phone, password_hash, role) "
            "VALUES ('Администратор', ?, '+998000000000', ?, 'admin')",
            (email, auth.hash_password(password)),
        )
        db.commit()
        print("Администратор яратилди")

    return app


if __name__ == "__main__":
    create_app().run(debug=False)


