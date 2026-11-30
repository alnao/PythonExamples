import os

import httpx
from flask import Flask, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = os.getenv("FRONTEND_SECRET_KEY", "demo-change-me")
API_URL = os.getenv("BACKEND_API_URL", "http://py-esempio08-flask-service:5044").rstrip("/")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def index():
    persone = []
    api_status = "operativo"
    try:
        response = httpx.get(f"{API_URL}/persone", timeout=5)
        response.raise_for_status()
        persone = response.json()
    except (httpx.HTTPError, ValueError):
        api_status = "backend non raggiungibile"
    return render_template("index.html", persone=persone, api_status=api_status, api_url=API_URL)


@app.post("/persone")
def aggiungi_persona():
    nome = request.form.get("nome", "").strip()
    cognome = request.form.get("cognome", "").strip()
    if not nome or not cognome:
        flash("Nome e cognome sono obbligatori.", "danger")
        return redirect(url_for("index"))

    try:
        response = httpx.post(
            f"{API_URL}/persone",
            json={"nome": nome, "cognome": cognome},
            timeout=5,
        )
        response.raise_for_status()
        flash("Persona aggiunta.", "success")
    except (httpx.HTTPError, ValueError) as exc:
        flash(f"Errore backend: {exc}", "danger")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("FRONTEND_PORT", "5050")))
