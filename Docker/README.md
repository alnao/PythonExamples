# Catalogo Docker Compose

## Stato generale

| Esempio | Stato | Stack | Porte | Health check |
|---|---|---|---|---|
| 01 Pandas | attivo | Python | locale | nessuna dipendenza Compose |
| 02 Flask Login | attivo | Flask, SQLite | 5000 | da standardizzare |
| 03 API persone | attivo | Python API | 5000 | da aggiungere |
| 04 Flask LDAP | attivo | Flask, LDAP | 5000 | da standardizzare |
| 05 Flask SAML | sperimentale | Flask, SAML | 5000 | da standardizzare |
| 06 Traduttore SRT | attivo | Python | locale | nessuna dipendenza Compose |
| 07 Docker Compose API | attivo | Flask, API, PostgreSQL | vedi README | da standardizzare |
| 08 MySQL + Kubernetes | attivo | Flask, MySQL, Minikube | vedi README | da standardizzare |
| 09 DynamoDB | sperimentale | FastAPI, Flask, DynamoDB locale | 8000 | da standardizzare |
| 10 Robot Framework | attivo | DynamoDB, Kafka, Flask | vedi README | da standardizzare |
| 11 Llama Raspberry | sperimentale | Llama, Ollama/CPU-GPU | vedi README | dipendenze hardware |
| 12 Kubernetes scaling | attivo | Kubernetes HPA | vedi README | da standardizzare |
| 13 FastAPI Auth JWT | attivo | FastAPI, JWT | 8000 | da aggiungere |
| 14 Celery Redis | attivo | Flask, Celery, Redis | 5001 | Redis da standardizzare |
| 15 Kafka | attivo | Kafka, producer, consumer | 9092 | Kafka e Zookeeper |
| 16 SQLAlchemy PostgreSQL | riferimento | FastAPI, SQLAlchemy, Alembic, PostgreSQL | 8000, 5433, 8081 | database e API |

## Standard richiesto

- profile separati per demo, test e strumenti;
- health check per ogni servizio applicativo e data service;
- dipendenze con `condition: service_healthy`;
- `.env.example` senza secret reali;
- `docker compose config` come verifica minima;
- `docker compose down -v` documentato per la distruzione dei dati.

## Changelog

| Data | Modifica |
|------|----------|
| 2026-11-30 | Catalogo esteso a tutti i 16 esempi Docker |
| 2026-11-30 | Secret demo Docker uniformati tramite env o Kubernetes Secret |

# &lt; AlNao /&gt;
Tutti i contenuti sono distribuiti secondo GNU GPL v3.0. Consultare i README degli esempi per licenza e provenienza.
