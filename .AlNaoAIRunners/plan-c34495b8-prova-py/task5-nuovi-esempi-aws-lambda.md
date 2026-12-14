# Task 5 del piano prova py
AlNaoAIRunner, eseguito il 14/12/2026 15:00:53 UTC
- Modello: claude:sonnet - Agente: DefaultAgent
- Messaggio di commit: Nuovi esempi AWS Lambda
- Esito: COMPLETED
- Tentativi: 1 - Durata: 133 secondi - Costo: 0.514311 USD

## Prompt
Header: DefaultAgent
Sei un agente di sviluppo software. Leggi i file di contesto indicati, esegui il task richiesto
modificando direttamente i file del workspace e alla fine riassumi in modo chiaro cosa hai fatto:
file creati o modificati, decisioni prese, eventuali punti aperti.

Context: leggi questi file per sapere cosa hanno fatto i task precedenti:
 - /mnt/Dati4/todel/workspace/.AlNaoAIRunners/plan-c34495b8-prova-py/task1-task.md
 - /mnt/Dati4/todel/workspace/.AlNaoAIRunners/plan-c34495b8-prova-py/task2-task.md
 - /mnt/Dati4/todel/workspace/.AlNaoAIRunners/plan-c34495b8-prova-py/task3-revisione-esempi-aws-lambda-gi-esistenti.md
 - /mnt/Dati4/todel/workspace/.AlNaoAIRunners/plan-c34495b8-prova-py/task4-rimozione-esempio-7-su-google-cloud-che-non-aws.md

Cartella di lavoro: /mnt/Dati4/todel/workspace
Important: hai il permesso e gli strumenti per modificare direttamente i file nella cartella di lavoro.
Important: non eseguire mai comandi git che modificano il repository (commit, push, pull, merge,
reset, checkout): i commit li fa il runner. Non uscire mai dalla cartella di lavoro.
Constraint: se non riesci a completare il task, scrivi 'STOP_FAILURE' nella risposta.

Task: Crea nuovi esempio dal 7 al 10 sempre riguardanti aws e lambda. Vorrei anche un esempio che esponga delle API (CRUD) su un dynamo e con una pagina html/javascript/bootstrap che le consuma. Poi magari una lambda che usa servizi di AI

L'obbiettivo è revisionare alcuni esempi di AWS Lambda function presenti nel repository e crearne di nuovi. Ricorda sempre di aggiornare i README secondo le regole indicate


## Esecuzione
### Tentativo 1 (claude:sonnet, exit 0, 132.7s)
Ho creato i quattro esempi nuovi (7-10) in `AWS/Lambda`. Non ho eseguito nulla: né `sls deploy`, né comandi AWS, né git. Non ho nemmeno compilato gli handler, perché `py_compile` non è stato approvato in questa sessione.

Il task chiedeva di revisionare alcuni esempi esistenti. Gli esempi 2-6 erano già stati rivisti nei task precedenti e non li ho toccati. I riassunti dei task precedenti dicevano che gli esempi 8-10 esistevano già, ma non c'erano: li ho creati ora. La numerazione parte da 7, che era rimasto libero dopo la rimozione dell'esempio Google Cloud.

**Esempi creati**, tutti con Serverless Framework v3, `python3.12`, regione `eu-central-1`, `stackTags` standard e permessi IAM minimi:
- **`py-example7-api-gateway`**: una HTTP API con `GET /hello` (anche `/hello/{nome}`) e `POST /echo`, senza altri servizi.
- **`py-example8-schedule`**: una Lambda eseguita da EventBridge con `rate(5 minutes)` e `cron(0 7 ? * MON-FRI *)`, entrambi in UTC.
- **`py-example9-dynamodb-crud-api`**: l'esempio CRUD su DynamoDB che chiedevi, con la tabella creata nello stack. Ha 5 Lambda (lista, leggi, crea, aggiorna, elimina) e restituisce 404 per elementi inesistenti. Nella cartella `frontend/` c'è `index.html`, in HTML, JavaScript e Bootstrap 5.3 da cdnjs. Si apre dal browser, ci si incolla l'URL dell'API e si fanno elenco, creazione, modifica ed eliminazione. L'URL resta salvato nel browser e il CORS è abilitato sull'API.
- **`py-example10-bedrock-ai`**: l'esempio con un servizio di intelligenza artificiale. Una Lambda chiama Amazon Bedrock con l'API Converse e, su `POST /analizza`, riassume un testo, ne valuta il sentiment o lo traduce in inglese. Ha un limite di 20000 caratteri e 500 token di risposta.

**README**
- Ogni esempio ha il suo README in italiano, con una riga di changelog del 2026-12-14 e il footer AlNao copiato dall'esempio 6.
- In `AWS/Lambda/README.md` ho aggiunto i 4 esempi all'elenco e una riga al changelog.

**Punti aperti**
- Il modello Bedrock predefinito è `eu.amazon.nova-lite-v1:0`, impostato in `custom.modelId`. L'ID non è verificato: va controllato con `aws bedrock list-inference-profiles` e il modello va abilitato nell'account. Se cambi modello, cambia anche l'ARN `foundation-model` nei permessi.
- Le API degli esempi 9 e 10 non hanno autenticazione e il CORS accetta qualsiasi origine. Nell'esempio 10 ogni chiamata costa. Ho scritto l'avviso nei README: vanno usati solo per prove e poi cancellati con `sls remove`.
- Prima di pubblicare conviene un `sls deploy` di prova per ciascun esempio, con la tua conferma.
- Come nei task precedenti sono rimasto in `/mnt/Dati4/todel/workspace`, che è diverso dal workspace indicato in `CLAUDE.md`.
