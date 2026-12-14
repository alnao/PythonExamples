# Flask Login — adattamento tutorial

Applicazione Flask con sessione e autenticazione locale su SQLite.

## Stato

| Stato | Python | Persistenza | Test |
|---|---:|---|---|
| attivo, adattamento tutorial | 3.13 consigliato | SQLite | da aggiungere |

La chiave di sessione viene generata in memoria all'avvio tramite `os.urandom(24)` e non è inserita nel sorgente.

## Changelog

| Data | Modifica |
|------|----------|
| 2026-11-30 | Secret Flask hardcoded sostituito da chiave casuale in memoria |

# &lt; AlNao /&gt;
Tutti i codici sorgente e le informazioni presenti in questo repository sono frutto di un attento e paziente lavoro di sviluppo da parte di AlNao.

Alcuni contenuti sono stati realizzati con il supporto di strumenti di intelligenza artificiale e sono stati verificati prima della pubblicazione.

Per ulteriori dettagli visitare il sito [AlNao.it](https://www.alnao.it).

## License
Public projects
<a href="https://www.gnu.org/licenses/gpl-3.0" valign="middle"><img src="https://img.shields.io/badge/License-GPL%20v3-blue?style=plastic" alt="GPL v3" valign="middle" /></a>
*Free Software!*