import importlib.util
from pathlib import Path

import httpx

frontend_path = Path(__file__).resolve().parent.parent / "app.py"
spec = importlib.util.spec_from_file_location("frontend_app", str(frontend_path))
assert spec is not None and spec.loader is not None
frontend = importlib.util.module_from_spec(spec)
spec.loader.exec_module(frontend)

frontend.app.config.update(TESTING=True)
client = frontend.app.test_client()


def test_health():
    assert client.get("/health").get_json() == {"status": "ok"}


def test_home(monkeypatch):
    def get_persons(url, **kwargs):
        request = httpx.Request("GET", url)
        return httpx.Response(
            200,
            json=[{"id": 1, "nome": "Mario", "cognome": "Rossi"}],
            request=request,
        )

    monkeypatch.setattr(frontend.httpx, "get", get_persons)
    response = client.get("/")
    assert response.status_code == 200
    assert b"Mario" in response.data


def test_add_person(monkeypatch):
    def post_person(url, **kwargs):
        request = httpx.Request("POST", url)
        return httpx.Response(200, json={"messaggio": "Persona aggiunta"}, request=request)

    monkeypatch.setattr(frontend.httpx, "post", post_person)
    monkeypatch.setattr(frontend.httpx, "get", lambda *args, **kwargs: httpx.Response(200, json=[]))
    response = client.post("/persone", data={"nome": "Laura", "cognome": "Bianchi"})
    assert response.status_code == 302
