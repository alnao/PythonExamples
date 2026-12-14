# RobotFramework esempio 01 — login locale

Esempio E2E completamente locale. Nessun sito pubblico viene usato: Flask serve una pagina login, Selenium Chrome esegue i test e Robot produce report HTML/XML.

## Avvio completo

```bash
cd RobotFramework/Es01Simple
docker compose --profile e2e up --build --abort-on-container-exit
docker compose --profile e2e down -v
```

## Variabili

- `APP_URL`: URL dell'applicazione, default `http://app:5000/login`
- `SELENIUM_URL`: Selenium Grid, default `http://chrome:4444/wd/hub`

## Struttura

```text
Es01Simple/
├── app.py
├── Dockerfile
├── docker-compose.yml
├── test.robot
├── test.resource
└── run-tests.sh
```

## Test inclusi

- login valido;
- username errato;
- password errata;
- campi vuoti.

## Changelog

| Data | Modifica |
|------|----------|
| 2026-11-30 | Sostituito il sito pubblico con app Flask locale e Selenium Grid |

# &lt; AlNao /&gt;
Tutti i codici sorgente e le informazioni presenti in questo repository sono frutto di un attento e paziente lavoro di sviluppo da parte di AlNao.

Alcuni contenuti sono stati realizzati con il supporto di strumenti di intelligenza artificiale e sono stati verificati prima della pubblicazione.

Per ulteriori informazioni visitare [AlNao.it](https://www.alnao.it).

## License
Public projects
<a href="https://it.wikipedia.org/wiki/GNU_General_Public_License" valign="middle"><img src="https://img.shields.io/badge/License-GNU-blue" style="height:22px;" valign="middle"></a>
*Free Software!*
