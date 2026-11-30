import os

import httpx
from flask import Flask, flash, render_template, request

app = Flask(__name__)
app.secret_key = os.getenv("FRONTEND_SECRET_KEY", "demo-change-me")
RAG_API_URL = os.getenv("RAG_API_URL", "http://127.0.0.1:8011").rstrip("/")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def index():
    api_status = "non raggiungibile"
    try:
        response = httpx.get(f"{RAG_API_URL}/health", timeout=3)
        api_status = "operativo" if response.status_code == 200 else "errore"
    except httpx.HTTPError:
        pass
    return render_template("index.html", api_status=api_status, rag_api_url=RAG_API_URL)


@app.post("/upload")
def upload():
    file = request.files.get("file")
    if not file or not file.filename:
        flash("Seleziona un file TXT, MD, CSV o PDF.", "danger")
        return index()

    try:
        response = httpx.post(
            f"{RAG_API_URL}/ingest-file",
            files={"file": (file.filename, file.stream, file.mimetype)},
            timeout=30,
        )
        response.raise_for_status()
        flash(
            f"Indicizzati {response.json().get('ingested_chunks', 0)} chunk da {file.filename}.",
            "success",
        )
    except (httpx.HTTPError, ValueError) as exc:
        flash(f"Errore durante l'ingestion: {exc}", "danger")
    return index()


@app.post("/search")
def search():
    query = request.form.get("query", "").strip()
    top_k = int(request.form.get("top_k", "5"))
    if not query:
        flash("Inserisci una domanda o una ricerca.", "danger")
        return index()

    try:
        response = httpx.post(
            f"{RAG_API_URL}/search",
            json={"query": query, "top_k": top_k},
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
        return render_template(
            "index.html",
            api_status="operativo",
            rag_api_url=RAG_API_URL,
            query=query,
            answer=data.get("answer", ""),
            citations=data.get("citations", []),
        )
    except (httpx.HTTPError, ValueError) as exc:
        flash(f"Errore durante la ricerca: {exc}", "danger")
        return index()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("FLASK_PORT", "8020")))
