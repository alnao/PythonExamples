"""
Operator kopf della risorsa Replicatore: per ogni Replicatore crea e mantiene un
Deployment (<nome>-deployment) con spec.replicas repliche dell'immagine spec.image
e un Service (<nome>-service) sulla porta 80.

- create/update/resume: porta il cluster allo stato descritto da spec (riconciliazione)
- timer ogni 10 secondi: ricrea gli oggetti cancellati a mano, riporta il Deployment
  alle repliche di spec e aggiorna lo status (repliche, repliche pronte, selettore dei
  pod: servono a "kubectl scale" e all'HPA tramite il subresource scale del CRD)
- Deployment e Service hanno l'ownerReference verso il Replicatore (kopf.adopt):
  cancellando il Replicatore Kubernetes cancella anche loro, senza handler di delete
"""
import kopf
import kubernetes
from kubernetes.client.exceptions import ApiException

GROUP, VERSION, PLURAL = "example.alnao.it", "v1", "replicatori"


def apps_api():
    return kubernetes.client.AppsV1Api()


def core_api():
    return kubernetes.client.CoreV1Api()


@kopf.on.startup()
def configura(**_):
    """Credenziali del client kubernetes: quelle del pod nel cluster, il kubeconfig in locale."""
    try:
        kubernetes.config.load_incluster_config()
    except kubernetes.config.ConfigException:
        kubernetes.config.load_kube_config()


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
            "replicas": spec["replicas"],
            "selector": {"matchLabels": labels(name)},
            "template": {
                "metadata": {"labels": labels(name)},
                "spec": {
                    "containers": [{
                        "name": "replicatore",
                        "image": spec["image"],
                        "ports": [{"containerPort": 80}],
                        # le requests servono all'HPA per calcolare l'utilizzo di CPU
                        "resources": {"requests": {"cpu": "50m", "memory": "32Mi"}},
                    }],
                },
            },
        },
    }


def service_desiderato(name):
    return {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": {"name": f"{name}-service", "labels": labels(name)},
        "spec": {"selector": labels(name), "ports": [{"port": 80, "targetPort": 80}]},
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
    service = service_desiderato(name)
    kopf.adopt([deployment, service], owner=body)   # ownerReference, namespace e label del Replicatore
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
    logger.info(f"Replicatore '{name}': deployment {esiti['deployment']}, service {esiti['service']}, "
                f"{spec['replicas']} repliche di {spec['image']}")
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
