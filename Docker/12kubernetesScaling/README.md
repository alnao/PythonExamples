# Esempio 12 Kubernetes Scaling
Esempi di **scaling su Kubernetes** (minikube) con l'**HorizontalPodAutoscaler** (HPA) e con le **Custom Resource Definition** (CRD) gestite da un **operator** scritto in Python con la libreria [kopf](https://kopf.readthedocs.io/). L'esempio è diviso in tre gruppi: ognuno ha la propria cartella, il proprio namespace e due script, `create_all.sh` che crea tutto e `destroy_all.sh` che rimuove tutto.

| Cartella | Cosa mostra | Namespace |
|----------|-------------|-----------|
| [`Simple`](./Simple/) | HPA classico su CPU e memoria: una piccola immagine consuma CPU e memoria in quantità modificabile a run-time | `scaling-simple` |
| [`Prometheus`](./Prometheus/) | HPA con custom metric tramite **Prometheus**, prometheus-adapter e Grafana: una piccola immagine espone la metrica `numero_task` modificabile a run-time e allo scale-down ridistribuisce i suoi task agli altri pod | `scaling-prometheus` e `monitoring` |
| [`CRD`](./CRD/) | Custom Resource Definition e operator: *Messaggio* (esempio base), *Replicatore* (operator che gestisce un Deployment `nginx:alpine`) e *SuperCrud* (operator con API REST che gestisce un'applicazione CRUD FastAPI su PostgreSQL), con HPA direttamente su una risorsa custom | `scaling-crd` |

Facendo sempre riferimento alla [documentazione ufficiale](https://kubernetes.io/docs/tasks/run-application/horizontal-pod-autoscale/):
- The HorizontalPodAutoscaler is implemented as a Kubernetes API resource and a controller. The resource determines the behavior of the controller. The horizontal pod autoscaling controller, running within the Kubernetes control plane, periodically adjusts the desired scale of its target (for example, a Deployment) to match observed metrics such as average CPU utilization, average memory utilization, or any other custom metric you specify.
- Kubernetes implements horizontal pod autoscaling as a control loop that runs intermittently (it is not a continuous process).


## Prerequisiti
Servono **minikube**, `docker` e `kubectl`; per il gruppo Prometheus anche `helm`. Tutti i comandi di questo README indicano la cartella da cui vanno lanciati, sempre relativa alla radice del repository.

- Avvio di minikube e del metrics-server (gli script `create_all.sh` avviano minikube da soli se è spento)
    ```bash
    minikube start --memory=4096 --cpus=4
    minikube addons enable metrics-server
    ```
    Verificare con freelens che il pod del metrics-server sia verde oppure lanciare i comandi di verifica:
    ```bash
    kubectl top nodes
    kubectl get pods -n kube-system | grep metrics-server
    ```
- Le immagini vengono costruite direttamente nel Docker di minikube, così non serve `minikube image load` e i pod le trovano con `imagePullPolicy: Never`:
    ```bash
    eval $(minikube docker-env)       # da qui in poi, in questo terminale, docker build lavora dentro minikube
    docker build -t nome:latest .
    eval $(minikube docker-env -u)    # torna al Docker locale
    ```
    In alternativa resta valido il metodo `docker build` sul Docker locale seguito da `minikube image load nome:latest`.
- Per il controller locale del Messaggio e per i test serve il virtualenv del repository con le dipendenze (dalla radice del repository):
    ```bash
    .venv/bin/pip install -r Docker/12kubernetesScaling/CRD/requirements.txt
    ```


## Struttura
```
12kubernetesScaling/
├── common.sh                  funzioni comuni agli script create_all.sh / destroy_all.sh
├── tests/                     controlli sui manifest YAML di tutti i gruppi
├── Simple/                    HPA su CPU e memoria
│   ├── cpu.py, Dockerfile, requirements.txt
│   ├── namespace.yaml, deployment.yaml (Deployment + Service), hpa.yaml
│   ├── create_all.sh, destroy_all.sh, tests/
├── Prometheus/                HPA su custom metric
│   ├── metrics.py, Dockerfile, requirements.txt
│   ├── namespace.yaml, deployment.yaml (ServiceAccount, RBAC, Deployment, Service)
│   ├── serviceMonitor.yaml, adapter-values.yaml, hpa.yaml, grafana.json
│   ├── create_all.sh, destroy_all.sh, tests/
└── CRD/                       Custom Resource Definition e operator
    ├── namespace.yaml, requirements.txt, .env.example
    ├── messaggio-*            CRD, controller locale e risorsa di esempio
    ├── replicatore-*          CRD, controller, dockerfile, operator e risorsa di esempio
    ├── supercrud-*            CRD, controller, applicazione, dockerfile, operator, database, risorsa, ingress, hpa
    ├── create_all.sh, destroy_all.sh, tests/
```


## 1. Simple: HPA su CPU e memoria
L'immagine `cpu-burner` ([`cpu.py`](./Simple/cpu.py)) simula un uso di CPU e memoria variabile e controllabile da API:
- `/change/{cpu}/{mem}`: `cpu` in percentuale di un core (0-100, vale dal ciclo successivo di 100 ms), `mem` in percentuale del limite di memoria del container (0-90, adeguata ogni secondo)
- `/current`: carico impostato, `/top`: CPU e memoria del sistema e del processo
- ogni nuovo pod parte con il carico delle variabili d'ambiente `CPU_PERCENT` e `MEM_PERCENT` del [`deployment.yaml`](./Simple/deployment.yaml), che contiene anche un Service NodePort sulla porta `30090`

L'HPA di [`hpa.yaml`](./Simple/hpa.yaml) scala da 1 a 5 pod su due metriche (Kubernetes usa quella che chiede più repliche): CPU al 50% delle requests (500m) e memoria all'80% delle requests (128Mi). È la versione dichiarativa del comando `kubectl autoscale deployment cpu-burner --cpu-percent=50 --min=1 --max=5`, con in più la memoria e il `behavior` che rende più rapido lo scale-down.

- Avvio rapido (cartella `Docker/12kubernetesScaling/Simple`)
    ```bash
    ./create_all.sh
    ./destroy_all.sh
    ```
- Passi manuali (cartella `Docker/12kubernetesScaling/Simple`)
    ```bash
    eval $(minikube docker-env)
    docker build -t cpu-burner:latest .
    kubectl apply -f namespace.yaml
    kubectl apply -f deployment.yaml
    kubectl apply -f hpa.yaml
    kubectl -n scaling-simple get hpa
    kubectl -n scaling-simple describe hpa cpu-burner
    ```
- Prova dello scaling: si carica un pod all'80% di un core (160% delle requests), l'HPA aggiunge pod e la media scende perché i nuovi pod partono quasi scarichi
    ```bash
    kubectl -n scaling-simple exec deploy/cpu-burner -- curl -s localhost:8000/change/80/0
    kubectl -n scaling-simple exec deploy/cpu-burner -- curl -s localhost:8000/top
    kubectl -n scaling-simple get hpa cpu-burner -w
    kubectl -n scaling-simple top pods
    ```
    con `/change/1/50` si prova invece lo scaling sulla memoria; dall'esterno le API rispondono su `curl $(minikube ip):30090/current`, ma ogni chiamata arriva a un pod a caso.
- Rimozione manuale (cartella `Docker/12kubernetesScaling/Simple`)
    ```bash
    kubectl delete -f hpa.yaml -f deployment.yaml -f namespace.yaml
    minikube image rm cpu-burner:latest
    ```


## 2. Prometheus: HPA con custom metric
L'immagine `task-metrics` ([`metrics.py`](./Prometheus/metrics.py)) espone la metrica `numero_task` sulla porta 8001 e le API sulla porta 8000. Il percorso della metrica fino all'HPA è:

`metrics.py` → ServiceMonitor → Prometheus → prometheus-adapter (`custom_numero_task` nell'API `custom.metrics.k8s.io`) → HPA (in media al massimo 50 task per pod)

API del pod: `/current`, `/change/{n}` (imposta i task, da 0 a 100), `/accept/{n}` (POST, usata tra pod: accetta task fino a 50 per pod in modo atomico) e `/shutdown` (chiamata dal preStop hook).

- Avvio rapido (cartella `Docker/12kubernetesScaling/Prometheus`): la prima installazione di kube-prometheus-stack richiede alcuni minuti
    ```bash
    ./create_all.sh
    ./destroy_all.sh                    # rimuove anche Prometheus, Grafana, adapter e namespace monitoring
    ./destroy_all.sh --keep-monitoring  # rimuove solo l'applicazione, Prometheus e Grafana restano installati
    ```
- Installazione di helm, se manca (vedere la [documentazione ufficiale](https://helm.sh/docs/intro/install/))
    ```bash
    curl -fsSL -o get_helm.sh https://raw.githubusercontent.com/helm/helm/master/scripts/get-helm-3
    chmod 700 get_helm.sh
    ./get_helm.sh
    rm get_helm.sh
    ```
- Installazione di Prometheus, Grafana e prometheus-operator con il chart kube-prometheus-stack, vedere anche la [guida Red Hat](https://www.redhat.com/it/blog/installing-prometheus) (qualunque cartella)
    ```bash
    helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
    helm repo update
    helm install prometheus prometheus-community/kube-prometheus-stack \
      --namespace monitoring \
      --create-namespace \
      --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false
    ```
    - Verifica dell'installazione su freelens (tutto verde nel namespace *monitoring*) oppure con i comandi
        ```bash
        kubectl get pods -n monitoring
        kubectl get svc -n monitoring
        kubectl --namespace monitoring get pods -l "release=prometheus"
        ```
    - ⚠️ **Da NON eseguire se Prometheus è già installato con helm**: il bundle aggiunge un secondo prometheus-operator nel namespace `default` che si contende con quello di helm lo StatefulSet di Prometheus, e il pod di Prometheus viene ricreato ogni pochi secondi (vedi *Problemi noti*). Installare Prometheus senza Helm è sconsigliato e con questo esempio *non funziona*; i passaggi, solo come riferimento, sarebbero
        ```bash
        kubectl create namespace monitoring
        kubectl apply -f https://raw.githubusercontent.com/prometheus-operator/prometheus-operator/main/bundle.yaml
        kubectl apply -k https://github.com/prometheus-operator/prometheus-operator/tree/main/example/prometheus-operator-crd
        minikube addons enable prometheus
        ```
- Build dell'immagine e deploy dell'applicazione con il suo ServiceMonitor (cartella `Docker/12kubernetesScaling/Prometheus`)
    ```bash
    eval $(minikube docker-env)
    docker build -t task-metrics:latest .
    kubectl apply -f namespace.yaml
    kubectl apply -f deployment.yaml
    kubectl apply -f serviceMonitor.yaml
    kubectl get servicemonitors -A
    ```
    - [`deployment.yaml`](./Prometheus/deployment.yaml) contiene anche il ServiceAccount `task-metrics` con i permessi sui pod del namespace: servono al preStop (lista dei pod) e all'annotazione `pod-deletion-cost` (patch del pod). Senza permessi ogni scale-down finirebbe in `FailedPreStopHook`.
    - In caso di modifica del Python con il servizio già attivo, ri-eseguire il rilascio con un tag specifico (con `minikube docker-env` attivo)
        ```bash
        TAG=$(date +%Y%m%d%H%M%S)
        docker build -t task-metrics:$TAG .
        kubectl -n scaling-prometheus set image deployment/task-metrics task-metrics=task-metrics:$TAG
        ```
        oppure, ricostruendo con lo stesso tag `latest`:
        ```bash
        kubectl -n scaling-prometheus rollout restart deployment task-metrics
        ```
        - `kubectl set image` è il modo preferito per aggiornare un'immagine in un deployment, perché innesca automaticamente un rollout.
        - `kubectl rollout restart` è utile per forzare un riavvio dei pod senza cambiare la configurazione del deployment: con `imagePullPolicy: Never` i nuovi pod usano l'immagine che in quel momento ha il tag `latest` dentro minikube.
- Verifica che Prometheus raccolga le metriche, avviando l'interfaccia grafica di Prometheus su `http://localhost:9090` (qualunque cartella)
    ```bash
    kubectl port-forward -n monitoring svc/prometheus-operated 9090:9090
    ```
    e verificare:
    - Status → Target health: il target `serviceMonitor/monitoring/task-metrics/0` (porta 8001) deve essere verde
    - nel query explorer le query `numero_task` → `up{job="task-metrics"}` → `{__name__=~".*numero.*"}`
    - query da riga di comando:
        ```bash
        curl "http://localhost:9090/api/v1/query?query=numero_task"
        ```
- Configurazione del **prometheus-adapter**, che trasforma `numero_task` nella custom metric `custom_numero_task` (cartella `Docker/12kubernetesScaling/Prometheus`)
    ```bash
    helm install prometheus-adapter prometheus-community/prometheus-adapter \
      --namespace monitoring \
      --values adapter-values.yaml
    ```
    - Verifica che i dati siano caricati (la metrica compare dopo 1-2 minuti)
        ```bash
        kubectl get --raw /apis/custom.metrics.k8s.io/v1beta1 | jq
        kubectl get --raw "/apis/custom.metrics.k8s.io/v1beta1/namespaces/scaling-prometheus/pods/*/custom_numero_task" | jq
        ```
    - [`adapter-values.yaml`](./Prometheus/adapter-values.yaml) punta al Service stabile `prometheus-kube-prometheus-prometheus.monitoring.svc`; se la metrica non compare controllare i log dell'adapter (per esempio errori 404 o altri errori che Prometheus restituisce senza segnalarli) e provare l'indirizzo da un pod di debug
        ```bash
        kubectl logs -n monitoring deployment/prometheus-adapter -f
        kubectl get svc -n monitoring | grep prometheus
        kubectl run -it --rm debug --image=busybox --restart=Never -- sh
        wget -qO- http://prometheus-kube-prometheus-prometheus.monitoring.svc:9090/api/v1/query?query=numero_task
        ```
    - Dopo una modifica di `adapter-values.yaml`
        ```bash
        helm upgrade --install prometheus-adapter prometheus-community/prometheus-adapter \
          --namespace monitoring \
          --values adapter-values.yaml
        ```
- Deploy dell'HPA (cartella `Docker/12kubernetesScaling/Prometheus`)
    ```bash
    kubectl apply -f hpa.yaml
    kubectl -n scaling-prometheus get hpa -w
    ```
    - Nel file [`hpa.yaml`](./Prometheus/hpa.yaml) è presente commentata la configurazione per bloccare lo scale-down, in modo che i pod non vengano mai terminati quando le regole di scaling lo richiederebbero: per attivarla basta sostituire il blocco `scaleDown` con
        ```yaml
        scaleDown:
          selectPolicy: Disabled # Questo vieta esplicitamente lo scale-down
        ```
- Grafana su `http://localhost:3000` con utenza `admin` e password `prom-operator` (default del chart)
    ```bash
    kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80
    kubectl --namespace monitoring get secrets prometheus-grafana -o jsonpath="{.data.admin-password}" | base64 -d ; echo
    ```
    - La dashboard [`grafana.json`](./Prometheus/grafana.json) (task per pod e repliche dell'HPA) viene caricata in automatico dal sidecar di Grafana se messa in una ConfigMap con la label `grafana_dashboard=1` (cartella `Docker/12kubernetesScaling/Prometheus`); in alternativa si importa dalla console (Dashboards → New → Import)
        ```bash
        kubectl -n monitoring create configmap task-metrics-dashboard --from-file=task-metrics.json=grafana.json
        kubectl -n monitoring label configmap task-metrics-dashboard grafana_dashboard=1
        ```
    - Prometheus è già configurato come Data Source; se mancasse: Connections → Data sources → Add, url `http://prometheus-kube-prometheus-prometheus.monitoring.svc.cluster.local:9090`, poi *Save & Test*
- Prova dello scaling e dello scale-down con ridistribuzione dei task (qualunque cartella)
    ```bash
    kubectl -n scaling-prometheus exec deploy/task-metrics -- curl -s localhost:8000/change/80
    kubectl -n scaling-prometheus get hpa task-metrics-hpa -w      # 80 task oltre i 50 di media: si passa a 2 pod
    kubectl -n scaling-prometheus get pods -o custom-columns='POD:.metadata.name,TASK:.metadata.annotations.controller\.kubernetes\.io/pod-deletion-cost'
    kubectl -n scaling-prometheus exec <nome-pod> -- curl -s localhost:8000/change/10
    kubectl -n scaling-prometheus logs -l app=task-metrics -f --prefix   # allo scale-down: "passati N task al pod ..."
    ```
    `kubectl exec deploy/task-metrics` sceglie uno dei pod: per modificare un pod preciso usare il suo nome.
- Gestione dello scale-down:
    - ogni pod scrive il proprio numero di task nell'annotazione `controller.kubernetes.io/pod-deletion-cost`: allo scale-down il ReplicaSet termina per primi i pod con meno task, quindi ci sono meno task da spostare
    - il pod scelto riceve il `preStop` hook, che chiama `/shutdown`: i suoi task vengono passati agli altri pod pronti (esclusi quelli già in terminazione) con `/accept`, che ne accetta al massimo 50 per pod in modo atomico; i task che non trovano posto vengono persi e scritti nel log
    - In Kubernetes, quando un Pod deve essere terminato (ad esempio, a causa di un aggiornamento, uno scale-down, una terminazione manuale o un fallimento del nodo), Kubernetes segue un processo di terminazione ben definito: prima di inviare il `SIGTERM` o durante il `terminationGracePeriodSeconds`, puoi specificare un `preStop hook`, questo è un comando o una richiesta HTTP che viene eseguita prima che il container venga terminato definitivamente.
    - Non esiste un meccanismo diretto per "intercettare" un FailedPreStopHook e impedirgli di terminare il pod. L'obiettivo è prevenire il fallimento dell'hook attraverso una progettazione robusta e monitorare gli eventi per essere avvisati quando accade, così da poter investigare e correggere la causa radice. Concentrati sulla resilienza del tuo preStop hook e su un monitoraggio efficace.
        - Catturare il FailedPreStopHook in Kubernetes e impedire che il pod muoia è una sfida complessa, perché il fallimento di un preStop hook indica a Kubernetes che il processo di terminazione non sta andando come previsto e, per sua natura, Kubernetes procederà comunque a terminare il pod dopo il terminationGracePeriodSeconds.
        - Non puoi "catturare" il FailedPreStopHook nel senso di impedire la terminazione del pod una volta che il processo è iniziato. Il preStop hook è l'ultima possibilità del pod di eseguire un'azione prima della terminazione finale. Se fallisce, il pod morirà comunque.
- Rimozione manuale di tutto, *occhio che è tanta bella roba* (cartella `Docker/12kubernetesScaling/Prometheus`)
    ```bash
    kubectl delete -f hpa.yaml
    kubectl -n monitoring delete configmap task-metrics-dashboard
    kubectl delete -f serviceMonitor.yaml
    kubectl delete -f deployment.yaml -f namespace.yaml
    minikube image rm task-metrics:latest
    helm uninstall prometheus-adapter -n monitoring
    helm uninstall prometheus -n monitoring
    kubectl delete namespace monitoring
    ```
    helm non rimuove i CRD di prometheus-operator (`kubectl get crd | grep monitoring.coreos.com`): `destroy_all.sh` li cancella.


## 3. CRD: Custom Resource Definition e operator
Una **Custom Resource Definition**, detta anche **CRD**, permette di estendere l'API di Kubernetes creando nuove "risorse" personalizzate, come se fossero risorse native (tipo Pod, Service, Deployment, ecc.), ma definite da te. Una volta creata una CRD, puoi usare `kubectl` per creare, leggere, aggiornare e cancellare oggetti di quel nuovo tipo. Un **operator** è il controller che osserva queste risorse e porta il cluster allo stato che descrivono; qui è scritto in Python con **kopf**, una libreria molto comoda per scrivere operator Kubernetes.

Tutti gli esempi usano il namespace `scaling-crd` (file [`namespace.yaml`](./CRD/namespace.yaml)).

- Avvio rapido (cartella `Docker/12kubernetesScaling/CRD`)
    ```bash
    ./create_all.sh                  # messaggio, replicatore, supercrud e ingress
    ./create_all.sh hpa              # in più l'HPA sulla risorsa Supercrud (vedi sotto)
    ./create_all.sh replicatore      # solo i componenti indicati: messaggio replicatore supercrud ingress hpa
    ./destroy_all.sh
    ```

### 3.1 Messaggio
Una CRD chiamata *Messaggio* con un solo campo `spec.message` e un controller kopf eseguito in locale (con il kubeconfig di minikube) che scrive nel log creazione, modifica e cancellazione dei messaggi.
- File: [`messaggio-crd.yaml`](./CRD/messaggio-crd.yaml) (definizione della CRD), [`messaggio-controller.py`](./CRD/messaggio-controller.py) (controller), [`messaggio-resource.yaml`](./CRD/messaggio-resource.yaml) (risorsa di esempio)
- Creazione della CRD e avvio del controller (cartella `Docker/12kubernetesScaling/CRD`)
    ```bash
    kubectl apply -f namespace.yaml
    kubectl apply -f messaggio-crd.yaml
    ../../../.venv/bin/pip install -r requirements.txt
    ../../../.venv/bin/kopf run --standalone --namespace scaling-crd messaggio-controller.py
    ```
- Creazione e modifica della risorsa Messaggio, da un altro terminale (cartella `Docker/12kubernetesScaling/CRD`)
    ```bash
    kubectl apply -f messaggio-resource.yaml
    kubectl -n scaling-crd get messaggi
    kubectl -n scaling-crd patch messaggio messaggio --type=merge -p '{"spec":{"message":"Nuovo testo"}}'
    ```
- Cancellazione di tutto (cartella `Docker/12kubernetesScaling/CRD`)
    ```bash
    kubectl delete -f messaggio-resource.yaml
    kubectl delete -f messaggio-crd.yaml
    ```

### 3.2 Replicatore
Un operator Kubernetes che gestisce un oggetto chiamato *Replicatore* con due parametri: `image` (immagine Docker del workload) e `replicas` (numero di repliche). Per ogni Replicatore l'operator:
- crea un Deployment `<nome>-deployment` e un Service `<nome>-service` e li aggiorna quando cambia la risorsa
- ogni 10 secondi ricrea gli oggetti cancellati a mano e scrive nello status repliche, repliche pronte e selettore dei pod
- mette sugli oggetti creati l'*ownerReference* verso il Replicatore: cancellando il Replicatore, Kubernetes cancella anche Deployment e Service
- grazie al subresource `scale` della CRD, il Replicatore si scala con `kubectl scale` come un Deployment

File:
- [`replicatore-crd.yaml`](./CRD/replicatore-crd.yaml): definizione della CRD con validazione, subresource `status` e `scale` e colonne per `kubectl get`
- [`replicatore-controller.py`](./CRD/replicatore-controller.py) e [`replicatore-dockerfile`](./CRD/replicatore-dockerfile): operator kopf eseguito come pod
- [`replicatore-operator.yaml`](./CRD/replicatore-operator.yaml): ServiceAccount, permessi (ClusterRole minimo per kopf e Role nel namespace) e Deployment dell'operator
- [`replicatore-resource.yaml`](./CRD/replicatore-resource.yaml): Replicatore di esempio `test-replicatore` con 2 repliche di `nginx:alpine`

Comandi (cartella `Docker/12kubernetesScaling/CRD`):
- Build dell'immagine dell'operator e creazione di CRD, operator e risorsa
    ```bash
    eval $(minikube docker-env)
    docker build -t replicatore-operator:latest -f replicatore-dockerfile .
    kubectl apply -f namespace.yaml
    kubectl apply -f replicatore-crd.yaml
    kubectl apply -f replicatore-operator.yaml
    kubectl apply -f replicatore-resource.yaml
    ```
- Verifica e scaling
    ```bash
    kubectl -n scaling-crd get replicatori
    kubectl -n scaling-crd scale replicatore test-replicatore --replicas=3
    kubectl -n scaling-crd get deploy,svc,pods -l app=test-replicatore
    kubectl -n scaling-crd logs deploy/replicatore-operator -f
    ```
    in alternativa si modifica `replicas` alla fine di `replicatore-resource.yaml` e si rilancia `kubectl apply`; cancellando a mano `test-replicatore-deployment` l'operator lo ricrea entro 10 secondi.
- Cancellazione di tutto: prima la risorsa, mentre l'operator è attivo (kopf toglie il proprio finalizer), poi operator e CRD
    ```bash
    kubectl delete -f replicatore-resource.yaml
    kubectl delete -f replicatore-operator.yaml
    kubectl delete -f replicatore-crd.yaml
    ```

### 3.3 SuperCrud
*SuperCrud* è un'applicazione distribuita su Kubernetes composta da:
- una CRD *Supercrud* con immagine dell'applicazione, numero di repliche e porta NodePort facoltativa: [`supercrud-crd.yaml`](./CRD/supercrud-crd.yaml), con subresource `scale` come il Replicatore
- un operator kopf che per ogni Supercrud crea e mantiene il Deployment `<nome>-deployment` e il Service NodePort `<nome>-service` dell'applicazione, ed espone un'API REST sulla porta NodePort `30080`: [`supercrud-controller.py`](./CRD/supercrud-controller.py) e [`supercrud-controller-dockerfile`](./CRD/supercrud-controller-dockerfile); ServiceAccount, permessi, Deployment e Service dell'operator sono in [`supercrud-operator.yaml`](./CRD/supercrud-operator.yaml)
    - `/status`, `/status/{nome}`: leggono le risorse Supercrud dal cluster, quindi funzionano anche dopo un riavvio dell'operator
    - `/scale/{nome}/{repliche}`: modifica `spec.replicas` della risorsa (da 0 a 10) e l'operator aggiorna il Deployment, esattamente come con `kubectl scale supercrud`
- un'applicazione web FastAPI che espone API REST CRUD su un database PostgreSQL centrale, con un pool di connessioni: [`supercrud-application.py`](./CRD/supercrud-application.py) e [`supercrud-application-dockerfile`](./CRD/supercrud-application-dockerfile)
- un database PostgreSQL persistente (una sola replica): [`supercrud-database.yaml`](./CRD/supercrud-database.yaml)
- il secret `supercrud-db` con nome del database, utente e password, creato dal file `.env` (modello in [`.env.example`](./CRD/.env.example))
- la risorsa di esempio `supercrud` con applicazione esposta sulla porta NodePort `30081`: [`supercrud-resource.yaml`](./CRD/supercrud-resource.yaml)

Comandi (cartella `Docker/12kubernetesScaling/CRD`):
- Secret del database, immagini, CRD e risorse Kubernetes
    ```bash
    cp .env.example .env        # e cambiare DB_PASSWORD
    kubectl apply -f namespace.yaml
    kubectl -n scaling-crd create secret generic supercrud-db --from-env-file=.env
    eval $(minikube docker-env)
    docker build -t supercrud-controller:latest -f supercrud-controller-dockerfile .
    docker build -t supercrud-application:latest -f supercrud-application-dockerfile .
    kubectl apply -f supercrud-crd.yaml
    kubectl apply -f supercrud-database.yaml
    kubectl apply -f supercrud-operator.yaml
    kubectl apply -f supercrud-resource.yaml
    kubectl -n scaling-crd get supercruds
    ```
    - PostgreSQL legge le credenziali solo al primo avvio, quando inizializza il volume: dopo un cambio di password nel `.env` bisogna cancellare anche il PVC `postgres-pvc` (e quindi i dati).
    - Eventuale comando di rollout per aggiornare l'operator dopo una nuova build dell'immagine, senza ri-eseguire il deploy totale
        ```bash
        kubectl -n scaling-crd rollout restart deployment supercrud-operator
        ```
- Test (essendo i Service di tipo NodePort si usa l'ip di minikube)
    ```bash
    MINI=$(minikube ip)
    echo $MINI
    curl $MINI:30080/status
    curl $MINI:30080/scale/supercrud/3
    for i in $(seq 12); do
        curl $MINI:30081/
        echo
        sleep 1
    done
    curl $MINI:30080/scale/supercrud/1
    curl $MINI:30081/items
    curl -X POST $MINI:30081/items -H "Content-Type: application/json" -d '{ "name": "AlNao", "description": "Una persona magnifica." }'
    curl $MINI:30081/items
    ```
    Durante il ciclo ogni chiamata a `/` scrive nella tabella `logs` il nome del pod che ha risposto.
- Versione con **Ingress** al posto dei NodePort: un solo host con `/api/...` verso l'applicazione e `/operator/...` verso l'operator. L'host deve contenere l'ip di minikube (`supercrud.192.168.49.2.nip.io`: è [nip.io](https://nip.io) a risolverlo in `192.168.49.2`), quindi il file [`supercrud-ingress.yaml`](./CRD/supercrud-ingress.yaml) contiene il segnaposto `MINIKUBE_IP`
    ```bash
    minikube addons enable ingress
    sed "s/MINIKUBE_IP/$(minikube ip)/" supercrud-ingress.yaml | kubectl apply -f -
    curl supercrud.$(minikube ip).nip.io/api/items
    curl supercrud.$(minikube ip).nip.io/operator/status
    curl -H "Host: supercrud.$(minikube ip).nip.io" $(minikube ip)/api/items   # senza DNS esterno
    ```
- **HPA sulla risorsa custom**: [`supercrud-hpa.yaml`](./CRD/supercrud-hpa.yaml) punta alla risorsa Supercrud invece che al Deployment; l'HPA cambia `spec.replicas` del Supercrud tramite il subresource `scale` e l'operator aggiorna il Deployment. Mentre l'HPA è attivo sovrascrive le repliche impostate con `/scale`.
    ```bash
    minikube addons enable metrics-server
    kubectl apply -f supercrud-hpa.yaml
    kubectl -n scaling-crd run carico --image=busybox --restart=Never -- /bin/sh -c "while true; do wget -q -O- http://supercrud-service/ > /dev/null; done"
    kubectl -n scaling-crd get hpa supercrud -w
    kubectl -n scaling-crd get supercruds -w
    kubectl -n scaling-crd delete pod carico
    kubectl delete -f supercrud-hpa.yaml
    ```
- Eliminazione totale: prima la risorsa, mentre l'operator è attivo (Kubernetes cancella anche Deployment e Service dell'applicazione), poi il resto
    ```bash
    kubectl delete -f supercrud-hpa.yaml --ignore-not-found
    kubectl -n scaling-crd delete ingress supercrud --ignore-not-found
    kubectl delete -f supercrud-resource.yaml
    kubectl delete -f supercrud-operator.yaml
    kubectl delete -f supercrud-database.yaml
    kubectl -n scaling-crd delete secret supercrud-db
    kubectl delete -f supercrud-crd.yaml
    minikube image rm supercrud-controller:latest supercrud-application:latest
    ```
    - se l'operator è stato cancellato prima della risorsa, la cancellazione resta in attesa del finalizer di kopf: si sblocca con
        ```bash
        kubectl -n scaling-crd patch supercrud supercrud --type=merge -p '{"metadata":{"finalizers":[]}}'
        ```


## Test
Test unitari senza cluster: controlli sui manifest YAML (chiavi duplicate, namespace, selettori, ServiceAccount, ServiceMonitor, chiavi del secret), API di `cpu.py` e `metrics.py` (ridistribuzione dei task con client Kubernetes finto) e operator Replicatore e SuperCrud (riconciliazione, ownerReference, status, API REST) con client Kubernetes finti.
```bash
# dalla radice del repository
.venv/bin/pip install -r Docker/12kubernetesScaling/CRD/requirements.txt -r Docker/12kubernetesScaling/Prometheus/requirements.txt -r Docker/12kubernetesScaling/Simple/requirements.txt pytest httpx pyyaml
cd Docker/12kubernetesScaling && ../../.venv/bin/python -m pytest
```


## Problemi noti
- `Kubernetes cluster unreachable: ... dial tcp 192.168.49.2:8443: connect: connection refused` (per esempio da `helm install`): l'API server di minikube non è attivo
    ```bash
    minikube status
    minikube start
    ```
    se `minikube start` termina con `K8S_APISERVER_MISSING` (succede dopo uno spegnimento brusco, quando nel nodo mancano i file di configurazione di Kubernetes) l'unica soluzione è ricreare il cluster, che cancella tutto quello che contiene; poi si rilanciano gli script `create_all.sh`
    ```bash
    minikube delete
    minikube start --memory=4096 --cpus=4
    minikube addons enable metrics-server
    ```
- `curl localhost:9090` risponde `Failed to connect to localhost port 9090`: Prometheus non è esposto fuori dal cluster, serve il port-forward attivo in un altro terminale (`kubectl port-forward -n monitoring svc/prometheus-operated 9090:9090`); lo stesso vale per Grafana sulla porta 3000.
- Il pod `prometheus-prometheus-kube-prometheus-prometheus-0` viene ricreato ogni pochi secondi e Prometheus non diventa mai pronto: ci sono due prometheus-operator (`kubectl get deploy -A | grep prometheus-operator`), di solito perché dopo helm è stato applicato anche il `bundle.yaml` dell'installazione senza Helm. Si cancella solo l'operator del bundle; non usare `kubectl delete -f bundle.yaml`, che cancellerebbe anche i CRD usati da helm
    ```bash
    kubectl -n default delete deployment,service,serviceaccount prometheus-operator
    kubectl delete clusterrolebinding,clusterrole prometheus-operator
    ```
- Pod in `ErrImageNeverPull`: l'immagine non è nel Docker di minikube, ricostruirla dopo `eval $(minikube docker-env)` (o caricarla con `minikube image load`).
- La custom metric `custom_numero_task` non compare: aspettare 1-2 minuti, controllare il target in Prometheus (Status → Target health) e i log di `prometheus-adapter`.
- Una risorsa custom non si cancella: il suo operator non è attivo e il finalizer di kopf blocca la cancellazione, vedi il comando `patch` nella sezione SuperCrud.


## Changelog
| Data | Modifica |
|------|----------|
| 2026-11-17 | Aggiunta la sezione Changelog |
| 2026-11-30 | Password PostgreSQL gestita tramite secretKeyRef |
| 2026-12-11 | Cartelle Simple/Prometheus/CRD, fix, script create/destroy_all, test |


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

