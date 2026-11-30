# Esempio 04 — Flask Login LDAP

Applicazione Flask con autenticazione LDAP/Active Directory.

## Stato

| Stato | Python | Dipendenze esterne | Test |
|---|---:|---|---|
| attivo | 3.13 consigliato | server LDAP/AD | da aggiungere |

## Configurazione

Copiare `.env.example` in `.env` e configurare server, bind user, password e search base.

```bash
cd Docker/04FlaskLoginLdap
pip install -r requirements.txt
python app.py
```

L'applicazione poi disponibile su `http://127.0.0.1:8001`.

## Changelog

| Data | Modifica |
|------|----------|
| 2026-11-30 | Secret, credenziali LDAP e configurazione server spostati in ambiente |

# &lt; AlNao /&gt;
Tutti i codici sorgente e le informazioni presenti in questo repository sono frutto di un attento e paziente lavoro di sviluppo da parte di AlNao.

Alcuni contenuti sono stati realizzati con il supporto di strumenti di intelligenza artificiale e sono stati verificati prima della pubblicazione.

Per ulteriori dettagli visitare il sito [AlNao.it](https://www.alnao.it).

## License
Public projects
<a href="https://www.gnu.org/licenses/gpl-3.0" valign="middle"><img src="https://img.shields.io/badge/License-GPL%20v3-blue?style=plastic" alt="GPL v3" valign="middle" /></a>
*Free Software!*