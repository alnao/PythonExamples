"""Producer Kafka: invio automatico periodico + invio manuale da web (pagina e API REST)."""

import json
import os
import threading
import time
from collections import deque
from datetime import UTC, datetime
from random import randint

from flask import Flask, jsonify, render_template, request
from kafka import KafkaProducer
from kafka.errors import KafkaError, NoBrokersAvailable

from .common import (
    BOOTSTRAP_SERVERS,
    CONSUMER_UI_URL,
    MAX_HISTORY,
    PRODUCER_PORT,
    TOPIC,
)

# invio automatico ogni 10-100 secondi (comportamento originale); AUTO_PRODUCE=false per spegnerlo
AUTO_PRODUCE = os.getenv("AUTO_PRODUCE", "true").lower() in ("1", "true", "yes")

app = Flask(__name__)
producer: KafkaProducer | None = None

# ultimi messaggi inviati (automatici e manuali), il più recente per primo
sent: deque[dict] = deque(maxlen=MAX_HISTORY)
sent_lock = threading.Lock()


def wait_for_kafka(max_retries: int = 30, delay: int = 2) -> None:
    """Attende che Kafka sia disponibile prima di procedere."""
    for i in range(max_retries):
        try:
            producer = KafkaProducer(
                bootstrap_servers=BOOTSTRAP_SERVERS,
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                api_version=(0, 10, 1),
            )
            producer.close()
            print("Kafka is ready!")
            return
        except NoBrokersAvailable:
            if i < max_retries - 1:
                print(f"Waiting for Kafka... (attempt {i + 1}/{max_retries})")
                time.sleep(delay)
            else:
                raise


def send_message(value: dict, key: str | None, source: str) -> dict:
    """Invia un messaggio JSON sul topic e restituisce dove è stato scritto (partition/offset)."""
    if producer is None:
        raise KafkaError("Producer non ancora connesso a Kafka")
    message = dict(value)
    message.setdefault("source", source)
    message.setdefault("timestamp", datetime.now(UTC).isoformat())
    # .get() attende la conferma del broker: così si conoscono partition e offset
    metadata = producer.send(TOPIC, value=message, key=key).get(timeout=10)
    record = {
        "sent_at": datetime.now(UTC).isoformat(),
        "topic": metadata.topic,
        "partition": metadata.partition,
        "offset": metadata.offset,
        "key": key,
        "value": message,
    }
    with sent_lock:
        sent.appendleft(record)
    print(
        f"Produced ({source}): {message} -> partition {metadata.partition} "
        f"offset {metadata.offset}"
    )
    return record


def auto_produce() -> None:
    """Invio automatico di messaggi con frequenza casuale tra 10 e 100 secondi."""
    i = 0
    while True:
        try:
            send_message({"index": i}, key=None, source="auto")
        except KafkaError as e:
            print(f"Errore nell'invio automatico: {e}")
        delay = randint(10, 100)
        print(f"Next automatic message in {delay} seconds")
        i += 1
        time.sleep(delay)


@app.get("/")
def index() -> str:
    return render_template(
        "producer.html",
        topic=TOPIC,
        auto_produce=AUTO_PRODUCE,
        consumer_url=CONSUMER_UI_URL,
    )


@app.post("/send")
def send():
    """Invio manuale.

    - JSON (Content-Type: application/json): l'oggetto è il messaggio, es. {"text": "ciao"}
    - testo semplice: diventa {"text": "<testo>"}
    - chiave opzionale nel query string: /send?key=ordine-42
    """
    if request.is_json:
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"error": 'Il corpo deve essere un oggetto JSON, es. {"text": "ciao"}'}), 400
    else:
        text = request.get_data(as_text=True).strip()
        if not text:
            return jsonify({"error": "Messaggio vuoto"}), 400
        payload = {"text": text}
    key = request.args.get("key") or None
    try:
        record = send_message(payload, key=key, source="manual")
    except KafkaError as e:
        return jsonify({"error": f"Invio a Kafka fallito: {e}"}), 503
    return jsonify(record), 201


@app.get("/sent")
def list_sent():
    with sent_lock:
        return jsonify(list(sent))


@app.get("/health")
def health():
    return jsonify({"status": "ok" if producer is not None else "starting"})


def main() -> None:
    global producer
    wait_for_kafka()

    producer = KafkaProducer(
        bootstrap_servers=BOOTSTRAP_SERVERS,
        value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        key_serializer=lambda k: k.encode("utf-8") if k is not None else None,
    )

    if AUTO_PRODUCE:
        threading.Thread(target=auto_produce, name="auto-producer", daemon=True).start()
    print(f"Producer web UI on port {PRODUCER_PORT} (auto produce: {AUTO_PRODUCE})")
    app.run(host="0.0.0.0", port=PRODUCER_PORT)


if __name__ == "__main__":
    main()
