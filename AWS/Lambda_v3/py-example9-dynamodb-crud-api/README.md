# Aws Lambda example9-dynamodb-crud-api
Questo esempio espone delle API REST (CRUD) su una tabella **DynamoDB** con AWS Lambda in Python e una HTTP API di API Gateway (Serverless Framework versione 3). Nella cartella `frontend/` c'è una pagina HTML + JavaScript + Bootstrap 5 che le consuma.

> **Serverless Framework v3 deprecato: con la versione attuale (v4) questo esempio non funziona.**
> L'esempio usa il Serverless Framework v3 (`frameworkVersion: '3'`), che non è più mantenuto e non riceve aggiornamenti di sicurezza.
> Con la v4, quella installata da `npm install -g serverless`, ogni comando (`sls deploy`, `sls invoke`, `sls logs`, `sls remove`) fallisce con l'errore `No version found for 3`.
> Per usarlo serve la v3: `npx serverless@3 <comando>` oppure `npm install -g serverless@3` (dettagli nel [README degli esempi Lambda](../README.md)).


```
npm install -g serverless@3
```

Risorse create dallo stack
- tabella DynamoDB `aws-py-lambda-example9-items` (chiave `id`, pagamento a consumo)
- 5 funzioni Lambda (una per operazione) e la HTTP API con CORS abilitato
- ruolo IAM con soli `Scan`, `GetItem`, `PutItem`, `UpdateItem`, `DeleteItem` su quella tabella

API
| Metodo | Rotta | Funzione | Risposta |
|--------|-------|----------|----------|
| GET | `/items` | `lista` | 200, array di elementi |
| GET | `/items/{id}` | `leggi` | 200, oppure 404 |
| POST | `/items` | `crea` | 201, elemento creato (con `id` UUID generato dal server) |
| PUT | `/items/{id}` | `aggiorna` | 200, elemento aggiornato, oppure 404 |
| DELETE | `/items/{id}` | `elimina` | 204, oppure 404 |

Campi dell'elemento: `nome` (obbligatorio), `descrizione`, `prezzo` (numero), più `id`, `createdAt` e `updatedAt` gestiti dal server. Gli altri campi inviati nel body vengono ignorati.

Note sul codice
- DynamoDB restituisce i numeri come `Decimal`: `handler.py` li converte per la serializzazione JSON
- `aggiorna` ed `elimina` usano `ConditionExpression='attribute_exists(id)'`, così rispondono 404 invece di creare o ignorare elementi inesistenti
- `lista` usa una `scan`: va bene per un esempio, per tabelle grandi servono una query e la paginazione verso il client

Deploy e prova (l'URL viene stampato a fine deploy)
```
$ cd py-example9-dynamodb-crud-api/
$ sls deploy -v
$ curl -X POST -H "Content-Type: application/json" -d '{"nome":"Penna","prezzo":1.5}' https://<id>.execute-api.eu-central-1.amazonaws.com/items
$ curl https://<id>.execute-api.eu-central-1.amazonaws.com/items
```

Pagina web
- aprire `frontend/index.html` nel browser (basta il doppio click, non serve un web server; Bootstrap è caricato da cdnjs)
- incollare l'URL base dell'API (senza `/items`) e premere "Salva e ricarica": l'URL è conservato nel `localStorage` del browser
- la pagina elenca i prodotti e permette di crearli, modificarli ed eliminarli
- i dati sono scritti nella tabella con `textContent`, quindi il contenuto dei campi non viene interpretato come HTML

**Sicurezza**: l'API non ha autenticazione e il CORS accetta qualsiasi origine (`*`), per semplicità. Chiunque conosca l'URL può leggere e scrivere i dati: usare solo per prove e cancellare lo stack a fine uso (per un uso reale aggiungere un authorizer JWT/IAM e restringere `allowedOrigins`).

Per cancellare (la tabella viene eliminata insieme ai dati)
```
$ sls remove
```


## Changelog
| Data | Modifica |
|------|----------|
| 2026-12-14 | Creato esempio API CRUD DynamoDB con pagina web |
| 2026-12-14 | Tabella: rimosso tag Name esplicito, valgono gli stackTags |
| 2026-12-14 | Aggiunto avviso: Serverless v3 deprecato, non funziona con v4 |
| 2026-12-14 | Cartella rinominata in Lambda_v3: aggiornati tag Name e Project |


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

