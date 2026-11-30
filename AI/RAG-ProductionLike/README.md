# RAG Production-Like Offline

Esempio RAG locale che combina ingestion multi-formato, chunking, persistenza vettoriale, citazioni e metriche di retrieval. Usa un embedding deterministico offline: non richiede credenziali, modelli esterni o chiamate cloud.

## Stato

| Stato | Python | Test | Dipendenze esterne |
|---|---:|---|---|
| attivo | 3.13 | pytest | nessuna per la modalità demo |

## Funzionalità

- ingestione JSON testuale via API;
- upload TXT, Markdown, CSV e PDF;
- chunking configurabile;
- indice persistente ChromaDB;
- ricerca semantica con embedding offline;
- risposta estrattiva con citazioni titolo, sorgente, chunk e score;
- valutazione Recall@K e MRR@K.

## Avvio

```bash
cd AI/RAG-ProductionLike
uv sync --extra dev
uv run uvicorn app:app --reload --port 8011
```

Documentazione API: http://localhost:8011/docs

## Interfaccia grafica Flask

Una UI separata è disponibile in [`frontend/`](frontend/) su http://localhost:8020.

```bash
cd AI/RAG-ProductionLike
uv run uvicorn app:app --reload --port 8011

cd frontend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
RAG_API_URL=http://127.0.0.1:8011 python app.py
```

Oppure con Docker Compose:

```bash
cd AI/RAG-ProductionLike
docker compose up --build
```

- RAG API: http://localhost:8011/docs
- Frontend: http://localhost:8020

## Esempi

```bash
curl -X POST http://localhost:8011/documents -H 'Content-Type: application/json' \
  -d '{"document_id":"rag","title":"RAG","source":"manuale.txt","text":"Il RAG recupera documenti pertinenti prima della generazione."}'

curl -X POST http://localhost:8011/search -H 'Content-Type: application/json' \
  -d '{"query":"Come funziona il RAG?","top_k":3}'

curl -F 'file=@examples/evaluation_fixture.json' http://localhost:8011/ingest-file
uv run python evaluate.py

uv run python -c "from rag_prod.evaluation import evaluate; print(evaluate({'q1': {'doc-a'}}, {'q1': ['doc-b','doc-a']}))"

printf '# RAG\nPersistenza vettoriale e citazioni.\n' > /tmp/rag-note.md
curl -F 'file=@/tmp/rag-note.md' http://localhost:8011/ingest-file
```

## Test

```bash
uv run pytest -q
uv run ruff check .
```

I test pytest usano una directory Chroma temporanea per ogni esecuzione, quindi non condividono dati manuali presenti in `data/chroma`.

## Note

La modalità inclusa è una baseline offline deterministica, pensata per testare pipeline e API. Non sostituisce un embedding modellistico in produzione. Provider e generatori reali possono essere inseriti dietro interfaccia separata.

## Changelog

| Data | Modifica |
|------|----------|
| 2026-11-30 | Prima versione offline con persistenza, citazioni e metriche |
| 2026-11-30 | Aggiunta UI Flask separata con upload, ricerca e citazioni |
| 2026-11-30 | Test isolati con indice Chroma temporaneo |

# &lt; AlNao /&gt;
Tutti i codici sorgente e le informazioni presenti in questo repository sono frutto di un attento e paziente lavoro di sviluppo da parte di AlNao, che si è impegnato a verificarne la correttezza nella massima misura possibile. Qualora parte del codice o dei contenuti sia stato tratto da fonti esterne, la relativa provenienza viene sempre citata, nel rispetto della trasparenza e della proprietà intellettuale.

Alcuni contenuti e porzioni di codice presenti in questo repository sono stati realizzati anche grazie al supporto di strumenti di intelligenza artificiale, il cui contributo ha permesso di arricchire e velocizzare la produzione del materiale.

Per ulteriori dettagli, approfondimenti o richieste di chiarimento, si invita a consultare il sito [alnao.it](https://www.alnao.it).

## License
Public projects
<a href="https://it.wikipedia.org/wiki/GNU_General_Public_License" valign="middle"><img src="https://img.shields.io/badge/License-GNU-blue" style="height:22px;" valign="middle"></a>
*Free Software!*
