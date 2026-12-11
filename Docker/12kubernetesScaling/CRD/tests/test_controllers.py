"""Test degli operator Replicatore e SuperCrud con client Kubernetes finti (nessun cluster necessario)."""
import importlib.util
import logging
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from kubernetes.client.exceptions import ApiException

CARTELLA = Path(__file__).parent.parent
LOGGER = logging.getLogger("test")


def carica(nome_file):
    spec = importlib.util.spec_from_file_location(nome_file.replace("-", "_"), CARTELLA / nome_file)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    return modulo


replicatore = carica("replicatore-controller.py")
supercrud = carica("supercrud-controller.py")


def risorsa(kind, name="demo", namespace="scaling-crd", spec=None):
    return {
        "apiVersion": "example.alnao.it/v1",
        "kind": kind,
        "metadata": {"name": name, "namespace": namespace, "uid": "uid-1234", "labels": {}},
        "spec": spec or {},
    }


class FakeApi:
    """Finto AppsV1Api + CoreV1Api: tiene gli oggetti in un dizionario e risponde 409 se esistono già."""

    def __init__(self, ready_replicas=0):
        self.oggetti = {}
        self.chiamate = []
        self.ready_replicas = ready_replicas

    def _create(self, tipo, namespace, body):
        chiave = (tipo, namespace, body["metadata"]["name"])
        self.chiamate.append(("create", tipo, body["metadata"]["name"]))
        if chiave in self.oggetti:
            raise ApiException(status=409, reason="AlreadyExists")
        self.oggetti[chiave] = body

    def _patch(self, tipo, name, namespace, body):
        self.chiamate.append(("patch", tipo, name))
        self.oggetti[(tipo, namespace, name)] = body

    def create_namespaced_deployment(self, namespace, body):
        self._create("deployment", namespace, body)

    def patch_namespaced_deployment(self, name, namespace, body):
        self._patch("deployment", name, namespace, body)

    def create_namespaced_service(self, namespace, body):
        self._create("service", namespace, body)

    def patch_namespaced_service(self, name, namespace, body):
        self._patch("service", name, namespace, body)

    def read_namespaced_deployment(self, name, namespace):
        body = self.oggetti[("deployment", namespace, name)]
        return SimpleNamespace(status=SimpleNamespace(
            replicas=body["spec"]["replicas"], ready_replicas=self.ready_replicas))


@pytest.fixture(params=[replicatore, supercrud], ids=["replicatore", "supercrud"])
def operator(request, monkeypatch):
    api = FakeApi(ready_replicas=1)
    monkeypatch.setattr(request.param, "apps_api", lambda: api)
    monkeypatch.setattr(request.param, "core_api", lambda: api)
    kind = "Replicatore" if request.param is replicatore else "Supercrud"
    return request.param, api, kind


def test_riconcilia_crea_poi_aggiorna_con_owner_reference(operator):
    modulo, api, kind = operator
    body = risorsa(kind, spec={"image": "nginx:alpine", "replicas": 2})
    assert modulo.riconcilia(body, body["spec"], "demo", "scaling-crd") == {
        "deployment": "creato", "service": "creato"}
    assert modulo.riconcilia(body, body["spec"], "demo", "scaling-crd") == {
        "deployment": "aggiornato", "service": "aggiornato"}

    deployment = api.oggetti[("deployment", "scaling-crd", "demo-deployment")]
    assert deployment["spec"]["replicas"] == 2
    assert deployment["metadata"]["namespace"] == "scaling-crd"
    owner = deployment["metadata"]["ownerReferences"][0]
    assert (owner["kind"], owner["name"], owner["uid"], owner["controller"]) == (kind, "demo", "uid-1234", True)
    assert api.oggetti[("service", "scaling-crd", "demo-service")]["metadata"]["ownerReferences"][0]["uid"] == "uid-1234"


