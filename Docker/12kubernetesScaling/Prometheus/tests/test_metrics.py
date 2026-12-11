"""Test di metrics.py con client Kubernetes e chiamate HTTP finti (nessun cluster necessario)."""
import importlib.util
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

_spec = importlib.util.spec_from_file_location("metrics", Path(__file__).parent.parent / "metrics.py")
metrics = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(metrics)

client = TestClient(metrics.app)
ORA = datetime(2026, 12, 11, 12, 0, 0)


def pod(nome, ip="10.0.0.1", eta=0, pronto=True, in_terminazione=False):
    return SimpleNamespace(
        metadata=SimpleNamespace(
            name=nome,
            creation_timestamp=ORA - timedelta(minutes=eta),
            deletion_timestamp=ORA if in_terminazione else None,
        ),
        status=SimpleNamespace(
            pod_ip=ip,
            conditions=[SimpleNamespace(type="Ready", status="True" if pronto else "False")],
        ),
    )


class FakeCoreApi:
    def __init__(self, pods):
        self.pods = pods
        self.patch = []

    def list_namespaced_pod(self, namespace, label_selector):
        return SimpleNamespace(items=self.pods)

    def patch_namespaced_pod(self, name, namespace, body):
        self.patch.append((name, namespace, body))


class FakeRisposta:
    def __init__(self, dati):
        self.dati = dati

    def raise_for_status(self):
        pass

    def json(self):
        return self.dati


@pytest.fixture(autouse=True)
def stato_pulito(monkeypatch):
    monkeypatch.setattr(metrics, "POD_NAME", "io")
    monkeypatch.setattr(metrics, "MAX_TASK_PER_POD", 50)
    metrics.imposta_task(0)
    yield
    metrics._k8s["api"] = None


def test_change_e_current():
    assert client.get("/change/80").json() == {"numero_task": 80}
    assert client.get("/change/500").json() == {"numero_task": metrics.MAX_TASK}
    assert client.get("/current").json() == {"numero_task": metrics.MAX_TASK}
    assert metrics.numero_task_gauge._value.get() == metrics.MAX_TASK


def test_accept_non_supera_il_massimo_per_pod():
    metrics.imposta_task(40)
    assert client.post("/accept/30").json() == {"accettati": 10, "numero_task": 50}
    assert client.post("/accept/5").json() == {"accettati": 0, "numero_task": 50}


def test_pod_disponibili_esclude_se_stesso_terminazione_non_pronti_e_senza_ip():
    metrics._k8s["api"] = FakeCoreApi([
        pod("io"),
        pod("nuovo", eta=1),
        pod("vecchio", eta=10),
        pod("morente", in_terminazione=True),
        pod("non-pronto", pronto=False),
        pod("senza-ip", ip=None),
    ])
    assert [p.metadata.name for p in metrics.pod_disponibili()] == ["vecchio", "nuovo"]


def test_shutdown_ridistribuisce_con_accept(monkeypatch):
    metrics._k8s["api"] = FakeCoreApi([pod("a", ip="10.0.0.1", eta=5), pod("b", ip="10.0.0.2", eta=1)])
    capienza = {"10.0.0.1": 30, "10.0.0.2": 50}
    chiamate = []

    def fake_post(url, timeout):
        ip, richiesti = url.split("//")[1].split(":")[0], int(url.rsplit("/", 1)[1])
        chiamate.append((ip, richiesti))
        accettati = min(richiesti, capienza[ip])
        return FakeRisposta({"accettati": accettati})

    monkeypatch.setattr(metrics.requests, "post", fake_post)
    metrics.imposta_task(70)
    risposta = client.get("/shutdown").json()
    assert chiamate == [("10.0.0.1", 70), ("10.0.0.2", 40)]
    assert risposta == {"messaggio": "Shutdown con ridistribuzione", "task_redistribuiti": 70, "task_residui": 0}


def test_shutdown_senza_altri_pod_lascia_i_task_residui(monkeypatch):
    metrics._k8s["api"] = FakeCoreApi([pod("io")])
    metrics.imposta_task(20)
    risposta = client.get("/shutdown").json()
    assert risposta["task_redistribuiti"] == 0 and risposta["task_residui"] == 20


def test_shutdown_salta_i_pod_che_non_rispondono(monkeypatch):
    metrics._k8s["api"] = FakeCoreApi([pod("guasto", ip="10.0.0.9", eta=5), pod("ok", ip="10.0.0.2")])

    def fake_post(url, timeout):
        if "10.0.0.9" in url:
            raise ConnectionError("timeout")
        return FakeRisposta({"accettati": 10})

    monkeypatch.setattr(metrics.requests, "post", fake_post)
    metrics.imposta_task(10)
    assert client.get("/shutdown").json()["task_redistribuiti"] == 10
