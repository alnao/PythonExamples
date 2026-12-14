# Aws Lambda example6-sqs-post
Questo esempio illustra come inviare un messaggio su una coda SQS da una funzione AWS Lambda in Python (Serverless Framework versione 3). Lo stack crea anche la coda `aws-py-lambda-example6-queue`, usata dall'esempio `py-example6-sqs-get`: **va quindi deployato per primo**.

> **Serverless Framework v3 deprecato: con la versione attuale (v4) questo esempio non funziona.**
> L'esempio usa il Serverless Framework v3 (`frameworkVersion: '3'`), che non è più mantenuto e non riceve aggiornamenti di sicurezza.
> Con la v4, quella installata da `npm install -g serverless`, ogni comando (`sls deploy`, `sls invoke`, `sls logs`, `sls remove`) fallisce con l'errore `No version found for 3`.
> Per usarlo serve la v3: `npx serverless@3 <comando>` oppure `npm install -g serverless@3` (dettagli nel [README degli esempi Lambda](../README.md)).


Il progetto usa il Serverless Framework versione 3 (`frameworkVersion: '3'`)
```
npm install -g serverless@3
```

Creazione con comando e template https://www.serverless.com/framework/docs/providers/aws/cli-reference/create
```
$ sls create --template aws-python3 --path py-example6-sqs-post
```

Come funziona
- il nome della coda arriva dalla variabile d'ambiente `QUEUE_NAME` (niente più account id e nomi di code scritti nel codice)
- il ruolo IAM può solo fare `sqs:GetQueueUrl` e `sqs:SendMessage` su quella coda
- il messaggio è un JSON con `arrivato`, `messaggio` e `createdAt` (UTC); la risposta contiene il `MessageId` assegnato da SQS

Deploy e invocazione
```
$ cd py-example6-sqs-post/
$ sls deploy -v
$ sls invoke -f sqspost
```

Per cancellare, prima lo stack `py-example6-sqs-get` poi questo (la coda viene rimossa con lo stack)
```
$ sls remove
```


## Changelog
| Data | Modifica |
|------|----------|
| 2026-11-17 | Aggiunta la sezione Changelog |
| 2026-12-14 | Revisione: python3.12, coda creata nello stack, IAM minimo |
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

