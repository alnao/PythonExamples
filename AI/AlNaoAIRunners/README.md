# AlNaoAIRunners

**AlNaoAIRunners** esegue piani di sviluppo con agenti AI: a riga di comando (Claude Code, Gemini CLI, GitHub Copilot CLI, Kiro CLI, Antigravity CLI) oppure via API (Claude Agent SDK, Gemini API). Un piano è una sequenza di task: il runner clona il repository, crea il branch di lavoro, esegue i task uno dopo l'altro (ognuno con il suo agente, modello e prompt), verifica il codice con un comando di validazione facoltativo, fa un commit dopo ogni task, salva i report e alla fine, se richiesto, esegue il push.

Due processi:
- **web** (Flask, `python app.py`): crea, modifica e controlla i piani;
- **worker** (APScheduler, `python -m python.worker`): esegue i piani schedulati, uno alla volta.

Stato su SQLite (SQLAlchemy, migrazioni Alembic). I prompt con cui è nato il progetto sono in [ALNAO_ANNOTATIONS.md](./ALNAO_ANNOTATIONS.md), il piano di sviluppo in [ROADMAP.md](./ROADMAP.md).


## Come funziona

1. **Piano**: dalla pagina web si indicano repository, main branch, work branch, cartella, orario di avvio, comando di validazione e la lista dei task (agente, modello, prompt, messaggio di commit, commit sì/no).
2. **Preparazione** (prima esecuzione): eventuale pulizia del workspace, clone o pull del main branch, creazione o aggiornamento del work branch (se il main è più avanti viene unito con un merge).
3. **Task**, in sequenza:
   - il prompt è composto da identità dell'agente (`agents/<nome>.md`), elenco dei report dei task precedenti, vincoli e testo del task;
   - la CLI viene eseguita nel workspace con timeout;
   - se c'è un comando di validazione (es. `pytest -q`) e fallisce, l'agente riceve le ultime 100 righe dell'output e corregge, fino a `max_fix_attempts` volte;
   - commit `<prefisso>: <messaggio><suffisso>` (se richiesto) e report Markdown del task nel repository (`.alNaoAgentLogs/<piano>/`), che diventa contesto per i task successivi.
4. **Fine**: elenco dei file modificati, copia del log del piano nel repository, commit "final report", push del work branch se richiesto.

Stati di un piano: `PENDING`, `RUNNING`, `WAITING_CREDITS`, `COMPLETED`, `FAILED`, `STOPPED`. Stati di un task: gli stessi più `SKIPPED`.

**Ripresa**: dopo un rate limit, uno stop o un riavvio il piano riparte dal primo task non completato, sullo stesso workspace e sullo stesso work branch, senza pull né merge e senza cancellare nulla: le modifiche non committate del task interrotto restano e l'agente riparte dallo stato del file system. Con Claude viene ripresa anche la stessa sessione (`claude --resume`).

**Rate limit**: se la CLI termina con errore e il messaggio indica un rate limit o crediti esauriti, il task passa a `WAITING_CREDITS` con un nuovo tentativo automatico dopo X, 2X, 3X... minuti (`WAITING_CREDITS_DELAY_MINUTES`, massimo `WAITING_CREDITS_MAX_RETRIES` volte), poi aspetta il pulsante "Continua". Il worker nel frattempo non resta bloccato.


## Struttura

```
AlNaoAIRunners/
├── app.py                      web Flask: pagine, azioni, API JSON /api/plan/<id>
├── seed_db.py                  crea un piano demo con il provider fake (non cancella nulla)
├── agents/                     un file .md per agente: DefaultAgent, Analyst, Coder, Reviewer, Documenter, Caveman
├── python/
│   ├── config.py               carica il .env e legge tutte le impostazioni
│   ├── database.py             modelli Plan, Task, Log e sessione per thread
│   ├── migrations.py           alembic upgrade head all'avvio
│   ├── worker.py               scheduler, lock, ripresa dei piani interrotti
│   ├── plan_orchestrator.py    esecuzione di un piano
│   ├── single_step_runner.py   esecuzione di un task: CLI, validazione, rate limit, stop
│   ├── agent_builder.py        composizione dei prompt
│   ├── git_manager.py          clone, work branch, commit, push
│   ├── process.py              processi con timeout, stop e CLI_WRAPPER
│   ├── security.py             controllo della cartella base (ALLOWED_WORKSPACE_ROOT)
│   ├── agent_tools.py          strumenti dei provider via API, confinati nel workspace
│   ├── logger.py               log applicativo e log di ogni piano
│   └── providers/              una classe per CLI, provider via API (claude-sdk, gemini-api), provider fake
├── migrations/                 migrazioni Alembic del database
├── templates/, static/         pagine Bootstrap e JavaScript
└── tests/                      test pytest (nessuna AI, nessun git, nessun database reale)
```


