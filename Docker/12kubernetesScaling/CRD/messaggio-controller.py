"""
Controller minimale della risorsa Messaggio, eseguito in locale con kopf e il kubeconfig
corrente (minikube):

    kopf run --standalone --namespace scaling-crd messaggio-controller.py

Scrive nel log ogni creazione, modifica e cancellazione dei Messaggi del namespace.
"""
import kopf

GROUP, VERSION, PLURAL = "example.alnao.it", "v1", "messaggi"


@kopf.on.create(GROUP, VERSION, PLURAL)
def create_fn(spec, name, namespace, logger, **kwargs):
    message = spec.get("message", "Nessun messaggio specificato")
    logger.info(f"[CREATE] Messaggio '{name}' creato nel namespace '{namespace}': {message}")


@kopf.on.update(GROUP, VERSION, PLURAL)
def update_fn(spec, name, namespace, logger, **kwargs):
    message = spec.get("message", "Nessun messaggio specificato")
    logger.info(f"[UPDATE] Messaggio '{name}' aggiornato nel namespace '{namespace}': {message}")


# optional=True: kopf non mette un finalizer sulla risorsa, quindi un Messaggio si può
# cancellare anche quando questo controller locale non è in esecuzione (in quel caso
# semplicemente la cancellazione non viene scritta nel log)
@kopf.on.delete(GROUP, VERSION, PLURAL, optional=True)
def delete_fn(name, namespace, logger, **kwargs):
    logger.info(f"[DELETE] Messaggio '{name}' eliminato dal namespace '{namespace}'")
