"""REAL AWS integration tests. Skipped unless RUN_AWS_INTEGRATION=1 and RIP_* variables point at deployed resources.
They call real services and may incur (small) charges. They have NOT been run by the author of this repo (no AWS access)."""
import os

import pytest

from app.config import Settings
from app.main import build_services

pytestmark = [pytest.mark.aws_integration,
              pytest.mark.skipif(os.getenv("RUN_AWS_INTEGRATION") != "1", reason="set RUN_AWS_INTEGRATION=1 to run against real AWS")]


@pytest.fixture(scope="module")
def svc(tmp_path_factory):
    s = Settings(mode="aws", data_dir=tmp_path_factory.mktemp("d"))
    return build_services(s)


def test_embedding_dimension_matches_config(svc):
    v = svc.pipeline.embedder.embed_query("integration test")
    assert len(v) == svc.pipeline.s.embed_dim


def test_end_to_end_ingest_and_answer(svc):
    from app.pdfgen import make_pdf
    uid = "integration-test-user"
    key = svc.pipeline.files.save(uid, "itest", "itest.pdf", make_pdf(["The integration test sentinel value is 7421."]))
    svc.db.add_document(uid, "itest.pdf", key, 1, "itest")
    try:
        svc.pipeline.ingest(uid, "itest")
        assert svc.db.get_document(uid, "itest")["status"] == "ready"
        out = svc.pipeline.answer(uid, "What is the integration test sentinel value?")
        assert out.supported and out.citations
    finally:
        svc.pipeline.delete_document(uid, "itest")
