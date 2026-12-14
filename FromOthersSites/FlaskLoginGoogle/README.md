# FlaskLoginGoogle
Esempio preso dal sito:
[realpython.com/flask-google-login/](https://realpython.com/flask-google-login/)


Vedere configurazione configurazione di Google api-Credenziali di tipo **OAuth 2.0**: 
[console.cloud.google.com/apis/credentials](https://console.cloud.google.com/apis/credentials)
dopo devono essere configurate le due variabili di ambiente 
```GOOGLE_CLIENT_ID``` e ```GOOGLE_CLIENT_SECRET``` 

## Comandi per l'installazione:
```
pip install -r requirements.txt
pip freeze
```

## Comandi per la creazione del db:
```
CREATE TABLE user (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT UNIQUE NOT NULL,
  profile_pic TEXT NOT NULL
);
```
## Comandi per l'esecuzione:
```
python app.py
```


## Changelog
| Data | Modifica |
|------|----------|
| 2026-11-17 | Aggiunta la sezione Changelog |
| 2026-11-30 | Stato e configurazione OAuth env documentati |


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

## Stato

| Stato | Python | Test | Dipendenze esterne |
|---|---:|---|---|
| attivo, adattamento tutorial | 3.13 consigliato | da aggiungere | Google OAuth 2.0 |

Copiare `.env.example` in `.env`; non committare `GOOGLE_CLIENT_SECRET` né `SECRET_KEY`.

