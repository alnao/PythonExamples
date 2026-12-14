"""Consumer Kafka: elabora i messaggi in un thread e mostra le esecuzioni via web (pagina e API)."""

import json
import threading
import time
from collections import deque
from datetime import UTC, datetime
from itertools import count

from flask import Flask, jsonify, render_template, request
from kafka import KafkaConsumer
from kafka.consumer.fetcher import ConsumerRecord
from kafka.errors import NoBrokersAvailable

from .common import (
    BOOTSTRAP_SERVERS,
    CONSUMER_PORT,
    GROUP_ID,
    MAX_HISTORY,
    PRODUCER_UI_URL,
    TOPIC,
)

app = Flask(__name__)

# esecuzioni in memoria (le più recenti per prime): si perdono al riavvio del consumer
executions: deque[dict] = deque(maxlen=MAX_HISTORY)
stats = {"total": 0, "ok": 0, "error": 0}
state = {"status": "avvio", "started_at": datetime.now(UTC).isoformat()}
lock = threading.Lock()
_ids = count(1)


def wait_for_kafka(max_retries: int = 30, delay: int = 2) -> None:
    """Attende che Kafka sia disponibile prima di procedere."""
    for i in range(max_retries):
        try:
            consumer = KafkaConsumer(
                bootstrap_servers=BOOTSTRAP_SERVERS,
                api_version=(0, 10, 1),
            )
            consumer.close()
            print("Kafka is ready!")
            return
        except NoBrokersAvailable:
            if i < max_retries - 1:
                print(f"Waiting for Kafka... (attempt {i + 1}/{max_retries})")
                time.sleep(delay)
            else:
                raise


def process(raw: bytes | None) -> tuple[dict, dict]:
    """Logica di elaborazione del messaggio (lo "stream processing" dell'esempio).

    Il messaggio deve essere un oggetto JSON; se ha un campo "text" ne conta parole
    e caratteri e lo converte in maiuscolo. Un messaggio non valido solleva un'eccezione
    e l'esecuzione viene registrata come errore (il consumer non si ferma).
    """
    if raw is None:
        raise ValueError("messaggio senza valore")
    value = json.loads(raw.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("il messaggio deve essere un oggetto JSON")
    result: dict = {"fields": len(value)}
    text = value.get("text")
    if isinstance(text, str):
        result.update(words=len(text.split()), chars=len(text), upper=text.upper())
    return value, result


def handle(message: ConsumerRecord) -> dict:
    """Elabora un record Kafka e registra l'esecuzione (esito, durata, latenza)."""
    received = datetime.now(UTC)
    start = time.perf_counter()
    execution = {
        "id": next(_ids),
        "received_at": received.isoformat(),
        "topic": message.topic,
        "partition": message.partition,
        "offset": message.offset,
        "key": message.key.decode("utf-8", errors="replace") if message.key else None,
        # tempo tra la scrittura su Kafka (timestamp del record) e la lettura del consumer
        "latency_ms": (
            round(received.timestamp() * 1000 - message.timestamp)
            if message.timestamp and message.timestamp > 0
            else None
        ),
    }
    try:
        value, result = process(message.value)
        execution.update(status="ok", value=value, result=result, error=None)
    except Exception as e:  # qualsiasi errore di elaborazione diventa un'esecuzione in errore
        raw = message.value.decode("utf-8", errors="replace") if message.value else None
        execution.update(status="error", value=raw, result=None, error=f"{type(e).__name__}: {e}")
    execution["duration_ms"] = round((time.perf_counter() - start) * 1000, 3)

    with lock:
        executions.appendleft(execution)
        stats["total"] += 1
        stats[execution["status"]] += 1
    print(
        f"Consumed partition {message.partition} offset {message.offset}: "
        f"{execution['status']} {execution['result'] or execution['error']}"
    )
    return execution


def consume_forever() -> None:
    """Thread del consumer: in caso di errore riprova, così l'interfaccia web resta su."""
    while True:
        try:
            state["status"] = "connessione a Kafka"
            wait_for_kafka()
            consumer = KafkaConsumer(
                TOPIC,
                bootstrap_servers=BOOTSTRAP_SERVERS,
                group_id=GROUP_ID,
                auto_offset_reset="earliest",
                enable_auto_commit=True,
            )
            state["status"] = "in ascolto"
            print("Consumer started, waiting for messages...")
            for message in consumer:
                handle(message)
        except Exception as e:
            state["status"] = f"errore: {e}"
            print(f"Consumer error, retrying in 5 seconds: {e}")
            time.sleep(5)


@app.get("/")
def index() -> str:
    return render_template(
        "consumer.html", topic=TOPIC, group_id=GROUP_ID, producer_url=PRODUCER_UI_URL
    )


@app.get("/executions")
def list_executions():
    """Esecuzioni del consumer. Filtri opzionali: ?status=ok|error&limit=N."""
    status = request.args.get("status")
    limit = request.args.get("limit", type=int)
    with lock:
        items = [e for e in executions if status in (None, "", e["status"])]
        summary = {**stats, **state, "topic": TOPIC, "group_id": GROUP_ID}
    if limit is not None and limit >= 0:
        items = items[:limit]
    return jsonify({"stats": summary, "executions": items})


@app.get("/executions/<int:execution_id>")
def get_execution(execution_id: int):
    with lock:
        for e in executions:
            if e["id"] == execution_id:
                return jsonify(e)
    return jsonify({"error": "Esecuzione non trovata (o già uscita dallo storico)"}), 404


@app.get("/health")
def health():
    return jsonify({"status": "ok", "consumer": state["status"]})


def main() -> None:
    threading.Thread(target=consume_forever, name="kafka-consumer", daemon=True).start()
    print(f"Consumer web UI on port {CONSUMER_PORT}")
    app.run(host="0.0.0.0", port=CONSUMER_PORT)


if __name__ == "__main__":
    main()
