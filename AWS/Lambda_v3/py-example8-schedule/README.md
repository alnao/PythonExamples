
# Aws Lambda example8-schedule
Questo esempio mostra come eseguire una funzione AWS Lambda in Python a intervalli regolari con una regola di EventBridge (Serverless Framework versione 3).

> **Serverless Framework v3 deprecato: con la versione attuale (v4) questo esempio non funziona.**
> L'esempio usa il Serverless Framework v3 (`frameworkVersion: '3'`), che non è più mantenuto e non riceve aggiornamenti di sicurezza.
> Con la v4, quella installata da `npm install -g serverless`, ogni comando (`sls deploy`, `sls invoke`, `sls logs`, `sls remove`) fallisce con l'errore `No version found for 3`.
> Per usarlo serve la v3: `npx serverless@3 <comando>` oppure `npm install -g serverless@3` (dettagli nel [README degli esempi Lambda](../README.md)).


```
npm install -g serverless@3
```

Come funziona
- la funzione `schedulata` ha due eventi `schedule`: `rate(5 minutes)` e `cron(0 7 ? * MON-FRI *)`
- le espressioni cron di EventBridge hanno 6 campi (minuti, ore, giorno del mese, mese, giorno della settimana, anno) e sono sempre in **UTC**; tra `giorno del mese` e `giorno della settimana` uno dei due deve essere `?`
- la funzione scrive nei log l'ora di esecuzione e l'evento ricevuto
- per cambiare la pianificazione si modifica `serverless.yml`; per fermarla senza cancellare lo stack mettere `enabled: false`

**Attenzione ai costi**: con `rate(5 minutes)` la funzione gira circa 8600 volte al mese (ampiamente nel piano gratuito), ma conviene fare `sls remove` a fine prova.

Deploy e prova
```
$ cd py-example8-schedule/
$ sls deploy -v
$ sls invoke -f schedulata
$ sls logs -f schedulata --startTime 30m
```

Per cancellare
```
$ sls remove
```


## Changelog
| Data | Modifica |
|------|----------|
| 2026-12-14 | Creato esempio Lambda pianificata con EventBridge |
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

