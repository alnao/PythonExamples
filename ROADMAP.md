# Python Repository AlNao Roadmap

## Piano di lavoro approvato

Il piano procede per fasi sequenziali. Le attività AWS non vengono considerate in questa fase, salvo manutenzioni già pianificate e indipendenti.

| Fase | Ambito | Risultato atteso | Stato |
|---|---|---|---|
| 1 | Standard Python | `pyproject.toml`, `uv.lock`, Ruff e pytest come base repository | Completato pilota |
| 2 | FastAPI di riferimento | Esempio moderno con database, migrazioni, API OpenAPI, health check e test | Completato pilota |
| 3 | README | Template comune, stato dei progetti, prerequisiti, comandi, test e changelog | Template e Django completati |
| 4 | Configurazione `.env` | `.env.example` dove mancano secret o configurazione; nessun secret reale versionato | Completato negli esempi prioritari |
| 5 | RAG production-like | TXT/MD/CSV/PDF, persistenza, citazioni e Recall/MRR | Completato pilota |
| 6 | Azure demo offline | Catalogo di risorse con dati sintetici, senza account Azure o chiamate cloud | Completato |
| 7 | Catalogo Docker Compose | Catalogo dei 16 esempi e standard per profili, dipendenze e health check | Completato parzialmente |
| 8 | Robot Framework locale | Ambiente E2E locale con app Flask, Selenium Chrome e runner | Completato pilota |

### Criterio di accettazione

Ogni fase deve avere:
- comandi riproducibili;
- test o verifica automatica;
- configurazione documentata;
- aggiornamento del README interessato;
- riga nel changelog con descrizione breve.

### Regole trasversali

- Python 3.13 come riferimento per i nuovi esempi.
- `uv` per creazione ambiente e lock delle dipendenze.
- `pyproject.toml` e `uv.lock` nei nuovi progetti; `requirements.txt` può essere mantenuto solo come compatibilità esplicita.
- Ruff per lint/formattazione e pytest per i test.
- Nessun percorso personale, modello locale o API key nel sorgere; usare `.env.example` e valori neutri.
- Gli esempi cloud devono poter dichiarare chiaramente se richiedono credenziali e costi reali.

### Django: deprecati e non in manutenzione

> **Deprecazione esplicita:** i quattro progetti in [`Django/`](./Django/) sono esempi vecchi. Non verranno aggiornati, modernizzati o mantenuti nel piano di lavoro. Restano disponibili come materiale storico e non costituiscono il riferimento per nuove implementazioni.

Ogni README che li riguarda deve indicare lo stato deprecato e rimandare alle nuove demo FastAPI/Docker. I progetti Django non avranno priorità nelle fasi successive.

- urgenti secondo copilot
    - Matrice dei progetti, con stato, Python, Docker, porta e test.
    - Standardizzare setup e dipendenze
        - Preferire pyproject.toml e lockfile.
        - Unified tooling con uv, Ruff e pytest.
        - Molti percorsi, porte e configurazioni sono hardcoded.
    - Esempio FastAPI moderno: autenticazione, OpenAPI, database, migration e test.

    - Aumentare i test Solo pochi progetti, come Pytest, Django e alcune demo Docker, hanno test rilevanti. Mockare API esterne, database e servizi AI.
    - Uniformare i README: Mancano spesso prerequisiti, comandi, stato e output atteso. Applicare uno schema unico con setup, test, stato e changelog. Segnalare chiaramente progetti incompleti o obsoleti.
    - Rendere tutto configurabile: Sostituire percorsi personali e secret di esempio con .env.example. Validare configurazioni mancionali all’avvio. Introdurre modalità demo offline con dati sintetici.

    - RAG production-like: multi-formato, persistenza, citazioni e valutazione retrieval.



# RoadMap vecchia versione 2026
- Awwotazioni
    - progetto con pyproject.toml e uv: pacchetto installabile, entry point, ruff per lint e formattazione, mypy per i tipi, pre-commit. Serve da modello per tutti i progetti futuri.
    - Django nuovo per awwotazioni
    - game Platformer
