# 15StreamProcessingKafka

Esempio di stream processing con Kafka in Docker Compose:

- un **producer** Python (Flask) che invia messaggi JSON su un topic: in automatico ogni 10-100 secondi e **manualmente** da pagina web o con `curl`
- un **consumer** Python (Flask) che legge ed elabora i messaggi e mostra le **esecuzioni** (esito, latenza, durata, risultato) in una pagina web e con un'API JSON
- stack `Zookeeper + Kafka` basato sulle immagini Confluent (`confluentinc/cp-kafka:7.4.0`).

## Avvio con Docker Compose

```bash
cd Docker/15StreamProcessingKafka
docker compose up --build
```

| Servizio | URL | Cosa fa |
|---|---|---|
| producer | http://localhost:5010 | pagina per inviare messaggi manuali + elenco degli ultimi inviati |
| consumer | http://localhost:5011 | elenco delle esecuzioni del consumer, aggiornato ogni 2 secondi, con filtro ok/errori |

Nei log restano visibili sia i messaggi prodotti sia quelli consumati.

## Struttura

- `app/producer.py`: producer Kafka + app Flask (`/`, `POST /send`, `GET /sent`, `/health`); thread di invio automatico.
- `app/consumer.py`: consumer Kafka in un thread separato + app Flask (`/`, `GET /executions`, `GET /executions/<id>`, `/health`); la funzione `process()` contiene la logica di elaborazione.
- `app/templates/`: le due pagine web (HTML e JavaScript senza librerie esterne); i dati dei messaggi sono inseriti nella pagina come testo (`textContent`), quindi un messaggio non viene mai interpretato come HTML.
- `app/common.py`: configurazione da variabili d'ambiente.

## Invio di messaggi manuali (producer)

Dalla pagina http://localhost:5010 si scrive un oggetto JSON (con chiave opzionale) e si preme **Invia**; la risposta mostra partition e offset in cui Kafka ha scritto il messaggio.

Con `curl`:

```bash
# messaggio JSON (l'oggetto è il messaggio); chiave opzionale nel query string
curl -X POST "http://localhost:5010/send?key=ordine-42" -H "Content-Type: application/json" -d '{"text": "ciao Kafka", "ordine": 42}'

# testo semplice: diventa {"text": "..."}
curl -X POST http://localhost:5010/send -d 'ciao Kafka in testo semplice'

# ultimi messaggi inviati (automatici e manuali)
curl http://localhost:5010/sent
```

Il producer aggiunge `source` (`manual` o `auto`) e `timestamp` se non sono già nel messaggio. Un corpo JSON che non è un oggetto (es. una lista) viene rifiutato con `400`.

Per vedere un'esecuzione in **errore** nel consumer si può scrivere direttamente sul topic un messaggio che non è JSON, con il client a riga di comando di Kafka:

```bash
docker compose exec kafka bash -c "echo 'questo non e JSON' | kafka-console-producer --bootstrap-server localhost:9092 --topic demo-topic"
```

## Esecuzioni del consumer

Per ogni messaggio il consumer registra un'esecuzione con: partition/offset, chiave, latenza (tempo tra la scrittura su Kafka e la lettura), durata dell'elaborazione, esito (`ok`/`error`), messaggio e risultato. L'elaborazione di esempio (`process()`) conta i campi del messaggio e, se c'è un campo `text`, parole e caratteri e lo converte in maiuscolo.

Un messaggio non valido (non JSON, o JSON che non è un oggetto) diventa un'esecuzione in errore e il consumer continua con i messaggi successivi: nella versione precedente la deserializzazione JSON era nel `KafkaConsumer` e un messaggio così bloccava il consumer. Se la connessione a Kafka cade, il thread del consumer riprova ogni 5 secondi e la pagina web resta disponibile (lo stato è nel riquadro "stato consumer" e in `/health`).