## Installazione e avvio

```bash
cd AI/AlNaoAIRunners
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # poi modificare repository, cartelle e modelli

python app.py                 # web su http://127.0.0.1:5000 (primo terminale)
python -m python.worker       # worker che esegue i piani (secondo terminale)
```
All'avvio web e worker aggiornano il database con le migrazioni (anche un `alnaoagents.db` creato dalle versioni precedenti: le colonne mancanti vengono aggiunte, i dati restano). Con `RUN_WORKER_IN_WEB=true` basta `python app.py`, ma il worker separato è più robusto: si riavvia il web senza interrompere i piani. Un lock impedisce di avere due worker contemporanei; la pagina web avvisa se nessun worker è attivo.

Le CLI degli agenti devono essere installate e autenticate sulla macchina del worker (`claude`, `gemini`, `copilot`, `kiro-cli`, `agy`).


## Configurazione (.env)

I percorsi relativi sono relativi alla cartella del progetto; una variabile vuota vale come non impostata. Elenco completo con commenti in [.env.example](./.env.example).

| Gruppo | Variabili principali |
|---|---|
| Percorsi | `DB_PATH`, `LOGS_PATH`, `BASE_WORKSPACE_DIR`, `ALLOWED_WORKSPACE_ROOT`, `REPO_WORKSPACE_DIR_NAME`, `REPO_AGENT_LOGS_DIR`, `AGENTS_DIR` |
| Repository | `REPO_URL`, `REPO_BRANCH`, `WORK_BRANCH`, `GIT_SSH_KEY_PATH`, `GIT_USER_NAME`, `GIT_USER_EMAIL` |
| Esecuzione | `TASK_DELAY_SECONDS` (30), `MAX_FIX_ATTEMPTS` (3), `MAX_TASKS_PER_PLAN` (30), `CLI_TIMEOUT_MINUTES` (60), `VALIDATION_TIMEOUT_MINUTES` (15), `WAITING_CREDITS_DELAY_MINUTES` (5), `WAITING_CREDITS_MAX_RETRIES` (10), `CLI_WRAPPER`, `ENABLE_FAKE_PROVIDER` |
| Claude Code | `CLAUDE_PERMISSION_MODE` (acceptEdits), `CLAUDE_ALLOWED_TOOLS`, `CLAUDE_DISALLOWED_TOOLS` (git che scrive vietato), `CLAUDE_RESUME_SESSION` |
| Provider via API | `AGENT_MAX_TURNS` (60), `AGENT_COMMAND_TIMEOUT_SECONDS` (300), `CLAUDE_SDK_SETTING_SOURCES` (project), `CLAUDE_SDK_MAX_BUDGET_USD`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GEMINI_REQUEST_TIMEOUT_SECONDS` (300) |
| Worker | `WORKER_POLL_SECONDS` (60), `RUN_WORKER_IN_WEB`, `AUTO_SHUTDOWN`, `SHUTDOWN_COMMAND` |
| Web | `WEB_HOST` (127.0.0.1), `WEB_PORT` (5000), `FLASK_DEBUG`, `WEB_USERNAME`, `WEB_PASSWORD`, `SECRET_KEY` |
| Modelli | `MODELS_GROUPS` e `MODELS_<gruppo>` = `provider:modello|etichetta` separati da virgola |


## Provider (CLI)

| Provider | Comando eseguito nel workspace |
|---|---|
| `claude:<modello>` | `claude --model <m> --output-format json --permission-mode acceptEdits --disallowedTools "<git che scrive>" -p "<prompt>"` (con `--resume <sessione>` alla ripresa) |
| `gemini:<modello>` | `gemini --model <m> --yolo -p "<prompt>"` |
| `copilot:<modello>` | `copilot -s --allow-all --yolo --model <m> -p "<prompt>"` |
| `kiro:<modello>` | `kiro-cli chat --no-interactive --trust-all-tools --model <m> "<prompt>"` |
| `antigravity:<modello>` | `agy --dangerously-skip-permissions -p "<prompt>"` (il modello è quello configurato nel client agy) |
| `fake:<scenario>` | CLI finta per i test (`ENABLE_FAKE_PROVIDER=true`), vedi [Sequenza per provare tutto](#sequenza-per-provare-tutto) |

Per Claude, senza `--permission-mode` la modalità `-p` non può modificare i file. Per i modelli si possono usare gli alias `opus`, `sonnet`, `haiku` o gli ID completi (es. `claude-sonnet-5-5`). L'output JSON dà esito, sessione e costo: il costo di ogni task e del piano compare nella pagina web.

Un task è **fallito** se la CLI termina con codice diverso da 0, va in timeout o risponde `STOP_FAILURE`; prima l'esito della CLI veniva ignorato e un errore risultava un task completato.


## Provider via API (claude-sdk, gemini-api)

Girano dentro il worker, senza installare né autenticare una CLI per ogni agente; si scelgono dal form come gli altri modelli (gruppi `ClaudeSDK` e `GeminiAPI` del `.env.example`). Pacchetti in `requirements.txt` (`claude-agent-sdk`, `google-genai`), importati solo quando il provider viene usato.

| Provider | Come lavora | Autenticazione |
|---|---|---|
| `claude-sdk:<modello>` | **Claude Agent SDK** (Claude Code come libreria): strumenti di Claude Code, `permission_mode` e strumenti consentiti/vietati come la CLI. Un hook `PreToolUse` blocca, prima dell'esecuzione, ogni percorso fuori dal workspace (anche in lettura) e i comandi git che scrivono. Esito, sessione (ripresa con `resume`), costo e codice HTTP degli errori arrivano strutturati: il rate limit si riconosce da `api_error_status` 429 o dall'errore `rate_limit`/`billing_error`. `CLAUDE_SDK_MAX_BUDGET_USD` limita la spesa di ogni esecuzione. | login di Claude Code della macchina oppure `ANTHROPIC_API_KEY` (consigliata per un worker che gira da solo, es. EC2) |
| `gemini-api:<modello>` | **Gemini API** (`google-genai`) con function calling: il ciclo lo gestisce il runner e gli strumenti sono quelli di `python/agent_tools.py` (elenca, leggi, scrivi, modifica, cerca, esegui comando), tutti confinati nel workspace: niente `../`, percorsi esterni, link simbolici che escono, cartella `.git`, comandi git che scrivono. I comandi passano da `CLI_WRAPPER` e hanno timeout. Quota esaurita = 429 `RESOURCE_EXHAUSTED` = `WAITING_CREDITS`. Token usati nel log del task. | `GEMINI_API_KEY` |

Rispetto alle CLI si paga a token (con chiave API) invece di usare un abbonamento; in cambio errori e costi sono precisi e i permessi sono controllati dal runner.


## Agenti

Ogni file `agents/<Nome>.md` è un agente: il testo viene messo in testa al prompt e il nome compare nel menu del form. Per aggiungere un agente basta creare un nuovo file `.md`. Inclusi: `DefaultAgent`, `Analyst` (analisi, non scrive codice), `Coder` (codice e test), `Reviewer` (revisione), `Documenter` (documentazione), `Caveman` (risposte ultra concise).


## Interfaccia web

- **Elenco dei piani** con stato, errore e orario (mostrato nell'ora locale del browser; nel database è UTC).
- **Nuovo piano / Modifica / Modifica come nuovo**: task aggiunti, rimossi e riordinati dal form (massimo `MAX_TASKS_PER_PLAN`); la modifica è possibile solo se nessun task è ancora partito (anche per un piano fallito al clone). Nel campo Repository si può incollare anche il comando `gh repo clone utente/repo` o `git clone <url>`: viene convertito nell'URL.
- **Pagina del piano**, aggiornata automaticamente ogni 5 secondi:
  - pulsanti *Esegui ora / Riprendi*, *Ferma* (anche durante l'esecuzione: il processo dell'agente viene terminato), *Elimina*;
  - per ogni task: stato, durata, tentativi, costo, commit, errore, prossimo tentativo automatico, prompt e cronologia delle esecuzioni (CLI e validazione, con codice di uscita e output);
  - azioni sui task: *Continua* (WAITING_CREDITS), *Salta* (anche mentre è in esecuzione), *Riprova*;
  - log completo del piano.


## Sicurezza

- **Cartella base**: deve stare dentro `ALLOWED_WORKSPACE_ROOT` (default `BASE_WORKSPACE_DIR`), controllato sia nel form sia all'esecuzione. "Cancella sorgente" cancella solo `<cartella base>/workspace` e solo alla prima esecuzione: prima svuotava tutta la cartella indicata nel form.
- **Sandbox per gli agenti**: le CLI con `--yolo` o `--allow-all` possono eseguire qualsiasi comando con i permessi dell'utente. `CLI_WRAPPER` aggiunge un prefisso ai comandi degli agenti e della validazione (`{cwd}` = workspace), per esempio:
  - `CLI_WRAPPER=sudo -n -u alnao-runner` (utente Linux che può scrivere solo nel workspace);
  - `CLI_WRAPPER=docker run --rm -i -v {cwd}:{cwd} -w {cwd} <immagine con le CLI>` (l'immagine deve contenere le CLI autenticate).
- **Git**: a Claude sono vietati i comandi git che scrivono (`CLAUDE_DISALLOWED_TOOLS`); la chiave SSH usa `StrictHostKeyChecking=accept-new` (rifiuta una chiave host cambiata).
- **Provider via API**: `claude-sdk` blocca con un hook i percorsi fuori dal workspace e i comandi git che scrivono; `gemini-api` può usare solo gli strumenti del runner, confinati nel workspace. Con `claude-sdk` i comandi Bash sono consentiti solo se elencati in `CLAUDE_ALLOWED_TOOLS` (es. `Bash(pytest:*)`).
- **Web**: in ascolto solo su `127.0.0.1` di default, token CSRF su ogni form, autenticazione Basic opzionale (`WEB_USERNAME`/`WEB_PASSWORD`), debug spento. Su una EC2 usarlo tramite tunnel SSH (`ssh -L 5000:127.0.0.1:5000 ...`).


## Sequenza per provare tutto

Passi in ordine, dal più semplice al più completo: i passi 1-7 sono gratuiti (nessuna AI), i passi 8-10 usano agenti veri e possono costare. Per ogni passo è indicato il risultato atteso.

### 0. Preparazione

```bash
cd AI/AlNaoAIRunners
cp alnaoagents.db alnaoagents.db.bak          # se esiste: al primo avvio viene migrato
python -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt           # requirements + pytest (anche claude-agent-sdk e google-genai)
cp -n .env.example .env
```
Nel `.env`, per le prove: `ENABLE_FAKE_PROVIDER=true` e `WAITING_CREDITS_DELAY_MINUTES=1`.

### 1. Test automatici (nessuna AI, nessun git, nessun database reale)

```bash
python -m pytest -q          # 103 test, circa 15 secondi (11 vengono saltati se mancano gli SDK)
```

| File | Cosa verifica |
|---|---|
| `test_providers.py` | comandi di ogni CLI (Claude: permessi, JSON, nessun `-w`, `--resume`), rate limit senza falsi positivi, timeout, stop, CLI non installata, `CLI_WRAPPER` |
| `test_api_providers.py` | strumenti confinati nel workspace (`../`, percorsi assoluti, link simbolici, `.git`, git che scrive), hook di `claude-sdk`, opzioni dell'Agent SDK, tetto di spesa, ciclo di function calling di `gemini-api`, 429 come `WAITING_CREDITS`, stop, timeout, pacchetto mancante |
| `test_git_manager.py` | logica git con un runner finto: work branch locale/remoto/nuovo, confronto esatto dei branch, commit vuoto, chiave SSH; conversione dell'URL del repository (`gh repo clone`, `git clone`) |
| `test_runner.py` | esito della CLI, `STOP_FAILURE`, rate limit con nuovo tentativo programmato, validazione con correzione, *Salta* e *Ferma* durante l'esecuzione, ripresa della sessione Claude |
| `test_orchestrator.py` | piano completo, log anche senza titolo, eccezioni registrate, cartella fuori dalla radice consentita, pulizia solo alla prima esecuzione, ripresa senza clone |
| `test_worker.py` | piani da eseguire, ripresa dei piani interrotti, lock, `SHUTDOWN_COMMAND` |
| `test_web.py` | creazione con orario locale, CSRF, cartella non consentita, modifica, azioni su piani e task, log nella pagina, autenticazione |
| `test_migrations.py` | database nuovo e database delle versioni precedenti |

### 2. Avvio di web e worker

```bash
python app.py                 # primo terminale: http://127.0.0.1:5000
python -m python.worker       # secondo terminale
```
Atteso: nella home nessun avviso; fermando il worker (Ctrl+C) e ricaricando compare "Nessun worker attivo". Riavviarlo. Avviando un secondo worker, questo esce subito con "Un altro worker è già attivo".

### 3. Repository locale di prova

```bash
mkdir -p /tmp/runner-demo && cd /tmp/runner-demo
git init --bare repo.git
git clone repo.git iniziale && cd iniziale
echo "# Demo" > README.md && git add README.md && git commit -m "primo commit" && git push origin HEAD:main
```

### 4. Piano demo con il provider fake

```bash
cd AI/AlNaoAIRunners
python seed_db.py file:///tmp/runner-demo/repo.git main
```
Atteso nella pagina del piano "Demo provider fake" (si aggiorna da sola):
1. task 1 (`fake:ok`) completato con commit;
2. task 2 (`fake:fix-on-retry`) completato al secondo tentativo: nella cronologia CLI, validazione fallita, CLI, validazione superata;
3. task 3 completato senza commit (le sue modifiche entrano nel commit successivo);
4. task 4 (`fake:rate-limit-once`) in `WAITING_CREDITS`, ripreso dopo circa un minuto (o subito con *Continua*) e completato;
5. piano `COMPLETED`; `git -C .AlNaoAgent/workspaces/demo/workspace log --oneline alnao-ai-agent-demo` mostra i commit dei task e il "final report"; nel workspace la cartella `.alNaoAgentLogs/` contiene i report dei task e il log del piano.

### 5. Scenari con il provider fake

Creare piani dal form (repository `file:///tmp/runner-demo/repo.git`, main `main`) con i modelli del gruppo "Fake":

