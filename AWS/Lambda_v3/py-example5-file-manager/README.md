# Aws Lambda example5-file-manager

> **Serverless Framework v3 deprecato: con la versione attuale (v4) questo esempio non funziona.**
> L'esempio usa il Serverless Framework v3 (`frameworkVersion: '3'`), che non è più mantenuto e non riceve aggiornamenti di sicurezza.
> Con la v4, quella installata da `npm install -g serverless`, ogni comando (`sls deploy`, `sls invoke`, `sls logs`, `sls remove`) fallisce con l'errore `No version found for 3`.
> Per usarlo serve la v3: `npx serverless@3 <comando>` oppure `npm install -g serverless@3` (dettagli nel [README degli esempi Lambda](../README.md)).


Questo esempio illustra come reagire a un evento S3 con una funzione AWS Lambda in Python (Serverless Framework versione 3): quando un file `.txt` viene caricato nel bucket sorgente, la lambda ne copia il contenuto nel bucket di destinazione con il nome `<nome>NEW.file` (il codice è predisposto per sostituire la copia con una miniatura di immagine).

Il progetto usa il Serverless Framework versione 3 (`frameworkVersion: '3'`)
```
npm install -g serverless@3
```

Creazione con comando e template https://www.serverless.com/framework/docs/providers/aws/cli-reference/create
```
$ sls create --template aws-python3 --path py-example5-file-manager
```

Come funziona
- `alberto-sorgente`: bucket creato dal Serverless Framework grazie all'evento `s3` della funzione (solo file `.txt`)
- `alberto-destination`: bucket creato nella sezione `resources` del `serverless.yml`, senza eventi (nessun rischio di cicli) e senza ACL pubbliche
- permessi IAM minimi: `s3:GetObject` sul sorgente e `s3:PutObject` sulla destinazione
- la chiave dell'evento S3 viene decodificata (`unquote_plus`), quindi funzionano anche nomi con spazi o accenti
- i nomi dei bucket S3 sono globali: se sono già usati da altri vanno cambiati in `custom` nel `serverless.yml`

Deploy
```
$ cd py-example5-file-manager/
$ sls deploy -v
```

Prova: caricare un file `.txt` nel bucket sorgente e controllare che nel bucket di destinazione compaia il nuovo file
```
$ echo ciao > prova.txt
$ aws s3 cp prova.txt s3://alberto-sorgente/
$ aws s3 ls s3://alberto-destination/
```

Per cancellare TUTTO bisogna prima svuotare i due bucket (CloudFormation non cancella bucket con oggetti), poi
```
$ sls remove
```

Nota: il plugin `serverless-python-requirements` non serve più (non ci sono dipendenze esterne), quindi non c'è più nemmeno il `package.json`. Se si volesse usarlo con una libreria immagini, va aggiunto a `plugins` nel `serverless.yml` e installato con `npm install -D serverless-python-requirements serverless@3`: senza `serverless@3`, npm installa nel progetto la v2 come peer dependency, e la v3 esegue quella copia locale, che rifiuta `frameworkVersion: '3'`.

Log: `sls logs -f s3_copy_generator -t`


## Changelog
| Data | Modifica |
|------|----------|
| 2026-11-17 | Aggiunta la sezione Changelog |
| 2026-12-14 | Revisione: python3.12, IAM minimo, bucket destinazione, no ACL |
| 2026-12-14 | Rimossi package.json e node_modules: plugin non più usato |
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

