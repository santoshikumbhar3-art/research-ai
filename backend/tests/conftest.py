import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.pdfgen import make_pdf

PAGES_A = [
    "Photosynthesis converts light energy into chemical energy inside chloroplasts. Chlorophyll absorbs mostly red and blue light.",
    "The Calvin cycle fixes carbon dioxide into sugars. It takes place in the stroma and does not need light directly.",
]
PAGES_B = [
    "Kubernetes schedules containers across a cluster of nodes. The scheduler places pods based on resource requests.",
]


@pytest.fixture
def settings(tmp_path):
    return Settings(mode="local", auth_mode="local", data_dir=tmp_path / "data")


@pytest.fixture
def client(settings):
    return TestClient(create_app(settings))


@pytest.fixture
def pdf_a():
    return make_pdf(PAGES_A)


@pytest.fixture
def pdf_b():
    return make_pdf(PAGES_B)


def upload(client, data, name="doc.pdf", user="alice", ctype="application/pdf"):
    return client.post("/api/documents", files={"file": (name, data, ctype)}, headers={"X-User-Id": user})