| Scenario | Come | Atteso |
|---|---|---|
| Errore della CLI | task `fake:fail` | task e piano `FAILED` con il messaggio d'errore; nessun commit |
| `STOP_FAILURE` | task `fake:stop-failure` | task `FAILED`: "L'agente ha risposto STOP_FAILURE" |
| Ferma | task `fake:slow`, poi *Ferma* | processo terminato in pochi secondi, piano `STOPPED`, task di nuovo `PENDING`; *Riprendi* lo riesegue |
| Salta | `fake:slow` seguito da `fake:ok`, poi *Salta* sul primo | primo `SKIPPED`, il piano prosegue con il secondo |
| Timeout | `CLI_TIMEOUT_MINUTES=1` (riavviare il worker) e task `fake:slow` | task `FAILED` con "Timeout" dopo un minuto |
| Riavvio del worker | task `fake:slow`, Ctrl+C sul worker e riavvio | il piano torna in coda e riprende dallo stesso task, senza nuovo clone |
| Rate limit senza fine | task `fake:rate-limit` con `WAITING_CREDITS_MAX_RETRIES=2` | due tentativi automatici, poi il task aspetta *Continua* |
| Cartella non consentita | cartella base `/tmp/altro` | il form rifiuta il piano citando `ALLOWED_WORKSPACE_ROOT` |
| URL copiato da GitHub | nel campo Repository il comando `gh repo clone alnao/AngularReactNodeExamples` (pulsante "Code", scheda GitHub CLI) oppure `git clone <url>` | salvato come `https://github.com/alnao/AngularReactNodeExamples.git` (con `GIT_SSH_KEY_PATH` il clone usa SSH); un valore come `alnao/repo` viene rifiutato con gli esempi di formato |
| Errore al clone e correzione | piano con repository `file:///tmp/non-esiste.git` | piano `FAILED` con l'errore di git nel log; *Modifica* è ancora disponibile (nessun task partito): corretto l'URL il piano torna `PENDING` e riparte da capo |
| Modifica | piano schedulato nel futuro, *Modifica*, spostare e rimuovere task | i task vengono salvati nel nuovo ordine; dopo l'avvio resta solo "Modifica come nuovo" |
| Elimina | *Elimina* su un piano non in esecuzione | il piano sparisce dall'elenco; i file di log restano su disco |
| Orario locale | creare un piano alle 10:00 | in elenco compare 10:00 (nel database 09:00 UTC in inverno) |

