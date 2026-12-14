# Aws Lambda example10-bedrock-ai
Questo esempio mostra una funzione AWS Lambda in Python che usa un servizio di intelligenza artificiale: **Amazon Bedrock** con l'API `Converse` (Serverless Framework versione 3). 

> **Serverless Framework v3 deprecato: con la versione attuale (v4) questo esempio non funziona.**
> L'esempio usa il Serverless Framework v3 (`frameworkVersion: '3'`), che non è più mantenuto e non riceve aggiornamenti di sicurezza.
> Con la v4, quella installata da `npm install -g serverless`, ogni comando (`sls deploy`, `sls invoke`, `sls logs`, `sls remove`) fallisce con l'errore `No version found for 3`.
> Per usarlo serve la v3: `npx serverless@3 <comando>` oppure `npm install -g serverless@3` (dettagli nel [README degli esempi Lambda](../README.md)).

La funzione è esposta con una HTTP API e, dato un testo, può riassumerlo, valutarne il sentiment o tradurlo in inglese.

```
npm install -g serverless@3
```

**Prerequisito**: in Bedrock (console AWS, regione `eu-central-1`) il modello deve essere disponibile per l'account. Per default si usa il profilo di inferenza `eu.amazon.nova-lite-v1:0`, definito in `custom.modelId` di `serverless.yml`; se l'id non è valido o il modello non è accessibile si può usare un altro modello, cambiando anche la riga `foundation-model` nei permessi IAM. L'elenco dei profili si ottiene con `aws bedrock list-inference-profiles`.

**Costi**: ogni chiamata è a pagamento in base ai token di input e output (con Nova Lite sono frazioni di centesimo a richiesta). Il testo è limitato a 20000 caratteri e la risposta a 500 token.

Come funziona
- body della richiesta: `{"testo": "...", "operazione": "riassunto|sentiment|traduzione"}` (`operazione` vale `riassunto` se omessa)
- ogni operazione corrisponde a un'istruzione di sistema (dizionario `OPERAZIONI` in `handler.py`); il testo dell'utente è passato come messaggio, separato dalle istruzioni
- la risposta contiene `risultato`, il `modello` e i `token` consumati; gli errori di input rispondono 400
- il ruolo IAM può solo fare `bedrock:InvokeModel` sul profilo e sul modello indicati
- `timeout: 30` secondi, perché un modello impiega più dei 3 secondi di default

Deploy e prova (l'URL viene stampato a fine deploy)
```
$ cd py-example10-bedrock-ai/
$ sls deploy -v
$ curl -X POST -H "Content-Type: application/json" \
    -d '{"testo":"Il servizio è stato veloce e il personale gentilissimo.","operazione":"sentiment"}' \
    https://<id>.execute-api.eu-central-1.amazonaws.com/analizza
```

**Sicurezza**: l'API non ha autenticazione e ogni chiamata costa: chiunque conosca l'URL può generare spesa. Usare solo per prove e cancellare lo stack a fine uso (per un uso reale aggiungere un authorizer e un limite di richieste).

Per cancellare
```
$ sls remove
```


## Changelog
| Data | Modifica |
|------|----------|
| 2026-12-14 | Creato esempio Lambda con Amazon Bedrock |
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

