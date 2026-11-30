import importlib.util
import io
from pathlib import Path

import httpx

# Importa il modulo Flask frontend dal path reale
frontend_path = Path(__file__).resolve().parent.parent / "app.py"
spec = importlib.util.spec_from_file_location("rag_frontend", str(frontend_path))
assert spec is not None and spec.loader is not None
frontend = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frontend)

frontend.app.config.update(TESTING=True)
client = frontend.app.test_client()


def test_health():
    assert client.get("/health").get_json() == {"status": "ok"}


def test_home(monkeypatch):
    def get_health(*args, **kwargs):
        return httpx.Response(200, json={"status": "ok"})

    monkeypatch.setattr(frontend.httpx, "get", get_health)
    response = client.get("/")
    assert response.status_code == 200
    assert b"RAG Production-Like" in response.data


def test_upload(monkeypatch):
    def post_upload(url, **kwargs):
        request = httpx.Request("POST", url)
        return httpx.Response(200, json={"ingested_chunks": 2}, request=request)

    monkeypatch.setattr(frontend.httpx, "post", post_upload)
    monkeypatch.setattr(frontend.httpx, "get", lambda *args, **kwargs: httpx.Response(200))
    response = client.post(
        "/upload",
        data={"file": (io.BytesIO(b"test rag"), "doc.md")},
        content_type="multipart/form-data",
    )
    assert response.status_code == 200
    assert b"Indicizzati 2 chunk" in response.data


def test_search(monkeypatch):
    def post_search(url, **kwargs):
        request = httpx.Request("POST", url)
        return httpx.Response(
            200,
            json={
                "answer": "Risposta di prova",
                "citations": [{
                    "title": "Documento",
                    "source": "doc.md",
                    "chunk_id": "doc-0",
                    "score": 0.9,
                    "excerpt": "Testo citato",
                }],
            },
            request=request,
        )

    monkeypatch.setattr(frontend.httpx, "post", post_search)
    response = client.post("/search", data={"query": "Che cos'è il RAG?", "top_k": "5"})
    assert response.status_code == 200
    assert b"Risposta di prova" in response.data
    assert b"Documento" in response.data
