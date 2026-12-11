#!/usr/bin/env bash
# Esempi CRD nel namespace scaling-crd: Messaggio, Replicatore, SuperCrud (con PostgreSQL) e il suo
# Ingress; a richiesta anche l'HPA sulla risorsa Supercrud. Si può lanciare da qualunque cartella.
# Uso: ./create_all.sh                     -> messaggio, replicatore, supercrud, ingress
#      ./create_all.sh componente [...]    -> solo i componenti indicati, tra
#                                             messaggio replicatore supercrud ingress hpa
#                                             (ingress e hpa richiedono supercrud)
set -euo pipefail
cd "$(dirname "$0")"
source ../common.sh

NAMESPACE=scaling-crd
COMPONENTI=("$@")
if [ ${#COMPONENTI[@]} -eq 0 ]; then
  COMPONENTI=(messaggio replicatore supercrud ingress)
fi

applica_crd() {  # $1 = file del CRD, $2 = nome del CRD
  kubectl apply -f "$1"
  kubectl wait --for=condition=established "crd/$2" --timeout=60s
}

crea_messaggio() {
  echo ">> Messaggio"
  applica_crd messaggio-crd.yaml messaggi.example.alnao.it
  kubectl apply -f messaggio-resource.yaml
}

crea_replicatore() {
  echo ">> Replicatore"
  build_immagine replicatore-operator:latest replicatore-dockerfile
  applica_crd replicatore-crd.yaml replicatori.example.alnao.it
  local esisteva
  esisteva=$(deployment_esistente "$NAMESPACE" replicatore-operator)
  kubectl apply -f replicatore-operator.yaml
  attendi_deployment "$NAMESPACE" replicatore-operator "$esisteva"
  kubectl apply -f replicatore-resource.yaml
}

crea_supercrud() {
  echo ">> SuperCrud"
  if [ ! -f .env ]; then
    cp .env.example .env
    echo "   creato .env da .env.example: per un uso reale cambiare DB_PASSWORD"
  fi
  kubectl -n "$NAMESPACE" create secret generic supercrud-db --from-env-file=.env \
    --dry-run=client -o yaml | kubectl apply -f -
  build_immagine supercrud-controller:latest supercrud-controller-dockerfile
  build_immagine supercrud-application:latest supercrud-application-dockerfile
  applica_crd supercrud-crd.yaml supercruds.example.alnao.it

  kubectl apply -f supercrud-database.yaml
  kubectl -n "$NAMESPACE" rollout status deployment postgres --timeout=300s

  local operator_esisteva app_esisteva
  operator_esisteva=$(deployment_esistente "$NAMESPACE" supercrud-operator)
  app_esisteva=$(deployment_esistente "$NAMESPACE" supercrud-deployment)
  kubectl apply -f supercrud-operator.yaml
  attendi_deployment "$NAMESPACE" supercrud-operator "$operator_esisteva"

  kubectl apply -f supercrud-resource.yaml
  # il Deployment dell'applicazione lo crea l'operator: si aspetta che compaia
  for _ in $(seq 30); do
    [ -n "$(deployment_esistente "$NAMESPACE" supercrud-deployment)" ] && break
    sleep 2
  done
  attendi_deployment "$NAMESPACE" supercrud-deployment "$app_esisteva"
}

crea_ingress() {
  echo ">> Ingress di SuperCrud"
  minikube addons enable ingress
  kubectl -n ingress-nginx wait --for=condition=ready pod \
    -l app.kubernetes.io/component=controller --timeout=300s
  local ip
  ip=$(minikube ip)
  for tentativo in 1 2 3 4 5 6; do
    # subito dopo l'avvio il webhook di validazione dell'ingress può ancora rifiutare le richieste
    if sed "s/MINIKUBE_IP/$ip/" supercrud-ingress.yaml | kubectl apply -f -; then
      return 0
    fi
    echo "   controller ingress non ancora pronto, nuovo tentativo tra 10 secondi ($tentativo/6)"
    sleep 10
  done
  return 1
}

crea_hpa() {
  echo ">> HPA sulla risorsa Supercrud"
  minikube addons enable metrics-server   # l'HPA legge la CPU dei pod da metrics-server
  kubectl apply -f supercrud-hpa.yaml
}

avvia_cluster
kubectl apply -f namespace.yaml
for componente in "${COMPONENTI[@]}"; do
  case "$componente" in
    messaggio) crea_messaggio ;;
    replicatore) crea_replicatore ;;
    supercrud) crea_supercrud ;;
    ingress) crea_ingress ;;
    hpa) crea_hpa ;;
    *) echo "Componente sconosciuto: $componente" >&2; exit 1 ;;
  esac
done

MINI=$(minikube ip)
cat <<EOF

Esempi CRD pronti nel namespace $NAMESPACE:
  kubectl -n $NAMESPACE get messaggi,replicatori,supercruds
Controller del Messaggio (in locale, dalla cartella CRD):
  ../../../.venv/bin/kopf run --standalone --namespace $NAMESPACE messaggio-controller.py
SuperCrud:
  curl $MINI:30080/status                 # API dell'operator
  curl $MINI:30081/items                  # applicazione CRUD
  curl supercrud.$MINI.nip.io/api/items   # stessa applicazione tramite Ingress
Rimozione: ./destroy_all.sh
EOF
