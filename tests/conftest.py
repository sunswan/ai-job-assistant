import os

# Тести працюють на SQLite-файлі, без Docker і PostgreSQL.
# Змінна має бути задана ДО імпорту app.
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import pytest
from fastapi.testclient import TestClient

from app.db import Base, engine
from app.main import app


@pytest.fixture()
def client():
    Base.metadata.drop_all(bind=engine)
    with TestClient(app) as c:  # запускає lifespan -> init_db()
        yield c
    Base.metadata.drop_all(bind=engine)