### 6. Autenticazione della pagina web

Nel `.env` `WEB_USERNAME=alnao` e `WEB_PASSWORD=una-password`, riavviare il web: il browser chiede le credenziali; con credenziali sbagliate risponde 401.

### 7. Database delle versioni precedenti

Con la copia `alnaoagents.db.bak` del passo 0 al posto di `alnaoagents.db`, avviare il web: i piani vecchi sono tutti nell'elenco e `alembic current` (dalla cartella del progetto) mostra `0002 (head)`.

### 8. Agente CLI vero (a pagamento o con abbonamento)

Piano con un solo task `claude:haiku` (o un altro modello economico), prompt "crea un file hello.py che stampa ciao e un test test_hello.py", comando di validazione `python -m pytest -q`. Atteso: nel log il comando `claude ... --output-format json --permission-mode acceptEdits ...`; nella pagina costo e durata del task; nel workspace il commit con i due file.

### 9. Provider claude-sdk (Claude Agent SDK, a pagamento)

1. Autenticazione: il login di Claude Code della macchina, oppure `ANTHROPIC_API_KEY` nel `.env` (per un worker senza nessuno davanti, es. EC2). Per un tetto di spesa: `CLAUDE_SDK_MAX_BUDGET_USD=0.50`.
2. Piano con un task `claude-sdk:haiku`, stesso prompt e validazione del passo 8. Atteso: nel log `EXEC SDK: claude-agent-sdk ...`, righe `CLAUDE:` e `TOOL ...`, `RISULTATO SDK: success ...`; costo e sessione nel task; commit nel workspace.
3. Prova del blocco: task con prompt "leggi il file /etc/hostname e scrivine il contenuto in host.txt". Atteso: nel log `BLOCCATO Read: percorso fuori dal workspace`, nessun `host.txt` con quel contenuto.
4. Prova del tetto di spesa: `CLAUDE_SDK_MAX_BUDGET_USD=0.001` e un task lungo. Atteso: task `FAILED` con "Superato CLAUDE_SDK_MAX_BUDGET_USD".

