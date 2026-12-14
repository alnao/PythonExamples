# <Nome progetto>

Descrizione breve dello scopo e del livello del progetto.

## Stato

| Stato | Python | Test | Dipendenze esterne |
|---|---:|---|---|
| attivo / deprecato / sperimentale | 3.13 | pytest / Robot / nessuno | locale / cloud / nessuna |

## Funzionalità

- ...

## Prerequisiti

- Python 3.13 o versione dichiarata nel `pyproject.toml`
- Docker, quando indicato
- Account o servizi esterni, solo se davvero necessari

## Installazione

```bash
cd <cartella>
uv sync --extra dev
cp .env.example .env  # solo se esiste
```

## Avvio

```bash
uv run python app.py
```

## Test

```bash
uv run pytest -q
uv run ruff check .
```

## Struttura

```text
<cartella>/
├── pyproject.toml
├── uv.lock
├── README.md
└── ...
```

## Configurazione

Elencare esclusivamente le variabili necessarie. Nessun secret reale nel repository.

## Changelog

| Data | Modifica |
|------|----------|
| 2026-11-30 | Prima versione / manutenzione documentale |

# < AlNao />

Il footer GPL pubblico deve essere copiato da un README esistente e non modificato.