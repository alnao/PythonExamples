"""
task-metrics: servizio FastAPI che espone la metrica Prometheus "numero_task"
(modificabile a run-time) usata dall'HPA tramite prometheus-adapter.

- API su HTTP_PORT (8000), metrica Prometheus su METRICS_PORT (8001)
- allo scale-down il preStop hook chiama /shutdown: il pod che sta per essere
  terminato passa i suoi task agli altri pod pronti, fino a MAX_TASK_PER_POD
  ciascuno; ogni pod accetta i task con /accept in modo atomico
- ogni pod scrive il proprio numero di task nell'annotazione
  controller.kubernetes.io/pod-deletion-cost: allo scale-down il ReplicaSet
  termina per primi i pod con meno task, così la ridistribuzione è minima
"""
import logging
import os
import threading
import time

import requests
import uvicorn
from fastapi import FastAPI
from prometheus_client import Gauge, start_http_server

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("task-metrics")

MAX_TASK = 100
MAX_TASK_PER_POD = int(os.getenv("MAX_TASK_PER_POD", "50"))
NAMESPACE = os.getenv("POD_NAMESPACE", "default")
POD_NAME = os.getenv("POD_NAME", os.getenv("HOSTNAME", "locale"))
LABEL_SELECTOR = os.getenv("LABEL_SELECTOR", "app=task-metrics")
HTTP_PORT = int(os.getenv("HTTP_PORT", "8000"))
METRICS_PORT = int(os.getenv("METRICS_PORT", "8001"))
DELETION_COST = "controller.kubernetes.io/pod-deletion-cost"

app = FastAPI(title="task-metrics")
# Nessuna label "pod": Prometheus aggiunge da solo namespace, pod e service del target
numero_task_gauge = Gauge("numero_task", "Numero di task attivi nel pod")
_lock = threading.Lock()
_stato = {"task": 0}
_k8s = {"api": None}


def imposta_task(valore):
    with _lock:
        _stato["task"] = max(0, min(valore, MAX_TASK))
        numero_task_gauge.set(_stato["task"])
        return _stato["task"]


def accetta_task(richiesti):
    """Accetta fino a `richiesti` task senza superare MAX_TASK_PER_POD (operazione atomica)."""
    with _lock:
        accettati = max(0, min(richiesti, MAX_TASK_PER_POD - _stato["task"]))
        _stato["task"] += accettati
        numero_task_gauge.set(_stato["task"])
        return accettati


def core_api():
    """Client Kubernetes con le credenziali del ServiceAccount del pod (creato alla prima chiamata)."""
    if _k8s["api"] is None:
        from kubernetes import client, config
        config.load_incluster_config()
        _k8s["api"] = client.CoreV1Api()
    return _k8s["api"]


def pod_disponibili():
    """Gli altri pod pronti dello stesso Deployment, esclusi quelli in terminazione, dal più vecchio."""
    pods = core_api().list_namespaced_pod(NAMESPACE, label_selector=LABEL_SELECTOR).items
    pronti = []
    for pod in pods:
        if pod.metadata.name == POD_NAME or pod.metadata.deletion_timestamp or not pod.status.pod_ip:
            continue
        if any(c.type == "Ready" and c.status == "True" for c in pod.status.conditions or []):
            pronti.append(pod)
    return sorted(pronti, key=lambda pod: pod.metadata.creation_timestamp)


def aggiorna_deletion_cost():
    """Thread: ogni 5 secondi riporta il numero di task nell'annotazione pod-deletion-cost del pod."""
    ultimo = None
    while True:
        valore = _stato["task"]
        if valore != ultimo:
            try:
                core_api().patch_namespaced_pod(
                    POD_NAME, NAMESPACE, {"metadata": {"annotations": {DELETION_COST: str(valore)}}})
                ultimo = valore
            except Exception as e:
                logger.warning("annotazione %s non aggiornata: %s", DELETION_COST, e)
        time.sleep(5)


@app.get("/current")
def current():
    return {"numero_task": _stato["task"]}


@app.get("/change/{new_value}")
def change_task_count(new_value: int):
    valore = imposta_task(new_value)
    logger.info("numero_task impostato a %d", valore)
    return {"numero_task": valore}


@app.post("/accept/{richiesti}")
def accept(richiesti: int):
    """Usata da un pod in terminazione per passare i suoi task a questo pod."""
    accettati = accetta_task(richiesti)
    logger.info("accettati %d task su %d richiesti", accettati, richiesti)
    return {"accettati": accettati, "numero_task": _stato["task"]}


@app.get("/shutdown")
def shutdown():
    """Chiamata dal preStop hook prima della terminazione: ridistribuisce i task di questo pod."""
    da_spostare = _stato["task"]
    spostati = 0
    try:
        pods = pod_disponibili() if da_spostare else []
    except Exception as e:
        logger.error("impossibile leggere la lista dei pod: %s", e)
        pods = []
    for pod in pods:
        if spostati >= da_spostare:
            break
        try:
            risposta = requests.post(
                f"http://{pod.status.pod_ip}:{HTTP_PORT}/accept/{da_spostare - spostati}", timeout=2)
            risposta.raise_for_status()
            accettati = risposta.json()["accettati"]
        except Exception as e:
            logger.warning("pod %s non raggiungibile: %s", pod.metadata.name, e)
            continue
        spostati += accettati
        logger.info("passati %d task al pod %s", accettati, pod.metadata.name)
    residui = imposta_task(da_spostare - spostati)
    if residui:
        logger.warning("%d task persi: nessun altro pod ha spazio", residui)
    return {"messaggio": "Shutdown con ridistribuzione", "task_redistribuiti": spostati, "task_residui": residui}


def main():
    imposta_task(int(os.getenv("TASK_INIZIALI", "1")))
    start_http_server(METRICS_PORT)
    if os.getenv("KUBERNETES_SERVICE_HOST"):   # solo dentro il cluster
        threading.Thread(target=aggiorna_deletion_cost, daemon=True).start()
    uvicorn.run(app, host="0.0.0.0", port=HTTP_PORT)


if __name__ == "__main__":
    main()
