import pytest
from app import create_app
from db import get_db, init_db
from seed import seed_books


@pytest.fixture
def app(tmp_path):
    db_path = tmp_path / "test_bookstore.sqlite"
    flask_app = create_app(
        {
            "TESTING": True,
            "WTF_CSRF_ENABLED": False,
            "DATABASE": str(db_path),
        }
    )
    with flask_app.app_context():
        init_db()
        seed_books(get_db())
    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()