"""Factory a bootstrap Flask aplikace."""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy

from config import Config


db = SQLAlchemy()


def create_app() -> Flask:
    """Vytvoří Flask aplikaci, připojí DB a registruje routes."""
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)

    from .models import Note, Tag
    from .routes import bp
    from .fts import ensure_fts_schema

    app.register_blueprint(bp)

    @app.cli.command("init-db")
    def init_db() -> None:
        """CLI příkaz pro vytvoření tabulek a FTS schématu."""
        with app.app_context():
            db.create_all()
            ensure_fts_schema()
        print("Database initialized.")

    with app.app_context():
        db.create_all()
        ensure_fts_schema()

    return app