def test_handler_e_timer_scrivono_lo_status_per_scale_e_hpa(operator):
    modulo, api, kind = operator
    body = risorsa(kind, spec={"image": "nginx:alpine", "replicas": 3})
    patch = SimpleNamespace(status={})
    modulo.applica_spec(body=body, spec=body["spec"], name="demo", namespace="scaling-crd",
                        patch=patch, logger=LOGGER)
    assert patch.status == {"selector": "app=demo"}

    patch = SimpleNamespace(status={})
    modulo.controlla(body=body, spec=body["spec"], name="demo", namespace="scaling-crd",
                     patch=patch, logger=LOGGER)
    assert patch.status == {"replicas": 3, "readyReplicas": 1, "selector": "app=demo"}


def test_timer_ricrea_il_deployment_cancellato(operator):
    modulo, api, kind = operator
    body = risorsa(kind, spec={"image": "nginx:alpine", "replicas": 1})
    modulo.riconcilia(body, body["spec"], "demo", "scaling-crd")
    del api.oggetti[("deployment", "scaling-crd", "demo-deployment")]
    modulo.controlla(body=body, spec=body["spec"], name="demo", namespace="scaling-crd",
                     patch=SimpleNamespace(status={}), logger=LOGGER)
    assert ("deployment", "scaling-crd", "demo-deployment") in api.oggetti


def test_deployment_supercrud_usa_secret_e_requests():
    container = supercrud.deployment_desiderato("demo", {"image": "app:latest"})["spec"]["template"]["spec"]["containers"][0]
    assert container["envFrom"] == [{"secretRef": {"name": "supercrud-db"}}]
    assert {"name": "DB_HOST", "value": "postgres-service"} in container["env"]
    assert container["resources"]["requests"]["cpu"] == "100m"


def test_service_supercrud_node_port_facoltativa():
    con_porta = supercrud.service_desiderato("demo", {"image": "x", "nodePort": 30081})
    senza_porta = supercrud.service_desiderato("demo", {"image": "x"})
    assert con_porta["spec"]["ports"][0]["nodePort"] == 30081
    assert "nodePort" not in senza_porta["spec"]["ports"][0]


class FakeCustomApi:
    def __init__(self, risorse):
        self.risorse = {r["metadata"]["name"]: r for r in risorse}
        self.patch = []

    def get_namespaced_custom_object(self, group, version, namespace, plural, name):
        if name not in self.risorse:
            raise ApiException(status=404, reason="NotFound")
        return self.risorse[name]

    def list_namespaced_custom_object(self, group, version, namespace, plural):
        return {"items": list(self.risorse.values())}

    def patch_namespaced_custom_object(self, group, version, namespace, plural, name, body):
        self.patch.append((plural, name, body))


@pytest.fixture
def api_rest(monkeypatch):
    body = risorsa("Supercrud", name="supercrud", spec={"image": "app:latest", "replicas": 2, "nodePort": 30081})
    body["status"] = {"readyReplicas": 2}
    custom = FakeCustomApi([body])
    monkeypatch.setattr(supercrud, "custom_api", lambda: custom)
    return TestClient(supercrud.app), custom


def test_api_status_legge_le_risorse_dal_cluster(api_rest):
    client, _ = api_rest
    attesa = {"name": "supercrud", "namespace": "scaling-crd", "image": "app:latest",
              "replicas": 2, "readyReplicas": 2, "nodePort": 30081}
    assert client.get("/status").json() == {"supercruds": [attesa]}
    assert client.get("/status/supercrud").json() == attesa
    assert client.get("/status/mancante").status_code == 404


def test_api_scale_modifica_la_risorsa_non_il_deployment(api_rest):
    client, custom = api_rest
    assert client.get("/scale/supercrud/3").json() == {"status": "updated", "name": "supercrud", "replicas": 3}
    assert custom.patch == [("supercruds", "supercrud", {"spec": {"replicas": 3}})]
    assert client.get("/scale/supercrud/33").status_code == 422
    assert client.get("/scale/mancante/1").status_code == 404
