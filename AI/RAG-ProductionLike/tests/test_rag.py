import pytest
from fastapi.testclient import TestClient

import app as app_module
from app import app
from rag_prod.evaluation import evaluate
from rag_prod.store import PersistentStore

client = TestClient(app)


@pytest.fixture(autouse=True)
def isolated_store(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "store", PersistentStore(str(tmp_path / "chroma")))


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_ingest_and_search():
    response = client.post(
        "/documents",
        json={
            "document_id": "doc-rag-1",
            "title": "RAG",
            "source": "examples/rag.txt",
            "text": "Il RAG combina recupero di documenti e generazione testuale.",
        },
    )
    assert response.status_code == 200

    response = client.post("/search", json={"query": "cos'è un RAG", "top_k": 3})
    assert response.status_code == 200
    data = response.json()
    assert data["citations"]
    assert data["citations"][0]["document_id"] == "doc-rag-1"


def test_ingest_txt_file():
    response = client.post(
        "/ingest-file",
        files={"file": ("note.md", b"# RAG\nPersistenza vettoriale", "text/markdown")},
    )
    assert response.status_code == 200
    assert response.json()["ingested_chunks"] >= 1


def test_retrieval_metrics():
    metrics = evaluate(
        relevant={"q1": {"doc-a"}},
        ranking={"q1": ["doc-b", "doc-a"]},
        k=5,
    )
    assert metrics["recall_at_k"] == 1.0
    assert metrics["mrr_at_k"] == 0.5
