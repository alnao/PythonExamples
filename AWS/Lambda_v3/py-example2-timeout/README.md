# Aws Lambda example2-timeout

Questo esempio illustra come realizzare una funzione AWS Lambda in Python utilizzando il Serverless Framework versione 3.

> **Serverless Framework v3 deprecato: con la versione attuale (v4) questo esempio non funziona.**
> L'esempio usa il Serverless Framework v3 (`frameworkVersion: '3'`), che non è più mantenuto e non riceve aggiornamenti di sicurezza.
> Con la v4, quella installata da `npm install -g serverless`, ogni comando (`sls deploy`, `sls invoke`, `sls logs`, `sls remove`) fallisce con l'errore `No version found for 3`.
> Per usarlo serve la v3: `npx serverless@3 <comando>` oppure `npm install -g serverless@3` (dettagli nel [README degli esempi Lambda](../README.md)).

- Creazione con comando e template https://www.serverless.com/framework/docs/providers/aws/cli-reference/create
  ```
  $ sls create --template aws-python3 --path py-example2-timeout
  ```
- Il `serverless.yml` usa `frameworkVersion: '3'`, quindi installare la versione 3 del pacchetto
  ```
  npm install -g serverless@3
  ```
- Modifica del file `handler.py` con il codice della lambda (dorme 5 secondi, usa il `logging`)
  > Prestare attenzione che i tab non devono esserci ma devono essere 4 spazi.
  ```
  import logging
  import time

  logger = logging.getLogger()
  logger.setLevel(logging.INFO)

  SECONDI_DI_ATTESA = 5

  def hello(event, context):
      logger.info("sto per dormire per %s secondi", SECONDI_DI_ATTESA)
      time.sleep(SECONDI_DI_ATTESA)
      logger.info("ho dormito %s secondi", SECONDI_DI_ATTESA)
      return "Dormito nel py-example2-timeout per %s secondi" % SECONDI_DI_ATTESA
  ```
- Modifica al file `serverless.yml`  per gestire diversi timout : crea due lambda con lo stesso codice ma con timeout diversi
  ```
  provider:
    name: aws
    runtime: python3.12
    profile: default
    region: eu-central-1

  functions:
    hello-short-timeout:
      handler: handler.hello
      memorySize: 256
      timeout: 3
    hello-long-timeout:
      handler: handler.hello
      memorySize: 128
      timeout: 6
  ```
- Eseguire il deploy la prima volta con i comandi
  ```
  $ cd py-example2-timeout/
  $ sls deploy
  ```
- Le risorse create sono disponibili su *CloudFormation*:
  | Risorsa                        | Nome                                                        | Tipo AWS                |
  |---------------------------------|-------------------------------------------------------------|-------------------------|
  | HelloDashlongDashtimeoutLambdaFunction | py-example2-timeout-dev-hello-long-timeout  | AWS::Lambda::Function |
  | HelloDashlongDashtimeoutLogGroup | /aws/lambda/py-example2-timeout-dev-hello-long-timeout  | AWS::Logs::LogGroup |
  | HelloDashshortDashtimeoutLambdaFunction | py-example2-timeout-dev-hello-short-timeout  | AWS::Lambda::Function |
  | HelloDashshortDashtimeoutLogGroup | /aws/lambda/py-example2-timeout-dev-hello-short-timeout  | AWS::Logs::LogGroup |
  | IamRoleLambdaExecution | py-example2-timeout-dev-eu-central-1-lambdaRole | AWS::IAM::Role |
  | ServerlessDeploymentBucket | py-example2-timeout-dev-serverlessdeploymentbucket-hwslz9j94zci  | AWS::S3::Bucket |
  | ServerlessDeploymentBucketPolicy | py-example2-timeout-dev-serverlessdeploymentbucket-hwslz9j94zci | AWS::S3::BucketPolicy |
- Deploy successivi del solo codice della funzione specifica con il comando
  ```
  $ sls deploy function -f hello-short-timeout
  ```
  - il secondo è più veloce perchè deploya solo la funzione specifica.
  - Esito del deploy indica tutte le info

- Versione *short* che genera timeout (la funzione dorme 5 secondi, il timeout è 3)
  ```
  $ sls invoke -f hello-short-timeout -l
  ```
  con risposa
  ```
  {
    "errorType": "Sandbox.Timedout",
    "errorMessage": "RequestId: 9a5ede42-d2aa-4359-bad1-684a11df2fce Error: Task timed out after 3.00 seconds"
  }
  ```
- Versione *long* che non genera timeout
  ```
  $ sls invoke -f hello-long-timeout -l --region eu-central-1
  ```
  e la risposta visualizzata dovrebbe essere del tipo
  ```
  START
  sto per dormire per 5 secondi
  ho dormito 5 secondi
  END Duration: 5006.82 ms (init: 81.02 ms) Memory Used: 31 MB
  ```

- Gestione dei log da AWS lambda dentro il Pannello di controllo nelle chiamate ed esecuzioni e su monitoraggio si vedono i log in CloudWatch Logs InsightsInfo oppure da riga di comando con
  ```
  $ sls logs -f <nome> --startTime 5h
  ```
  per vedere le ultime 5 ore oppure in tail con il comando
  ```
  $ sls logs -f <nome> -t 
  ```
- Per rimuovere tutto basta lanciare il comando da dentro la cartella della lambda
  ```
  $ sls remove
  ```
  questo comando rimuove la lambda, i bucket s3, i log e le dipendenze


## Changelog
| Data | Modifica |
|------|----------|
| 2026-11-17 | Aggiunta la sezione Changelog |
| 2026-12-14 | Revisione: python3.12, logging, rinomina short, memoria 256 |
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