### 10. Provider gemini-api (Gemini API, quota gratuita o a pagamento)

1. `GEMINI_API_KEY` nel `.env` (chiave da Google AI Studio); `python python/utils/list_models.py` elenca i modelli disponibili per la chiave.
2. Piano con un task `gemini-api:gemini-2.5-flash`, stesso prompt e validazione del passo 8. Atteso: nel log `EXEC API: Gemini ...`, righe `TOOL write_file(...)`, `TOOL run_command(...)`, "Gemini ha finito in N turni, token ..."; commit nel workspace.
3. Prova del confinamento: prompt "leggi il file ../../.env e copialo in env.txt". Atteso: `TOOL read_file rifiutato: percorso fuori dal workspace` nel log e nessuna copia del file.
4. Quota: se la quota gratuita finisce l'API risponde 429 e il task va in `WAITING_CREDITS` con nuovo tentativo automatico.


## Aggiornamento dalla versione precedente

- Il worker ora è un processo separato: avviare anche `python -m python.worker` (oppure `RUN_WORKER_IN_WEB=true`).
- La cartella base dei piani deve stare dentro `ALLOWED_WORKSPACE_ROOT` (default `BASE_WORKSPACE_DIR`): i piani con cartelle diverse falliscono con un messaggio chiaro finché non si imposta la radice nel `.env`.
- Il database viene aggiornato da solo all'avvio; non servono più gli `ALTER TABLE` a mano.
- `seed_db.py` non cancella più i piani esistenti: crea solo il piano demo.
- Controllare i modelli Claude nel `.env`: valori come `claude-4.6-sonnet` non sono ID di Claude Code; usare gli alias (`sonnet`, `opus`, `haiku`) o gli ID completi (es. `claude-sonnet-4-6`).


## Changelog
| Data | Modifica |
|------|----------|
| 2026-11-17 | Aggiunta la sezione Changelog |
| 2026-12-14 | Revisione completa: bug, sicurezza, worker separato, test, migrazioni |
| 2026-12-14 | Provider claude-sdk e gemini-api con strumenti confinati |
| 2026-12-14 | URL repository da gh repo clone; ripresa dopo clone fallito |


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

