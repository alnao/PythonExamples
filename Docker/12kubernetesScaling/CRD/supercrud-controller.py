"""
Operator SuperCrud: kopf e API REST (FastAPI) nello stesso processo.

- kopf (thread principale): per ogni risorsa Supercrud crea e mantiene il Deployment
  dell'applicazione CRUD (<nome>-deployment) e il suo Service NodePort (<nome>-service),
  con ownerReference verso la risorsa: cancellandola Kubernetes cancella anche loro
- timer ogni 10 secondi: ricrea gli oggetti mancanti e aggiorna lo status (repliche,
  repliche pronte, selettore dei pod: servono a "kubectl scale" e all'HPA)
- API REST (thread secondario, porta 8080): /status e /scale leggono e modificano le
  risorse Supercrud nel cluster, quindi lo stato sopravvive ai riavvii dell'operator e
  la risorsa resta l'unica fonte di verità: /scale cambia spec.replicas e l'operator
  aggiorna il Deployment, come quando la modifica arriva da kubectl o dall'HPA
"""
import logging
import os
import threading

import kopf
import kubernetes
import uvicorn
from fastapi import FastAPI, HTTPException
from kubernetes.client.exceptions import ApiException

GROUP, VERSION, PLURAL = "example.alnao.it", "v1", "supercruds"
NAMESPACE = os.getenv("WATCH_NAMESPACE", "default")
DB_SECRET = os.getenv("DB_SECRET", "supercrud-db")       # secret con DB_NAME, DB_USER, DB_PASSWORD
DB_HOST = os.getenv("DB_HOST", "postgres-service")
API_PORT = int(os.getenv("API_PORT", "8080"))
MAX_REPLICHE = 10                                         # come il maximum del CRD

app = FastAPI(title="supercrud-operator")


def apps_api():
    return kubernetes.client.AppsV1Api()


def core_api():
    return kubernetes.client.CoreV1Api()


def custom_api():
    return kubernetes.client.CustomObjectsApi()


def carica_config():
    """Credenziali del client kubernetes: quelle del pod nel cluster, il kubeconfig in locale."""
    try:
        kubernetes.config.load_incluster_config()
    except kubernetes.config.ConfigException:
        kubernetes.config.load_kube_config()


# ---------------------------------------------------------------- kopf: riconciliazione

def labels(name):
    return {"app": name}


def selettore(name):
    return ",".join(f"{k}={v}" for k, v in labels(name).items())


def deployment_desiderato(name, spec):
    return {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {"name": f"{name}-deployment", "labels": labels(name)},
        "spec": {
            "replicas": spec.get("replicas", 1),
            "selector": {"matchLabels": labels(name)},
            "template": {
                "metadata": {"labels": labels(name)},
                "spec": {
                    "containers": [{
                        "name": "app",
                        "image": spec["image"],
                        "imagePullPolicy": "IfNotPresent",   # usa l'immagine costruita in minikube se c'è
                        "ports": [{"containerPort": 8000}],
                        "env": [
                            {"name": "DB_HOST", "value": DB_HOST},
                            {"name": "DB_PORT", "value": "5432"},
                        ],
                        "envFrom": [{"secretRef": {"name": DB_SECRET}}],
                        # le requests servono all'HPA per calcolare l'utilizzo di CPU
                        "resources": {
                            "requests": {"cpu": "100m", "memory": "64Mi"},
                            "limits": {"cpu": "500m", "memory": "256Mi"},
                        },
                        "readinessProbe": {"httpGet": {"path": "/healthz", "port": 8000}, "periodSeconds": 5},
                    }],
                },
            },
        },
    }


def service_desiderato(name, spec):
    porta = {"name": "http", "port": 80, "targetPort": 8000}
    if spec.get("nodePort"):
        porta["nodePort"] = spec["nodePort"]
    return {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": {"name": f"{name}-service", "labels": labels(name)},
        # NodePort: raggiungibile da fuori su http://$(minikube ip):<nodePort>
        "spec": {"type": "NodePort", "selector": labels(name), "ports": [porta]},
    }


