"""
Controlli statici sui manifest YAML delle cartelle Simple, Prometheus e CRD (nessun cluster necessario):
chiavi duplicate, namespace, selettori, ServiceAccount, ServiceMonitor e chiavi del secret del database.
"""
from pathlib import Path

import pytest
import yaml

ESEMPIO = Path(__file__).parent.parent
GRUPPI = ("Simple", "Prometheus", "CRD")
NON_MANIFEST = {"adapter-values.yaml"}   # valori di un chart helm, non risorse Kubernetes
CLUSTER_SCOPED = {"Namespace", "CustomResourceDefinition", "ClusterRole", "ClusterRoleBinding"}


class LoaderSenzaDuplicati(yaml.SafeLoader):
    """Come SafeLoader, ma una chiave ripetuta nello stesso oggetto è un errore (kubectl tiene l'ultima)."""


def _mappa_senza_duplicati(loader, node, deep=False):
    viste = set()
    for nodo_chiave, _ in node.value:
        chiave = loader.construct_object(nodo_chiave, deep=deep)
        if chiave in viste:
            raise yaml.constructor.ConstructorError(
                None, None, f"chiave duplicata '{chiave}'", nodo_chiave.start_mark)
        viste.add(chiave)
    return loader.construct_mapping(node, deep)


LoaderSenzaDuplicati.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _mappa_senza_duplicati)


def documenti(percorso):
    with open(percorso) as f:
        return [d for d in yaml.load_all(f, Loader=LoaderSenzaDuplicati) if d]


def manifest(gruppo):
    return sorted(p for p in (ESEMPIO / gruppo).glob("*.yaml") if p.name not in NON_MANIFEST)


def risorse(gruppo, kind=None):
    return [d for p in manifest(gruppo) for d in documenti(p) if kind is None or d["kind"] == kind]


TUTTI = [p for g in GRUPPI for p in manifest(g)]


def test_il_loader_rileva_le_chiavi_duplicate():
    with pytest.raises(yaml.constructor.ConstructorError):
        list(yaml.load_all("selector:\n  app: a\n  app: b\n", Loader=LoaderSenzaDuplicati))


@pytest.mark.parametrize("percorso", TUTTI, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_manifest_validi_e_nel_namespace_del_gruppo(percorso):
    namespace = documenti(percorso.parent / "namespace.yaml")[0]["metadata"]["name"]
    for doc in documenti(percorso):
        assert doc.get("apiVersion") and doc.get("kind") and doc["metadata"].get("name"), doc
        if doc["kind"] in CLUSTER_SCOPED:
            assert "namespace" not in doc["metadata"], f"{doc['kind']} è cluster-scoped"
        elif doc["kind"] != "ServiceMonitor":   # i ServiceMonitor stanno nel namespace di Prometheus
            assert doc["metadata"].get("namespace") == namespace, f"{doc['kind']} {doc['metadata']['name']}"


@pytest.mark.parametrize("gruppo", GRUPPI)
def test_deployment_selector_e_service_account(gruppo):
    service_account = {d["metadata"]["name"] for d in risorse(gruppo, "ServiceAccount")}
    for dep in risorse(gruppo, "Deployment"):
        selettore = dep["spec"]["selector"]["matchLabels"]
        etichette = dep["spec"]["template"]["metadata"]["labels"]
        assert selettore.items() <= etichette.items(), dep["metadata"]["name"]
        sa = dep["spec"]["template"]["spec"].get("serviceAccountName")
        assert sa is None or sa in service_account, f"ServiceAccount {sa} mancante"


@pytest.mark.parametrize("gruppo", GRUPPI)
def test_service_selezionano_un_deployment(gruppo):
    etichette_pod = [d["spec"]["template"]["metadata"]["labels"] for d in risorse(gruppo, "Deployment")]
    for svc in risorse(gruppo, "Service"):
        selettore = svc["spec"]["selector"]
        assert any(selettore.items() <= e.items() for e in etichette_pod), svc["metadata"]["name"]


def test_service_monitor_seleziona_il_service_task_metrics():
    monitor = risorse("Prometheus", "ServiceMonitor")[0]
    service = next(s for s in risorse("Prometheus", "Service") if s["metadata"]["name"] == "task-metrics")
    assert monitor["spec"]["selector"]["matchLabels"].items() <= service["metadata"]["labels"].items()
    assert service["metadata"]["namespace"] in monitor["spec"]["namespaceSelector"]["matchNames"]
    porte = {p["name"] for p in service["spec"]["ports"]}
    assert all(e["port"] in porte for e in monitor["spec"]["endpoints"])


def test_chiavi_del_secret_supercrud_presenti_in_env_example():
    chiavi_env = {
        riga.split("=", 1)[0]
        for riga in (ESEMPIO / "CRD" / ".env.example").read_text().splitlines()
        if riga and not riga.startswith("#")
    }
    for dep in risorse("CRD", "Deployment"):
        for container in dep["spec"]["template"]["spec"]["containers"]:
            for var in container.get("env", []):
                ref = var.get("valueFrom", {}).get("secretKeyRef")
                if ref and ref["name"] == "supercrud-db":
                    assert ref["key"] in chiavi_env, ref["key"]
