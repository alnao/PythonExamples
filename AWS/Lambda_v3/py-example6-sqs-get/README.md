
# Aws Lambda example6-sqs-get
Questo esempio illustra come leggere e cancellare un messaggio da una coda SQS con una funzione AWS Lambda in Python (Serverless Framework versione 3). La coda `aws-py-lambda-example6-queue` è creata dallo stack `py-example6-sqs-post`, che va deployato prima.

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
$ sls create --template aws-python3 --path py-example6-sqs-get
```

Come funziona
- il nome della coda arriva dalla variabile d'ambiente `QUEUE_NAME`
- il ruolo IAM può solo fare `sqs:GetQueueUrl`, `sqs:ReceiveMessage` e `sqs:DeleteMessage` su quella coda
- se la coda è vuota la lambda risponde `statusCode` 204 invece di andare in errore
- il messaggio letto viene cancellato dalla coda

Deploy e invocazione (dopo aver inviato un messaggio con `py-example6-sqs-post`)
```
$ cd py-example6-sqs-get/
$ sls deploy -v
$ sls invoke -f sqsget
```

Per cancellare questo stack (prima di quello `post`)
```
$ sls remove
```


## Changelog
| Data | Modifica |
|------|----------|
| 2026-11-17 | Aggiunta la sezione Changelog |
| 2026-12-14 | Revisione: python3.12, coda vuota gestita, IAM minimo |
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

