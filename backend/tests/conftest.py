import os
import tempfile

import pytest

# Base de datos temporal y clave fija ANTES de importar la app
_tmpdir = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmpdir}/test.db"
os.environ["SECRET_KEY"] = "test-secret-key"

from fastapi.testclient import TestClient  # noqa: E402

from app.core.database import Base, engine  # noqa: E402
import app.models  # noqa: E402,F401
from app.main import app  # noqa: E402

API = "/api/v1"


@pytest.fixture(autouse=True)
def fresh_db():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


def _make_client(email: str) -> TestClient:
    client = TestClient(app, raise_server_exceptions=False)
    client.__enter__()  # ejecuta el lifespan (carga del catálogo)
    r = client.post(f"{API}/auth/register", json={"email": email, "password": "contraseña-segura"})
    assert r.status_code == 201, r.text
    token = client.post(f"{API}/auth/login", data={"username": email, "password": "contraseña-segura"}).json()["access_token"]
    client.headers["Authorization"] = f"Bearer {token}"
    return client


@pytest.fixture
def client():
    return _make_client("a@example.com")


@pytest.fixture
def other_client(client):
    return _make_client("b@example.com")


@pytest.fixture
def profile(client):
    r = client.post(f"{API}/profile/", json={
        "gender": "M", "age": 22, "height": 168, "weight": 62,
        "activity_level": "activo", "goal": "perder_grasa",
        "diet_preference": "alta_proteina", "training_days": 4,
    })
    assert r.status_code == 200, r.text
    return r.json()
