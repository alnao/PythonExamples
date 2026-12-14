# Python Examples ✨

<p align="center">
  <img src="https://img.shields.io/badge/Python-3766AB?logo=Python&logoColor=white" height=32/>
  <img src="https://img.shields.io/badge/Pandas-2496ED?logo=pandas&logoColor=white" height=32/>
  <img src="https://img.shields.io/badge/RobotFramework-3766AB?logo=RobotFramework&logoColor=white" height=32/>
  <br />
  <img src="https://img.shields.io/badge/AWS-FF9900?logo=AmazonAWS&logoColor=white"  height=32/>
  <img src="https://img.shields.io/badge/Azure-0078D4?logo=microsoftazure&logoColor=white" height=32/>        
  <img src="https://img.shields.io/badge/Docker-2496ED?logo=Docker&logoColor=white" height=32/>
  <img src="https://img.shields.io/badge/kubernetes-326CE5?logo=kubernetes&logoColor=white" height=32/>
  <br />
  <img src="https://img.shields.io/badge/ollama-522CA5?logo=ollama&logoColor=white" height=32/>
  <img src="https://img.shields.io/badge/Copilot-gray?logo=githubcopilot&logoColor=white" height=32/>
</p>


Benvenuti nella collezione di esempi Python by [AlNao](https://www.alnao.it)!


Attività in corso e le prossime evoluzioni sono descritte nel file [ROADMAP](./ROADMAP.md)


# Examples

| Section | Name | Description |
|-----|----|----|
| AI | [`📁`](./AI/AlNaoAIRunners/) AlNaoAIRunners | Esecuzione di piani di sviluppo con agenti AI a riga di comando (Claude Code, Gemini, Copilot, Kiro, Antigravity) o via API (Claude Agent SDK, Gemini API): clone, task in sequenza con validazione e correzione automatica, commit e push; web Flask, worker separato, ripresa dopo rate limit, test con provider finto <br /> - vedere [README](./AI/AlNaoAIRunners/README.md) specifico che descrive come è stato realizzato e come testarlo |
| AI | [`📁`](./AI/BuildLargeLanguageModel/) LLM | Esempi basati sul libro [Build a Large Language Model by Sebastian Raschka](https://github.com/rasbt/LLMs-from-scratch) <br > - vedere [README](./AI/BuildLargeLanguageModel/README.md) specifico che descrive tutti gli esempi |
| AI | [`📁`](./AI/Copilot/) copilot | Esempi usando la libreria SDK di GitHub Copilot <br/>- [Simple Prompt](./AI/Copilot/Esempio01_SimplePrompt/README.md) semplice chat che invia un prompt ad un modello e visualizza la risposta | 
| AI | [`📁`](./AI/FaceRecognition/) FaceRecognition | Esempio di uso di riconoscimento facciale <br/>- Semplice [applicazione](./AI/FaceRecognition/README.md) per il riconoscimento facciale da un gruppo di immagini | 
| AI | [`📁`](./AI/GraphRAG/README.md) GraphRAG | Esempi basati sulla libreria [GraphRag](https://microsoft.github.io/graphrag/) <br />liberamente ispirati ai contenuti di [ALucek Adam Łucek](https://github.com/ALucek/GraphRAG-Breakdown) e i suoi [Video](https://www.youtube.com/watch?v=6vG_amAshTk&list=PL31XFvSmiPKEMco1JXKtIBttlAOOxE8aO&index=3)
| AI | [`📁`](./AI/litellm/) llama | - **base**: alcuni semplici script che usano la libreria base presi dalla [documentazione ufficiale](https://docs.litellm.ai/docs/providers/github_copilot)<br />- **nano-agent**: un piccolo agente che usa litellm come libreria per interfacciarsi ad un llm <br />- liberamente ispirati al *nano agent* di [ekolivero](https://github.com/ekolivero/nano-agent#) |
| AI | [`📁`](./AI/llama/) llama | - **Llama** è una famiglia di modelli LLM (Large Language Models) creati da Meta  (il "cervello") <br/>- **OllamaAI** è un tool/server per eseguire modelli LLM localmente sul tuo computer (il "motore") |
| AI | [`📁`](./AI/OpenAI/) OpenAI | esempio basato sulle api di openAI (*datato e probabilmente non funzionante*) <br />- **open-interpreter**: *coming soon* ( [how to use ollama with open-interpreter](https://github.com/ollama/ollama/issues/838) &  [MikeBirdTech](https://github.com/MikeBirdTech/open-interpreter) )|
| AI | [`📁`](./AI/Pdf_translation/) Translation | progetto per tradurre un PDF dall'inglese all'italiano, è possibile eseguirlo con Llama locale, GitHub Copilot e LibreTranslate <br/>*più o meno funzionante, arriveranno aggiornamenti* |
| AI | [`📁`](./AI/Qwen/) Qwen | esempio basato su qwen e docker, basato sul video [1 Minute MUCH SMARTER Chat Bot](https://www.youtube.com/watch?v=YWUvD6qe56g) |
| AI | [`📁`](./AI/RAG/) RAG | mini-progetto di RAG che importa delle annotazioni, salvandole in un database vettoriale e poi modulo di ricerca, ispirato al video [Come implemento l'AI in Typescript](https://www.youtube.com/watch?v=xDOUTqlnJuY) <br /> in futuro sarà evoluto per integratsi con il sistema [AlNao J-Annotazioni](https://github.com/alnao/JavaSpringBootExample) *coming soon* |
| <img src="https://img.shields.io/badge/AWS-FF9900?logo=AmazonAWS&logoColor=white"  height="32"  /> | [`📁`](./AWS/Bedrock/) Bedrock | un sistema RAG (Retrieval-Augmented Generation) su EC2 con Amazon Bedrock (Converse API), ChromaDB e S3: carica documenti, testi e immagini, li indicizza e risponde alle domande in italiano citando le fonti, con backup dell'indice su S3, chiave API e tabella dei costi |
| <img src="https://img.shields.io/badge/AWS-FF9900?logo=AmazonAWS&logoColor=white"  height="32" /> | [`📁`](./AWS/CDK/) CDK | Esempi per la creazione di risorse tramite la libreria CDK. Gli esempi coprono i principali servizi come bucket S3, Ec2, CloudFront, Lambda, Step function, Api gateway, Dynamo, Lambda authorizer JWT, RDS e Aurora, Glue, SQS, SNS, Elastic IP, EFS, ASG e ALB, un'applicazione serverless di utility sui file S3 (zip, Excel, CSV verso Aurora Serverless con la Data API), poi WordPress su Auto Scaling con RDS ed EFS, allarmi CloudWatch, ECR, ECS su EC2, VPC con endpoint e Client VPN, una blockchain su Lambda, EKS, una pipeline CI/CD con CodePipeline e Fargate, GraphQL con AppSync, un gioco con API Gateway WebSocket, Elastic Beanstalk e i RAG con Bedrock e S3 Vectors.<br/>Per ogni progettino c'è un file README dedicato. <br />Il bootstrap dell'account, con nomi e tag del repository, è in [`AWS/CDK/bootstrap`](./AWS/CDK/bootstrap/).
| <img src="https://img.shields.io/badge/AWS-FF9900?logo=AmazonAWS&logoColor=white"  height="32" /> | [`📁`](./AWS/Glue/) Glue | Semplici esempi creato manualmente che elabora un file csv con una struttura ben definita. <br/> Esempi per importare in database RDS SqlServer il contenuto di un file CSV (funziona anche con file di grandi dimensioni a differenze di una lambda che andrebbe in errore per timeout) |
| <img src="https://img.shields.io/badge/AWS-FF9900?logo=AmazonAWS&logoColor=white"  height="32" /> | [`📁`](./AWS/Lambda/) Lambda | Semplici esempi di funzioni AWS-Lambda scritte in python con, per maggiori dettagli vedere il README nella cartella e il [sito ufficiale di serverless](https://www.serverless.com/) |
| <img src="https://img.shields.io/badge/AWS-FF9900?logo=AmazonAWS&logoColor=white"  height="32" /> | [`📁`](./AWS/Manager/)  Manager | **AlNao AWS Manager**: *Applicazione web* Flask e Bootstrap che riunisce in un'unica interfaccia i tool di Managers: Home con il riepilogo di costi e risorse attive, Cost Explorer, Panoramic, Tag Manager, Manager di 26 servizi AWS, CloudWatch e le risorse gestite da Terraform e CloudFormation, con profilo e region (anche tutte insieme) e conferma di ogni modifica. Vedere il [README](./AWS/Manager/README.md) |
| <img src="https://img.shields.io/badge/AWS-FF9900?logo=AmazonAWS&logoColor=white"  height="32"  /> | [`📁`](./AWS/Polly/) Polly | - Semplice **text to speech**, esempio preso dalla [documentazione ufficiale](https://docs.aws.amazon.com/it_it/polly/latest/dg/examples-python.html) con la voce *Bianca (Famale, Italian)*<br />- esempi per la geneazione di **file audio mp3** da testo con salvataggio su S3 (progetti creati con alnao-ai-runner) |
| <img src="https://img.shields.io/badge/AWS-FF9900?logo=AmazonAWS&logoColor=white"  height="32" /> | [`📁`](./AWS/SDK/) SDK | Diversi esempi che usano la libreria AWS-SDK, per maggiori dettagli vedere il [sito ufficiale](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/quickstart.html). |
| <img src="https://img.shields.io/badge/Azure-0078D4?logo=microsoftazure&logoColor=white"  height="32" /> | [`📁`](./Azure/Managers/) Managers | **PanoramicResources**: semplice *Dashboard* per visualizzare delle risorse di un account Azure |
| <img src="https://img.shields.io/badge/Pandas-2496ED?logo=pandas&logoColor=white"  height="32" /> |  [`📁`](./DataScientist/Pandas/)  | Examples ispired by [khuyentran1401 website](https://khuyentran1401.github.io/Efficient_Python_tricks_and_tools_for_data_scientists/README.html) |
| <img src="https://img.shields.io/badge/Spark-2496ED?logo=sparkar&logoColor=white"  height="32" /> | [`📁`](./DataScientist/Spark/)  | Progetti ispirati al corso [udemy.com/course/apache-spark](https://www.udemy.com/course/apache-spark-programming-in-python-for-beginners). Per maggiori dettagli, vedere il file README all'interno della cartella. |
| <img src="https://img.shields.io/badge/Polars-CD792C?logo=polars&logoColor=white"  height="32" /> | [`📁`](./DataScientist/Polars/)  | Esempi di **Polars**: espressioni, esecuzione lazy con piano ottimizzato, join, funzioni finestra, pivot, serie temporali e confronto dei tempi con Pandas sulle stesse elaborazioni |
| <img src="https://img.shields.io/badge/DuckDB-FFF000?logo=duckdb&logoColor=black"  height="32" /> | [`📁`](./DataScientist/DuckDB/)  | Esempi di **DuckDB**: SQL analitico direttamente su file CSV e Parquet e sui DataFrame Pandas e Polars, database su file con transazioni, funzioni finestra, `PIVOT`, `QUALIFY` e confronto dei tempi con Pandas e Polars |
| <img src="https://img.shields.io/badge/Django-blue?logo=django&logoColor=white"  height="32" /> | [`📁`](./Django/)  | **DEPRECATI — NON IN MANUTENZIONE**: quattro esempi Django storici. Consultare [`Django/README.md`](./Django/README.md). Non usare come riferimento per nuovi sviluppi. |
| <img src="https://img.shields.io/badge/Docker-2496ED?logo=Docker&logoColor=white"  height="32" /> | [`📁`](./Docker/) | - 01 **simple Pandas**: see [run a python code on aws batch](https://medium.com/codex/run-a-python-code-on-aws-batch-part-1-creation-of-python-script-and-docker-container-1b01dc89eaed) <br/>- 02 **Flask Login**: [esempio di docker](https://www.youtube.com/watch?v=ud_nq9lapF4) con dentro una piccola applicazione web creata con Flask e db (sqlite) <br/>- 03 **Api Persone NODB**: applicazione per l'esposizione di API, non prevista persistenza *al riavvio si perde tutto* <br />- 04 **Flask login Ldap**: piccola applicazione Flask con la gestione delle credenziali tramite un server AD e protocollo LDAP <br />- 05 **Flask login Saml2-SSO**: piccola applicazione Flask con la gestione delle credenziali tramite un server AD e protocollo Saml2-SSO |
| <img src="https://img.shields.io/badge/Docker-2496ED?logo=Docker&logoColor=white"  height="32" /> |  [`📁`](./Docker/) | - 06 **TraslatorSubtitle**: applicazione per tradurre file subtitle in formato srt, see [video](https://www.youtube.com/watch?v=-l7YocEQtA0) <br/>- 07 **DockerCompose API**: applicazione con api-rest che legge e scrive dati su un database (con docker-compose) <br />- 08 **Crud MySql Minikubernetes**: infrastruttura CRUD creata con Kubernetes *funzionante* su Minikube <br/>- 09 **AWS Dynamo**: CRUD con Dynamo con fast-api con un piccolo frontend per visualizzare i dati <br/>- 10 **Robot Framework**: test-unit con RobotFramework di una infrastruttura con DynamoDb, Kafka, consumer e un frontend |
| <img src="https://img.shields.io/badge/Docker-2496ED?logo=Docker&logoColor=white"  height="32" />  <img src="https://img.shields.io/badge/kubernetes-326CE5?logo=kubernetes&logoColor=white"  height="32" /> |  [`📁`](./Docker/) | - 11 **llamaAIRaspberry3**: immagine per eseguire una IA con motore **Llama** in un docker, può essere eseguita su PC *o su Rasbperry 3b* <br />- 12 **KubernetesScaling**: eseguire lo scaling con kubernetes utilizzando la funzionalità **Horizontal Pod Autoscalers** di K8S <br />- 13 **FastAPIAuthJWT**: esempio minimale di autenticazione JWT con FastAPI senza database con librerie Bcrypt e Jose <br/>- 14 **CeleryWorkkersRedis**: esempio di architettura "web + worker + broker" con Flask, Celery e Redis in Docker Compose <br/>- 15 **StreamProcessingKafka**: esempio di stream processing con Kafka in Docker Compose con producer e consumer asincroni <br/>- 16 **SQLAlchemyPostgres**: API REST di una biblioteca con FastAPI, SQLAlchemy 2.0, migrazioni Alembic e PostgreSQL in Docker Compose, con test pytest su SQLite o PostgreSQL |
| FronOtherSites |  [`📁`](./FromOthersSites/) | - **Blockchain**: esempi di implementazione dell'algoritmo "proof of work" single and multiple node<br/>- **BuildRAD**: [Built a Complex RAG App Using Warp, the Agentic Development Environment by Python Simplified](https://www.youtube.com/watch?v=bPNmmDPyGzk) <br />- **FaceDetector**: [Code with me using Python and AI to build a face detection app by Tiff In Tech](https://www.youtube.com/watch?v=i3sLv1sus0I) <br />- **FastApi**: [A Close Look at a FastAPI Example Application by realpython.com](https://realpython.com/fastapi-python-web-apis/) <br />- **FlaskGeolocalNotes**: [Python e programmazione web: Flask + Sqlite webapp by Prof. Andrea Pollini](https://www.youtube.com/watch?v=w-rti-5KHME) <br />- **FlaskLogin**: [Python webapp: autenticazione utenti con flask by Prof. Andrea Pollini](https://www.youtube.com/watch?v=ud_nq9lapF4) <br />- **FlaskLoginGoogle**: [Create a Flask Application With Google Login by realpython.com](https://realpython.com/flask-google-login/) <br/>- **IISLivePosition**: esempi di come visualizzare la posizione della IA con API esterne e grafica `plotly.express` <br />- **PlaywrightWebScraping**: site downloader [Web Scraping with Playwright + CAPTCHA Bypass For Beginners](https://www.youtube.com/watch?v=RGR5Xj0Qqfs) |
| FronOtherSites | [`📁`](./FromOthersSites/) Games | - **ArcadeLib**: [Snake](https://www.geeksforgeeks.org/python-arcade-player-movement/) - [Space](https://realpython.com/arcade-python-game-framework/) - [Tutorial](https://api.arcade.academy/en/latest/examples/platform_tutorial/step_02.html) - [Framework](https://realpython.com/arcade-python-game-framework/) <br />- **Coffe**: [simple coffe machine](https://github.com/uxai/100daysofcode/blob/main/Day%2015/coffee_machine.py) <br />- **Pong**: [pong example from arcade.academy](https://api.arcade.academy/en/latest/examples/sections_demo_2.html#sections-demo-2) <br />- **PyGame** library see [documentation](https://www.pygame.org/docs/), [fly game](https://realpython.com/pygame-a-primer/) and [asteroids](https://realpython.com/asteroids-game-python/) <br />- **Rogue Like**: see [tutorial](https://rogueliketutorials.com/tutorials/tcod/v2/part-1/) <br />- **Tetris**: see [tutorial](https://api.arcade.academy/en/latest/examples/tetris.html#tetris) <br />- **Vital_messages** & shootout: see [tutorial](https://www.youtube.com/watch?v=3kdM9wyglnw) |
| FronOtherSites | [`📁`](./FromOthersSites/)  | - **TkinterExample**: example from [Python Simplified](https://www.youtube.com/watch?v=5qOnzF7RsNA) <br />- **Youtube Downloader**: with flask see [tutorial](https://www.youtube.com/watch?v=EMlM6QTzJo0) <br />- **NotificationCron**: see [tutorial](https://www.youtube.com/watch?v=7ahUnBhdI5o) <br />- **Traslator**: see [huggingface example](https://huggingface.co/spaces/Mediocreatmybest/PipelineTranslator/blob/main/app.py) |
| <img src="https://img.shields.io/badge/ManageFile-3766AB?logo=Python&logoColor=white"  height="32" /> | [`📁`](./ManageFile/)   | - **CheckASCII**: script che verifica se in un file di testo ci sono carateri non AsciiUtf8 <br />- **Csv2fixedWidthFile**: esempio di script py che prende un file csv e lo trasforma in un file txt posizionale <br />- **Marge2txtFile**: esempio di script py che esegue marge di due file <br />- **Sftp & ssh**: metodi per la gestione di un server sftp (invio e ricezione dati), esecuzione comando in remoto con ssh <br />- **UnzipFile**: esempio che usa "zipfile" di Py per estrarre il contenuto di un pacchetto zip <br />- **UploadFileToRestAPI**: esempio per l'invio di un file locale ad una API Rest <br />- **VideoConcat ffmpeg**: script per eseguire il concat di più video usando ffmpeg (solo su GNU Linux)  |
| <img src="https://img.shields.io/badge/RobotFramework-3766AB?logo=RobotFramework&logoColor=white"   height="25"   /> | [`📁`](./RobotFramework/) | - 01 Simple: robot che esegue test sulla login su una applicazioni di esempio <br />- 02 Database: robot che esegue query CRUD su un Database Mysql |
| <img src="https://img.shields.io/badge/Simples-3766AB?logo=Python&logoColor=white"  height="32" /> | [`📁`](./Simple/)  | - **gui**: esempi vari di librerie GUI per Python <br />- **GuiTextual**: interfacce grafiche nel terminale con Textual, gestore spese con tabella, finestre modali e test con Pilot <br />- **mongo**: script per la gestione di una base dati NoSql Mongo<br />- **rabbitMq**: script la gestione di una coda RabbitMq <br />- **Pytest**: test automatici con fixture, parametrize, mock, monkeypatch e coverage sulle versioni testabili di conto4 ed expense_manager |


### Requisiti

- Per tutti gli esempi nella cartella AWS, per eseguire correttamente gli esempi relativi ai servizi AWS, è necessario avere:
  - Account AWS attivo e avere installata la [AWS Command Line Interface](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html).
  - Credenziali configurate con il comando `aws configure` (con Access Key, Secret Key, regione)
  - Permessi adeguati: L’utente AWS deve avere i permessi necessari per i servizi utilizzati (S3, Lambda, EC2, DynamoDB, ecc.).
  - Tool e librerie: Python 3.8+, pip e boto3, Node.js e npm, Docker
  - **CDK**: Per la libreria CDK, installare della libreria, vedere il [sito ufficiale](https://docs.aws.amazon.com/cdk/v2/guide/getting_started.html) eseguire il comando `npm install -g aws-cdk`.
- Per tutti gli esempi su Azure è necessario avere un account Azure attivo e una subscription 
- Per tutti gli esempi che usano Llama e Ollama è necessario avere scaricati i modelli
  - per l'esecuzione in locale è consigliato l'uso di una GPU abbastanza potente
- Per tutti gli esempi di GitHub Copilot e OpenAI è necessario avere un utente e un abbonamento attivo
  


# Appunti vari
- Creazione `venv` separato
  ```bash
  apt install python3-venv  
  python3 -m venv .venv  
  source .venv/bin/activate  
  pip install -r requirements.txt  
  python3 file.py  

  deactivate # per uscire

  # Per ripulire tutto
  find . -type d -name "venv" -o -name "env" -o -name "*.venv" -o -name "tf-cpu"
  find . -type d \( -name "venv" -o -name "env" -o -name "*.venv*" \) -exec rm -rf {} + 2>/dev/null

  ```
- Creazione server
  Vedere la [documentazione ufficiale](https://docs.python.org/es/3.10/library/http.server.html) o pagine di [esempio](https://ryanblunden.com/create-a-http-server-with-one-command-thanks-to-python-29fcfdcd240e?gi=45d07bd349a1).
  - Per lanciare il server, il comando è
    ```bash
    python -m http.server 8080
    ```
  - e poi il server è pronto alla pagina `http://localhost:8080/`.


- pyinstaller
  Come crare i file eseguibile da un python con **pyinstaller**, vedi [documentazione ufficiale](https://pyinstaller.org/en/stable/) e [video](https://www.youtube.com/watch?v=bqNvkAfTvIc). [Guida all'installazione](https://pyinstaller.org/en/v3.5/installation.html) e comando
  ```
  pip install pyinstaller 
  ```
  - Per poi creare il file eseguibile dentro alla cartella dist del progetto:
    ```bash
    pyinstaller file.py --onefile
    pyinstaller ManagerTk.py --onefile  --hidden-import=Services --hidden-import=Services.services
    pyinstaller --hidden-import=Services --hidden-import=Services.services  -F ManagerTk.py
    ```

- corso base base see https://www.youtube.com/watch?v=XHzDHJ-BgvU
- main (see https://www.youtube.com/watch?v=NB5LGzmSiCs)
	```python
  if __name__ == '__main__':
		print("SI")
  ```
- main e recuperare un file dalla stessa cartella dove è presente il file main
  ```python
  import os
  if __name__ == '__main__':
    # Ottiene il percorso della directory dove si trova lo script
    current_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(current_dir, 'file.txt')
  ```
- Tipizzare e annotation (see https://www.youtube.com/watch?v=Y9fT4HVdCuQ)
  ```python
  def get_data() -> dict[str,int]:
	return {'bob':1,'james':2}
  ```
- Gestione classi ed ereditarietà
  ```python
  class Fluit:
    def __init__(self,name,color):
      self.name=name
      self.color=color
    def detail(self):
      print ("my "+self.name +" is " + self.color) 
  my_apple = Fuit("apple","red")
  my_apple.detail()
  class Banana(Fuit):
    def __init__(self):
      super().__init__("banana","yellow")
      self.__cost=50 ##__cost is private
  my_b=Banana()
  # my_B.__cost #error !
  print ( my_B,_Banana__cost ) #works! private? no!
  ```
- Args & kargs (see https://www.youtube.com/watch?v=FFpDsC6B2qw)
  ```python
  # *args -> extra position arguments -> tuple
  # **kargs -> extra keywords arguments -> dictionary
  def tea_order(customer_name, tea_type, *args, **kargs):
      print(customer_name, " ordered a ", tea_type , " tea")
      for arg in args:
          print( " - add ",  arg)
      for key,value in kargs.items():
          print( " - add ", key, ":", value)
  tea_order("Alice","green")
  tea_order("Bob","black", "oat" , sweeter="honey")
  # Using unpacking operators * and ** to pass arguments
  extra1=("lemon", "ginger")
  extra2={"sweetener":"sugar", "milk":"whole"}
  tea_order("Charlie","herbal", *extra1, **extra2)
  tea_order("Diana","herbal", "lemon", "ginger" ,sweetener="sugar", milk="whole")
  ```
- Decorator (see https://www.youtube.com/watch?v=3tyaO-OE0K0)
  ```python
  import time
  from datetime import datetime, timedelta
  def time_dec(base_fn): 
    def enchanted_fn(*args,**kargs): #**kargs means any/some parameters with keywords (example tea_type="green")
      start_time=time.time()
      result = base_fn(*args,**kargs)
      end_time=time.time()
      delta_time = end_time - start_time
      print (f"Task time {delta_time} seconds ")
      return result
    return enchanted_fn
  @time_dec #mode1
  def braw_tea():
    print("Brewing tea...")
    sleep(2)
    print("Tea is ready)
  braw_tea();     
  # braw_tea=time_dec(braw_tea); # mode2 separete decorator and function code!
  braw_tea()
  
  @time_dec  
  def make_matcha():
    print("Making matcha")
    return f"Drink mucha by {datetime.now()-timedelta(minutes=30)}"

  @time_dec  
  def braw_tea_with_type(tea_type,quantity)
    print(f"Brewing {tea_type} {quantity} tea..")
    time.sleep(2 * quantity)
    print("Tea is ready")
  braw_tea_with_type(tea_type="green",quantity=2)
  
  ```
- Ordinare una lista di oggetti secondo un campo
  self.list = sorted( self.list , key=lambda tup: tup["campo"] , reverse=False )
- Funzioni lambda
  ```python
	f = lambda a : a*a
  ```
- functioni con return multiplo
  ```python
	def func():
		return 1,'alberto, True
	a,b,c=func()
	print( funct() )
  ```
- funzioni inline
  ```python
	lista=[ e['Name'] for e in self.lista_bucket ]
	lista=[ e["Key"] if "Key" in e else e["Prefix"] for e in self.lista_files_bucket ]
  ```
- stringhe z=5
  ```python
	s= f"Il quadrato di {z} è {z * z}"		len(s) 		s[3;6]  s[-2]
	s.startsWith("Il") s.endsWith("25"") s.isalnum() s.isdecimal() 
	da_fare=", ".join(lista ["pane","latte","melone" ] ) lista=da_fare.split(", ")
	print(f'{s:#<20})
  ```
- cicli
  ```python
	for i in range(100)
		print("sorry")
  ```
- Dizionari https://www.youtube.com/watch?v=l0DDw4nzS_k
  ```python
	ita_eng={"Ciao":"Hello","Uova":"Eggs"}		ita_eng.keys()  	.values()
	ita_eng.get("gatto","Chiave non trovata")
	ita_eng.setdefault("Birra","Beer") aggiunge valore se non presente
  ```  
- Gestione date
  ```python
  from datetime import datetime, timedelta
  'createdAt': str (datetime.now() ) 
  yesterday = datetime.today() - timedelta(days = 1 )
  str_yesterday = yesterday.strftime("%Y%m%d")

  #convertire TS javascript a umano
  str_date=str(datetime.fromtimestamp( key['creationTime'] /1000 ) )

  #Recupero data in specifico formato
  from datetime import datetime 
  datetime.today().strftime('%Y%m%d %H%M%S')
  ```
- random
  ```python
	import random
	import string
	base=["A","T","C","G"]
	s=rand.choises(baes, k=10) #k=numero di valori
	pwd="".join( random.choises(spring.printable,k=8) )
  ```
- json2csv # pip install pandas
  ```python
	import pandas as pd
	pdObj = pd.read_json('20220824101456_SUPERB_ADV.json')
	print(type(pdObj))
	pdObj.to_csv('20220824101456_SUPERB_ADV.csv',sep=';',index=False)
  ```
- jwt
  ```python
	import jwt
    key = "dancingPotatoes_!"
    auth = 'Deny'
    code = event['authorizationToken']
    # Decode JSON Web Token
    try:
        jwt.decode(code, key, algorithms="HS256")
        auth = 'Allow'
        logger.info('Valid key. Authorised User...')
    except:
        auth ='Deny'
        logger.info('Invalid key. Unauthorised User...')
  ```
- glob: libreria per file ma NON Usa reg-expression ma shell expression
  ```python
	import glob
	print ( glob.glob ( '?pple.jpg' ))
	print ( glob.glob ( '*.jsp' ))
	print ( glob.glob ( '[ab]*.jpg' )) #a oppure b
	print ( glob.glob ( '[!z]*.jpg' )) #non inizia per z
	globs = glob.glob ( '**/*.jsp', root_dir='/.../' , recursive=True, include_hidden=True) #parametri vari
	print ( globs.__next__() )
	for i, file in enumerate (globs, 1):
		print (i, files, sep=": )
  ```
- py to exe https://www.youtube.com/watch?v=Y0HN9tdLuJo
  ```python
    pip install auto-py-to-exe
  ```
- pandas to dictionary
  ```python
	import pandas as pd 
	#df.to_dict: Turn a DataFrame into a Dictionary
	print ("---- DataFrame into Dictionary ---- ")
	df = pd.DataFrame({"fruits": ["apple", "orange", "grape"], "price": [1, 2, 3]})
	print ("---- DataFrame into Dictionary and records ---- ")
	d2=df.to_dict(orient="records")
	print (d2)
	[
		{'fruits': 'apple', 'price': 1}, 
		{'fruits': 'orange', 'price': 2}, 
		{'fruits': 'grape', 'price': 3}
	]
  ```
- visualizzare immagine	https://stackoverflow.com/questions/54103815/opencv-4-java-highgui-imshow
- boo https://stackoverflow.com/questions/54103815/opencv-4-java-highgui-imshow
- funzione per pulire il csv da caratteri lowvalue (caratteri di merda nei file fucos  https://stackoverflow.com/questions/7894856/line-contains-null-byte-in-csv-reader-python)
  ```python
  def fix_nulls(s):
    for line in s:
        szRiga = line.replace('\0', ' ')
        szRiga = szRiga.replace('"', ' ')
        yield szRiga
  ```
- list  comprehension
  ```python
  frutta=["mele","banana","peri"]
  for fuit in frutta:
    print(fuit)
    lista.append(fuit.upper() )
  [ print (fuit) for fruit in frutta ] #in una sola riga
  lista=[ fruit.upper() for fruit in frutta ]
  condition
  new_list=[ x for x in fruits if x!='apple']
  ---- dictionary comprehension
  lista=['Alberto','Andrea', 'Pietro']
  lista2=['Programamtore','Impiegato','Pensionato']
  d={}
  for (key,value) in zip(lista,lista2)
    m[key]=value
  d2={ key:value for (key,value) in zip(lista,lista2) }
  d3={ lista[i]:lista2[i] for i in range(len(lista)) }
  d4= { key+"man";val for (key,val) in d3.items() } #.items() è obbligatorio
  d5= { key+"man" if key != 'Pietro' else 'Paolo':val for (key,val) in d3.items() }
  d6= { key:[val, None] for (key,val) in enumerate["A","T","C","G"] }
    keys=["id","username","password"]
    users=["alnao","alberto.nao"]
  d7= [ {key:(i if key=="id" else users[i] if key=="useranme" else pwd for key in keys} for i in range(len(users))]
  ```
- json https://www.youtube.com/watch?v=7MKJEvTxL0c&list=PLMP9hIwoX2DtrBeIDXggVbo49Uxr6ymxT&index=5
  ```python
  import requests
  import json
  url="https://xxxx"
  todos=requests.get(url).json()
  for todo in todos:
    val=todo["value"]
    print(val)
  ```
- wiki
  ```python
  import wikipediaapi
  wiki = wikipediaapi.wikipedia('en')
  mon=['Jenuary']
  years=[x for x in range (1992,2022) ]
  pages=[]
  for year in years:	
    for month in months:
      pages.append("D..."+month
  existangce=[]
  for page in pages:
    page_py=wiki.page(page)
    existances.append(page_py.exists() )
    print(page_py.title)
  ```
- terminare script https://lorenzoneri.com/come-terminare-uno-script-python/?utm_source=dlvr.it&utm_medium=linkedin&utm_campaign=come-terminare-uno-script-python
  ```python
  import sys
  sys.exit()
  ```

- esempio pandas legge un csv e fa 
  ```python
	import pandas as pd
	pd.options.display.max_rows = 999999
	df = pd.read_csv('data.csv')
	di = dict(zip(list(df.Duration), list(df.Maxpulse)))
	#di è un dizionario
	d = (zip(list(df.Duration), list(df.Maxpulse)))
	#
	dii={}
	for k in d:
		dii[k[0]]=k[1]
	print(dii)
	print(dii['A61'])
  ```
- **f-string** da python3.12 
  ```python
	stringhe speciali con f : interpolazione (string interpolation)
		variabile=42
		s=f"Numero = {variabile}"
		print(s) #Numero = 42
		s=f"Numero = {variabile + variable2}" #ok!
	con Py3.12 : eliminate le limitazioni
		libro={ "titolo":"Sig Anelli", "autore":"Tolkien"}
		s=f"Libro {libro["Titolo"] ora è possibile}
		s=f="Scrivo {"\n"} che non era possibile con 3.11 ora"
		s=f"""Questa string ha 3 doppi appici così è multilinea{
			libro['autore'].lower() # e ora possibile mettere i commenti
		} chiudo qua """
  ```
- enumerazioni e description (CLASSIFICATION SCHEME) con la classe Enum
  ```python
	from enum import Enum
	class ColorePrimario(Enum):
		ROSSO=1
		VERDE=2
		BLU=3
	class PuntoCardinale(Enum):
		NORD='N'
		SUD='S'
		OVEST='O'
		EST='E'
	for direzione in PuntoCardinale:
		print(f"Nome: {direzione.name}, Valore: {direzione.value}")
	print(PuntoCardinale.SUD == PuntoCardinale.NORD) #FLASE
	print(PuntoCardinale.SUD == PuntoCardinale.SUD)
	print(PuntoCardinale.SUD == PuntoCardinale.SUD2) 
	print(PuntoCardinale.SUD is PuntoCardinale.NORD) #FALSE
	print(PuntoCardinale.SUD is PuntoCardinale.SUD2) #TRUE #DUE MEMBRI CON LO STESSO VALORE SONO VISTI COME LO STESSO
	print(PuntoCardinale.SUD == 'S' ) #FALSE
	print(PuntoCardinale.SUD.value == 'S' ) #TRUE
  ```
- Siti interessanti di riferimento:
  - [Create a GUI app with Tkinter - Step by Step Tutorial by Python Simplified](https://www.youtube.com/watch?v=itRLRfuL_PQ)
  - [Machine Learning FOR BEGINNERS  by Python Simplified](https://www.youtube.com/watch?v=mMc_PIemSnU)
  - [Guida Convert py to exe  by Python Simplified](https://www.youtube.com/watch?v=Y0HN9tdLuJo)
  - [Come eseguire gli script python all’avvio di Raspberry Pi](https://www.moreware.org/wp/blog/2022/05/17/come-eseguire-gli-script-python-allavvio-di-raspberry-pi/)
  - [Pickle](https://www.youtube.com/watch?v=6Q56r_fVqgw)
  - [Flask](https://www.youtube.com/watch?v=pXMwAD9zMeg)
  - [Django](https://www.youtube.com/watch?v=EEiqGjCNLRs)


## Changelog
| Data | Modifica |
|------|----------|
| 2026-01-11 | Esempio FromOthersSites/ISSLivePosition |
| 2026-02-23 | Esempi AI/LLama e LiteLLM |
| 2026-03-02 | AI/BuildLargeLanguageModel: primi esempi del capitolo 5 |
| 2026-03-06 | AI/Copilot: esempio simple prompt |
| 2026-11-09 | Docker/16SQLAlchemyPostgres, DataScientist Polars e DuckDB, Simple GuiTextual e Pytest |
| 2026-11-10 | AWS CDK: esempi da 21 a 31 ispirati agli esempi CloudFormation |
| 2026-11-17 | AWS CDK: esempi 01-10, 13, 15, 16, 18 e 20 riscritti nello stile dei progetti recenti, cdk12 completato (porting dell'Esempio12 CloudFormation), README e test del cdk14; sezione Changelog in tutti i README |
| 2026-11-17 | AWS CDK: nomi uniformi in tutti gli esempi, stack `aws-py-cdkXX` e risorse `aws-py-cdkXX-<servizio>` uguali al tag `Name` (bucket con l'account, ruoli IAM con la region) |
| 2026-12-14 | AI/AlNaoAIRunners: revisione completa, worker separato, sicurezza, test |
| 2026-12-14 | AI/AlNaoAIRunners: provider via API Claude Agent SDK e Gemini |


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

