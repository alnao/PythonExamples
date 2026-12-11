"""Test di cpu.py senza avviare i worker di carico (nessun cluster necessario)."""
import importlib.util
from pathlib import Path

from fastapi.testclient import TestClient

_spec = importlib.util.spec_from_file_location("cpu", Path(__file__).parent.parent / "cpu.py")
cpu = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cpu)

client = TestClient(cpu.app)


def test_change_limita_i_valori():
    assert client.get("/change/150/95").json() == {"cpu_percent": 100, "mem_percent": cpu.MEM_MAX}
    assert client.get("/change/-5/-1").json() == {"cpu_percent": 0, "mem_percent": 0}
    assert client.get("/change/42/33").json() == {"cpu_percent": 42, "mem_percent": 33}
    assert client.get("/current").json() == {"cpu_percent": 42, "mem_percent": 33}


def test_limite_memoria_da_cgroup(tmp_path):
    limite = tmp_path / "memory.max"
    limite.write_text("536870912\n")   # 512 MiB
    assert cpu.limite_memoria((str(tmp_path / "mancante"), str(limite))) == 536870912


def test_limite_memoria_senza_limite_usa_il_totale(tmp_path):
    limite = tmp_path / "memory.max"
    limite.write_text("max\n")         # cgroup v2 senza limite
    assert cpu.limite_memoria((str(limite),)) == cpu.psutil.virtual_memory().total


def test_blocchi_richiesti():
    cpu.mem_target.value = 50
    assert cpu.blocchi_richiesti(100 * cpu.BLOCCO) == 50
    cpu.mem_target.value = 0
    assert cpu.blocchi_richiesti(100 * cpu.BLOCCO) == 0
