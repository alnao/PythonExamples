# Funzioni comuni agli script create_all.sh e destroy_all.sh delle cartelle Simple, Prometheus e CRD.
# Non va eseguito: viene incluso dagli script con "source ../common.sh".

# Avvia minikube se è spento (o se Kubernetes al suo interno è fermo) e verifica che l'API server risponda.
avvia_cluster() {
  if ! minikube status >/dev/null 2>&1; then
    echo ">> Avvio di minikube"
    minikube start --memory=4096 --cpus=4
  fi
  verifica_cluster
}

# Verifica che l'API server risponda, senza avviare minikube.
verifica_cluster() {
  if ! kubectl cluster-info --request-timeout=10s >/dev/null 2>&1; then
    echo "ERRORE: il cluster Kubernetes non risponde, vedi la sezione 'Problemi noti' del README" >&2
    exit 1
  fi
}

# Costruisce un'immagine direttamente nel Docker di minikube: non serve "minikube image load".
# $1 = nome:tag, $2 = Dockerfile (default: Dockerfile)
build_immagine() {
  echo ">> Build dell'immagine $1"
  (eval "$(minikube docker-env)" && docker build -t "$1" -f "${2:-Dockerfile}" .)
}

# Stampa il nome del Deployment se esiste già: dopo una nuova build con lo stesso tag va riavviato.
# $1 = namespace, $2 = deployment
deployment_esistente() {
  kubectl -n "$1" get deployment "$2" --ignore-not-found -o name 2>/dev/null || true
}

# Riavvia il Deployment se esisteva prima dell'apply (così i pod usano l'immagine appena costruita),
# poi aspetta che sia pronto. $1 = namespace, $2 = deployment, $3 = output di deployment_esistente
attendi_deployment() {
  if [ -n "$3" ]; then
    kubectl -n "$1" rollout restart deployment "$2"
  fi
  kubectl -n "$1" rollout status deployment "$2" --timeout=300s
}