def crea_o_aggiorna(create, patch, namespace, oggetto):
    """Crea l'oggetto o, se esiste già (409), lo aggiorna con una patch: operazione idempotente."""
    try:
        create(namespace, oggetto)
        return "creato"
    except ApiException as e:
        if e.status != 409:
            raise
    patch(oggetto["metadata"]["name"], namespace, oggetto)
    return "aggiornato"


def riconcilia(body, spec, name, namespace):
    deployment = deployment_desiderato(name, spec)
    service = service_desiderato(name, spec)
    kopf.adopt([deployment, service], owner=body)   # ownerReference, namespace e label della risorsa
    apps, core = apps_api(), core_api()
    return {
        "deployment": crea_o_aggiorna(apps.create_namespaced_deployment, apps.patch_namespaced_deployment,
                                      namespace, deployment),
        "service": crea_o_aggiorna(core.create_namespaced_service, core.patch_namespaced_service,
                                   namespace, service),
    }


@kopf.on.create(GROUP, VERSION, PLURAL)
@kopf.on.update(GROUP, VERSION, PLURAL, field="spec")
@kopf.on.resume(GROUP, VERSION, PLURAL)
def applica_spec(body, spec, name, namespace, patch, logger, **_):
    esiti = riconcilia(body, spec, name, namespace)
    logger.info(f"Supercrud '{name}': deployment {esiti['deployment']}, service {esiti['service']}, "
                f"{spec.get('replicas', 1)} repliche di {spec['image']}")
    patch.status["selector"] = selettore(name)


@kopf.timer(GROUP, VERSION, PLURAL, interval=10, initial_delay=5)
def controlla(body, spec, name, namespace, patch, logger, **_):
    """Ricrea ciò che manca e copia nello status lo stato del Deployment."""
    for oggetto, esito in riconcilia(body, spec, name, namespace).items():
        if esito == "creato":
            logger.warning(f"{oggetto} di '{name}' mancante: ricreato")
    deployment = apps_api().read_namespaced_deployment(f"{name}-deployment", namespace)
    patch.status["replicas"] = deployment.status.replicas or 0
    patch.status["readyReplicas"] = deployment.status.ready_replicas or 0
    patch.status["selector"] = selettore(name)


# ---------------------------------------------------------------- API REST

def riepilogo(risorsa):
    spec, status = risorsa.get("spec", {}), risorsa.get("status", {})
    return {
        "name": risorsa["metadata"]["name"],
        "namespace": risorsa["metadata"]["namespace"],
        "image": spec.get("image"),
        "replicas": spec.get("replicas"),
        "readyReplicas": status.get("readyReplicas", 0),
        "nodePort": spec.get("nodePort"),
    }


def leggi(name):
    try:
        return custom_api().get_namespaced_custom_object(GROUP, VERSION, NAMESPACE, PLURAL, name)
    except ApiException as e:
        if e.status == 404:
            raise HTTPException(status_code=404, detail=f"supercrud '{name}' non trovato")
        raise


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/status")
def stato():
    risorse = custom_api().list_namespaced_custom_object(GROUP, VERSION, NAMESPACE, PLURAL)["items"]
    return {"supercruds": [riepilogo(r) for r in risorse]}


@app.get("/status/{name}")
def stato_risorsa(name: str):
    return riepilogo(leggi(name))


@app.get("/scale/{name}/{replicas}")
def scala(name: str, replicas: int):
    """Imposta spec.replicas della risorsa: poi l'operator aggiorna il Deployment."""
    if not 0 <= replicas <= MAX_REPLICHE:
        raise HTTPException(status_code=422, detail=f"replicas deve essere tra 0 e {MAX_REPLICHE}")
    leggi(name)
    custom_api().patch_namespaced_custom_object(
        GROUP, VERSION, NAMESPACE, PLURAL, name, {"spec": {"replicas": replicas}})
    return {"status": "updated", "name": name, "replicas": replicas}


# ---------------------------------------------------------------- avvio

def avvia_api():
    # fuori dal thread principale uvicorn non installa i gestori dei segnali: SIGTERM resta a kopf
    uvicorn.run(app, host="0.0.0.0", port=API_PORT, log_level="info")


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    carica_config()
    threading.Thread(target=avvia_api, name="api", daemon=True).start()
    kopf.run(standalone=True, namespaces=[NAMESPACE])


if __name__ == "__main__":
    main()