- AI
    - **AlNaoAIRunners**
        - gestione limit copilot
        - gemini e google cloud
        - kiro cli https://kiro.dev/docs/cli/authentication/
        
        - migliorare l'interfaccia grafica
        
    - **BuildLargeLanguageModel**: studio e analisi del famoso libro [Build a Large Language Model](https://github.com/rasbt/LLMs-from-scratch/tree/main)
        - Video [Build an LLM from Scratch 5: Pretraining on Unlabeled Data](https://www.youtube.com/watch?v=Zar2TJv-sE0)
            - interrotto a 1:34:00
    - **GraphRAG**: nuovi esempi liberamente ispirati ai contenuti di [ALucek Adam Łucek](https://github.com/ALucek/GraphRAG-Breakdown)
        - [Video](https://www.youtube.com/watch?v=6vG_amAshTk&list=PL31XFvSmiPKEMco1JXKtIBttlAOOxE8aO&index=3)
            - interrotto a 8:09
    - **Copilot**
        - see [copilot-sdk](https://github.com/github/copilot-sdk/blob/main/cookbook/python/README.md)
        - see [awesome-copilot](https://github.com/github/awesome-copilot/blob/main/instructions/copilot-sdk-python.instructions.md)
    - **open-interpreter**: *coming soon* ( [how to use ollama with open-interpreter](https://github.com/ollama/ollama/issues/838) &  [MikeBirdTech](https://github.com/MikeBirdTech/open-interpreter) )
    - **RAG**: vedere l'esempio già creato e migiorarlo con il salvaggio della memoria vettoriale e integrazione con J-Annotazioni!

    - miglioare l'esempio presente nella cartella `FromOthersSites/BuildRAG` come indicato nel readme dedicato
- AWS
    - evoluzione dell'esempio **AWS Bedrock**
    - evoluzioni degli esempi Polly per integrarsi con **paths.games** 
    - revisione degli esempi ed evoluzioni dei manager del cloud
- Azure
    - creazione di esempi con la libreria Azure-Sdk
    - evoluzioni dei manager del cloud
- DataScientist
    - nuovi esempi della libreria spark
- Docker
    - 
    - nuovi esempi di applicazioni docker sviluppate in python
    - esempio con una CRD che crea un disco EBS su AWS oppure BlockStorage in Azure!
- FromOtherSites
    - pyglet (game), visual python (blender video), turtle, pyqt (piattaforma grafica)
    - See Dungeon Game https://github.com/BlakeDalmas/Python examples (arcade.academy/)
    - Simple Platformer https://api.arcade.academy/en/latest/examples/platform_tutorial/index.html
    - Simple game https://api.arcade.academy/en/latest/sample_games.html
    - Procedural caves https://api.arcade.academy/en/stable/examples/procedural_caves_bsp.html 
  
- RobotFramework
    - new example to test [PathsGames](https://pathsgames.com) engine



## Completed 2026
- ✅ 17/11 AWS [CDK](./AWS/CDK/) nomi uniformi in tutti gli esempi: stack `aws-py-cdkXX` e risorse `aws-py-cdkXX-<servizio>` uguali al tag `Name` (bucket con l'account, ruoli IAM con la region), anche le risorse create da CDK, con un test su ogni progetto
- ✅ 17/11 AWS [CDK](./AWS/CDK/) revisione di tutti gli esempi: [01](./AWS/CDK/cdk01bucketS3/README.md)-[10](./AWS/CDK/cdk10lambdaAuth/README.md), [13](./AWS/CDK/cdk13glueJob/README.md), [15](./AWS/CDK/cdk15sqs/README.md), [16](./AWS/CDK/cdk16sns/README.md), [18](./AWS/CDK/cdk18efs/README.md) e [20](./AWS/CDK/cdk20autoScaling/README.md) riscritti nello stile dei progetti recenti (tag standard anche su schede di rete e dischi, runtime Python 3.13, test veri), [12 Lambda Application S3 Utils](./AWS/CDK/cdk12lambdaApplicationS3Utils/README.md) completato dall'Esempio12 CloudFormation, README e test del [14](./AWS/CDK/cdk14glueCrawlerRDS/README.md); sezione Changelog in tutti i README
- ✅ 10/11 AWS [CDK](./AWS/CDK/) esempi da 21 a 31 ispirati agli esempi CloudFormation: [21 AutoScaling WordPress](./AWS/CDK/cdk21autoScalingWordpress/README.md), [22 CloudWatch alarm](./AWS/CDK/cdk22cloudWatchAlarm/README.md), [23 ECR](./AWS/CDK/cdk23ecr/README.md), [24 ECS](./AWS/CDK/cdk24ecs/README.md), [25 VPC endpoint](./AWS/CDK/cdk25vpcEndpoint/README.md), [26 blockchain Lambda](./AWS/CDK/cdk26blockchainLambda/README.md), [27 EKS](./AWS/CDK/cdk27eks/README.md), [28 CodePipeline CI/CD](./AWS/CDK/cdk28codePipelineCICD/README.md), [29 GraphQL](./AWS/CDK/cdk29GraphQL/README.md), [30 WebSocket](./AWS/CDK/cdk30WebSocket/README.md), [31 Elastic Beanstalk](./AWS/CDK/cdk31ElasticBeanstalk/README.md)
- ✅ 09/11 Simple [Pytest](./Simple/Pytest/README.md) con test di conto4 ed expense_manager
- ✅ 09/11 Simple [GuiTextual](./Simple/GuiTextual/README.md) gestore spese con Textual
- ✅ 09/11 DataScientist [Polars](./DataScientist/Polars/README.md) e [DuckDB](./DataScientist/DuckDB/README.md)
- ✅ 09/11 Docker [16 SQLAlchemyPostgres](./Docker/16SQLAlchemyPostgres/README.md) con Alembic e PostgreSQL
- ✅ 06/03 AI/Copilot [simple prompt](./AI/Copilot/Esempio01_SimplePrompt/README.md)
- ✅ 02/03 AI/BuildLLM [first examples from chapter 5](./AI/BuildLargeLanguageModel/ch5_file2_generator_inconsistency.py)
- ✅ 23/02 AI/LLama && [LiteLLM](./AI/litellm/litellm_base/README.md)
- ✅ 11/01 Example [ISS Live position](./FromOthersSites/ISSLivePosition/iss-live-position_v2.py)



# AlNao.it
Tutti i codici sorgente e le informazioni presenti in questo repository sono frutto di un attento e paziente lavoro di sviluppo da parte di Alberto Nao, che si è impegnato a verificarne la correttezza nella misura massima possibile. Qualora parte del codice o dei contenuti sia stato tratto da fonti esterne, la relativa provenienza viene sempre citata, nel rispetto della trasparenza e della proprietà intellettuale. 


Alcuni contenuti e porzioni di codice presenti in questo repository sono stati realizzati anche grazie al supporto di strumenti di intelligenza artificiale, il cui contributo ha permesso di arricchire e velocizzare la produzione del materiale. Ogni informazione e frammento di codice è stato comunque attentamente verificato e validato, con l’obiettivo di garantire la massima qualità e affidabilità dei contenuti offerti. 


Per ulteriori dettagli, approfondimenti o richieste di chiarimento, si invita a consultare il sito [alnao.it](https://www.alnao.it/).


## License
Public projects 
<a href="https://it.wikipedia.org/wiki/GNU_General_Public_License"  valign="middle"><img src="https://img.shields.io/badge/License-GNU-blue" style="height:22px;"  valign="middle"></a> 
*Free Software!*

E' garantito il permesso di copiare, distribuire e/o modificare questo documento in base ai termini della GNU Free Documentation License, Versione 1.2 o ogni versione successiva pubblicata dalla Free Software Foundation. Permission is granted to copy, distribute and/or modify this document under the terms of the GNU Free Documentation License, Version 1.2 or any later version published by the Free Software Foundation.
