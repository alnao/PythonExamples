# Esempio 13 FastAPI with AuthJWT

Esempio minimale di autenticazione JWT con FastAPI, pronto per essere eseguito in Docker.

Gli utenti registrati sono salvati in un database **PostgreSQL** (tabella `users`, con il solo hash bcrypt della password): i dati sono in un volume Docker e sopravvivono al riavvio dei container.

## Struttura

- `app/main.py`: API FastAPI con:
  - `/register`: registra un utente nella tabella `users` di PostgreSQL
  - `/token`: login OAuth2 password flow e generazione access token JWT
  - `/me`: endpoint protetto che restituisce l'utente corrente
  - `/service`: esempio di servizio protetto dal JWT
- `app/database.py`: connessione a PostgreSQL con SQLAlchemy 2.0 e driver psycopg 3 (`DATABASE_URL`), una sessione per richiesta.
- `app/models.py`: modello ORM `UserModel` della tabella `users` (creata all'avvio dell'API se non esiste).
- `docker-compose.yml`: servizi `db` (PostgreSQL 17, volume `dati_postgres`) e `api` (parte solo quando il db è pronto).
- `.env.example`: chiave JWT, credenziali del database e `DATABASE_URL`.
- `Dockerfile`: immagine Python 3.11 con FastAPI e Uvicorn.
- `requirements.txt`: dipendenze Python.

## Esecuzione con Docker Compose

```bash
cd Docker/13FastAPIAuthJWT
docker compose up -d --build
```

Poi apri `http://127.0.0.1:8000/docs`.

## Avvio locale (senza Docker per l'API)

PostgreSQL resta in Docker (porta `5434` sull'host), l'API gira in locale: senza `DATABASE_URL` si collega a `localhost:5434` con le credenziali di `.env.example`.

```bash
cd Docker/13FastAPIAuthJWT
docker compose up -d db
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Vai su `http://127.0.0.1:8000/docs` per provare le API.

## Persistenza dei dati

- `docker compose down` ferma e rimuove i container ma **conserva** il volume `dati_postgres`: al successivo `up` gli utenti ci sono ancora.
- `docker compose down -v` rimuove anche il volume: tutti gli utenti vengono cancellati.
- Con `JWT_SECRET_KEY` fissa (in `.env.example`) anche i token emessi prima del riavvio restano validi fino alla scadenza (30 minuti).
- Per vedere il contenuto della tabella:
  ```bash
  docker compose exec db psql -U authjwt -d authjwt -c "select id, username, full_name, created_at from users;"
  ```


## Test generale
```bash

# Registra un utente:
curl -X POST "http://127.0.0.1:8000/register" -H "Content-Type: application/json" -d '{"username":"alnao","password":"Password123!","full_name":"Al Nao"}'

# Ottieni il token:
response=$(curl -X POST "http://127.0.0.1:8000/token" -H "Content-Type: application/x-www-form-urlencoded" -d "username=alnao&password=Password123!")
token=$(echo $response | jq -r .access_token)
echo "Token ottenuto: $token"

# Esecuzione api ME e service

curl "http://127.0.0.1:8000/me" -H "Authorization: Bearer $token"

curl "http://127.0.0.1:8000/service" -H "Authorization: Bearer $token"
#JSON con orario del server e messaggio di saluto personalizzato.
```


## Stato

| Stato | Python | Test | Persistenza |
|---|---:|---|---|
| attivo; demo didattico | 3.11+ | da aggiungere | PostgreSQL 17 (volume Docker) |

Configurazione tramite `JWT_SECRET_KEY` e `DATABASE_URL` in `.env.example`; il demo genera una chiave JWT casuale in memoria se la variabile non è impostata. Cambiare password e chiave prima di qualsiasi uso non didattico.


## Changelog
| Data | Modifica |
|------|----------|
| 2026-11-17 | Aggiunta la sezione Changelog |
| 2026-11-30 | JWT corretto per secret env, UTC e lint Ruff |
| 2026-12-14 | Utenti persistenti su PostgreSQL con volume Docker |


# &lt; AlNao /&gt;
Tutti i codici sorgente e le informazioni presenti in questo repository sono frutto di un attento e paziente lavoro di sviluppo da parte di AlNao, che si è impegnato a verificarne la correttezza nella massima misura possibile. Qualora parte del codice o dei contenuti sia stato tratto da fonti esterne, la relativa provenienza viene sempre citata, nel rispetto della trasparenza e della proprietà intellettuale. 


Alcuni contenuti e porzioni di codice presenti in questo repository sono stati realizzati anche grazie al supporto di strumenti di intelligenza artificiale, il cui contributo ha permesso di arricchire e velocizzare la produzione del materiale. Ogni informazione e frammento di codice è stato comunque attentamente verificato e validato, con l’obiettivo di garantire la massima qualità e affidabilità dei contenuti offerti. 


Per ulteriori dettagli, approfondimenti o richieste di chiarimento, si invita a consultare il sito [AlNao.it](https://www.alnao.it/).


## License
Made with ❤️ by <a href="https://www.alnao.it">AlNao</a>
&bull; 
Public projects 
<a href="https://www.gnu.org/licenses/gpl-3.0"  valign="middle"> <img src="https://img.shields.io/badge/License-GPL%20v3-blue?style=plastic" alt="GPL v3" valign="middle" /></a>
*Free Software!*


Il software è distribuito secondo i termini della GNU General Public License v3.0. L'uso, la modifica e la ridistribuzione sono consentiti, a condizione che ogni copia o lavoro derivato sia rilasciato con la stessa licenza. Il contenuto è fornito "così com'è", senza alcuna garanzia, esplicita o implicita.


The software is distributed under the terms of the GNU General Public License v3.0. Use, modification, and redistribution are permitted, provided that any copy or derivative work is released under the same license. The content is provided "as is", without any warranty, express or implied.

