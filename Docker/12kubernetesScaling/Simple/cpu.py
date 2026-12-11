"""
CPU burner: servizio FastAPI che consuma CPU e memoria in quantità parametrizzabile
e modificabile a run-time, per provare l'HorizontalPodAutoscaler di Kubernetes.

- CPU: percentuale di un core (0-100), consumata da un processo separato che in ogni
  ciclo da 100 ms lavora per la percentuale richiesta e dorme per il resto: un nuovo
  valore vale dal ciclo successivo
- memoria: percentuale (0-90) del limite di memoria del container letto dal cgroup,
  o della memoria totale se il container non ha limiti; viene adeguata ogni secondo
"""
import logging
import multiprocessing
import os
import threading
import time

import psutil
import uvicorn
from fastapi import FastAPI

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("cpu-burner")

PERIODO = 0.1               # durata di un ciclo di carico CPU, in secondi
BLOCCO = 10 * 1024 * 1024   # la memoria viene allocata a blocchi da 10 MB
MEM_MAX = 90                # oltre il 90% del limite il container rischia l'OOMKill
LIMITI_CGROUP = (
    "/sys/fs/cgroup/memory.max",                     # cgroup v2
    "/sys/fs/cgroup/memory/memory.limit_in_bytes",   # cgroup v1
)

app = FastAPI(title="cpu-burner")
cpu_target = multiprocessing.Value("i", 1)    # percentuale di un core
mem_target = multiprocessing.Value("d", 0.0)  # percentuale del limite di memoria
_memoria = []                                 # blocchi di memoria allocati
_memoria_lock = threading.Lock()


def limita(valore, minimo, massimo):
    return max(minimo, min(valore, massimo))


def limite_memoria(percorsi=LIMITI_CGROUP):
    """Limite di memoria del container in byte (cgroup v2 o v1), altrimenti la memoria totale."""
    totale = psutil.virtual_memory().total
    for percorso in percorsi:
        try:
            with open(percorso) as f:
                valore = f.read().strip()
        except OSError:
            continue
        if valore.isdigit() and 0 < int(valore) < totale:
            return int(valore)
    return totale


def cpu_worker(target):
    """Processo separato (niente GIL condiviso con le API): consuma target% di un core."""
    while True:
        lavoro = PERIODO * target.value / 100
        inizio = time.monotonic()
        while time.monotonic() - inizio < lavoro:
            pass
        time.sleep(max(0.0, PERIODO - lavoro))


def blocchi_richiesti(limite):
    return int(limite * mem_target.value / 100) // BLOCCO


def memoria_worker(limite):
    """Thread: ogni secondo alloca o libera blocchi fino alla memoria richiesta."""
    while True:
        richiesti = blocchi_richiesti(limite)
        with _memoria_lock:
            while len(_memoria) < richiesti:
                _memoria.append(bytearray(BLOCCO))
            del _memoria[richiesti:]
        time.sleep(1)


@app.get("/change/{cpu}/{mem}")
def change(cpu: int, mem: float):
    """Imposta il carico di questo pod: cpu in % di un core, mem in % del limite di memoria."""
    cpu_target.value = limita(cpu, 0, 100)
    mem_target.value = limita(mem, 0, MEM_MAX)
    logger.info("nuovo carico: cpu=%d%% mem=%.1f%%", cpu_target.value, mem_target.value)
    return current()


@app.get("/current")
def current():
    return {"cpu_percent": cpu_target.value, "mem_percent": mem_target.value}


@app.get("/top")
def top_status():
    process = psutil.Process()
    figli = process.children()
    mem = psutil.virtual_memory()
    return {
        "target": current(),
        "system_cpu_percent": psutil.cpu_percent(interval=0.2),
        "system_memory": {
            "total_mb": round(mem.total / (1024 * 1024), 2),
            "used_mb": round(mem.used / (1024 * 1024), 2),
            "available_mb": round(mem.available / (1024 * 1024), 2),
            "percent_used": mem.percent,
        },
        "current_process": {
            "pid": process.pid,
            "cpu_percent": process.cpu_percent(interval=0.2),
            "worker_cpu_percent": sum(f.cpu_percent(interval=0.2) for f in figli),
            "memory_mb": round(process.memory_info().rss / (1024 * 1024), 2),
            "memory_limit_mb": round(limite_memoria() / (1024 * 1024), 2),
        },
    }


def main():
    cpu_target.value = limita(int(os.getenv("CPU_PERCENT", "1")), 0, 100)
    mem_target.value = limita(float(os.getenv("MEM_PERCENT", "0")), 0, MEM_MAX)
    limite = limite_memoria()
    logger.info("carico iniziale: cpu=%d%% mem=%.1f%% (limite memoria %d MB)",
                cpu_target.value, mem_target.value, limite // (1024 * 1024))
    # il processo CPU parte prima dei thread: il fork di un processo con thread attivi è sconsigliato
    multiprocessing.Process(target=cpu_worker, args=(cpu_target,), daemon=True).start()
    threading.Thread(target=memoria_worker, args=(limite,), daemon=True).start()
    uvicorn.run(app, host="0.0.0.0", port=int(os.getenv("PORT", "8000")))


if __name__ == "__main__":
    main()