```bash
# tutte le esecuzioni (le più recenti per prime) e i contatori
curl http://localhost:5011/executions

# solo gli errori, al massimo 10
curl "http://localhost:5011/executions?status=error&limit=10"

# una singola esecuzione
curl http://localhost:5011/executions/1
```

Lo storico è in memoria (ultime `MAX_HISTORY` esecuzioni dall'avvio): al riavvio del consumer si svuota, mentre gli offset del gruppo restano su Kafka e i messaggi già letti non vengono rielaborati.

## Dettagli

- Topic di default: `demo-topic`
- Bootstrap servers: `kafka:9092` (configurato in `docker-compose.yml`)
- Modificabili via variabili d'ambiente (vedi `.env.example`):
  - `KAFKA_BOOTSTRAP_SERVERS`, `KAFKA_TOPIC`, `KAFKA_GROUP_ID`
  - `AUTO_PRODUCE` (`true`/`false`): invio automatico del producer
  - `PRODUCER_PORT`, `CONSUMER_PORT`: porte delle due pagine web (5010 e 5011)
  - `PRODUCER_UI_URL`, `CONSUMER_UI_URL`: link tra le due pagine
  - `MAX_HISTORY`: quanti messaggi inviati / esecuzioni tenere in memoria (default 200)


## Verifica

Sequenza di prova con lo stack avviato (`docker compose up --build`) e risultati attesi:

```bash
# 1. le due pagine web rispondono (200)
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:5010/
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:5011/

# 2. messaggio JSON con chiave: 201 con partition e offset
curl -X POST "http://localhost:5010/send?key=ordine-42" -H "Content-Type: application/json" -d '{"text": "ciao Kafka dal curl", "ordine": 42}'

# 3. testo semplice: 201, il messaggio diventa {"text": "..."}
curl -X POST http://localhost:5010/send -d 'messaggio in testo semplice'

# 4. JSON che non è un oggetto: 400
curl -X POST http://localhost:5010/send -H "Content-Type: application/json" -d '[1, 2]'

# 5. messaggio non JSON scritto direttamente sul topic
docker compose exec kafka bash -c "echo 'questo non e JSON' | kafka-console-producer --bootstrap-server localhost:9092 --topic demo-topic"

# 6. esecuzioni: i messaggi 2 e 3 sono "ok" (con words, chars, upper), il 5 è "error" (JSONDecodeError)
curl http://localhost:5011/executions
curl "http://localhost:5011/executions?status=error&limit=1"

# 7. stato dei servizi: producer "ok", consumer "in ascolto"
curl http://localhost:5010/health
curl http://localhost:5011/health
```

Esempio di esecuzione registrata dal consumer (`GET /executions/<id>`):

```json
{"id": 2, "status": "ok", "topic": "demo-topic", "partition": 0, "offset": 1, "key": "ordine-42",
 "latency_ms": 3, "duration_ms": 0.037,
 "value": {"text": "ciao Kafka dal curl", "ordine": 42, "source": "manual", "timestamp": "..."},
 "result": {"fields": 4, "words": 4, "chars": 19, "upper": "CIAO KAFKA DAL CURL"},
 "error": null, "received_at": "..."}
```


## Stato

| Stato | Python | Test | Interfacce |
|---|---:|---|---|
| attivo; demo didattico | 3.11+ | manuali (sezione Verifica), automatici da aggiungere | web + REST su porte 5010 (producer) e 5011 (consumer) |

Storico dei messaggi inviati e delle esecuzioni solo in memoria; nessuna autenticazione sulle pagine web (uso solo locale).


## Changelog
| Data | Modifica |
|------|----------|
| 2026-11-17 | Aggiunta la sezione Changelog |
| 2026-11-30 | Configurazione Kafka aggiunta all'env example |
| 2026-12-14 | Invio manuale messaggi e pagina esecuzioni del consumer |
| 2026-12-14 | README: verifica, stato e gestione messaggi non validi |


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


