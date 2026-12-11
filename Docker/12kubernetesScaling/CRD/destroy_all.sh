#!/usr/bin/env bash
# Rimuove gli esempi CRD: risorse custom, HPA, Ingress, operator, PostgreSQL (dati compresi),
# namespace scaling-crd (con il secret supercrud-db), CRD e immagini in minikube.
# Restano il file .env e gli addon ingress e metrics-server di minikube.
set -euo pipefail
cd "$(dirname "$0")"
source ../common.sh

NAMESPACE=scaling-crd

# Cancella tutte le risorse di un tipo custom mentre gli operator sono ancora attivi: sono loro a
# togliere i finalizer di kopf. Se dopo 60 secondi le risorse ci sono ancora (operator fermo),
# i finalizer vengono tolti a mano.
elimina_risorse() {  # $1 = nome del CRD, es. supercruds.example.alnao.it
  kubectl get crd "$1" >/dev/null 2>&1 || return 0
  if ! kubectl -n "$NAMESPACE" delete "$1" --all --timeout=60s; then
    echo "   finalizer non rimossi dall'operator: rimozione manuale"
    for risorsa in $(kubectl -n "$NAMESPACE" get "$1" -o name); do
      kubectl -n "$NAMESPACE" patch "$risorsa" --type=merge -p '{"metadata":{"finalizers":[]}}'
    done
  fi
}

verifica_cluster
kubectl delete -f supercrud-hpa.yaml --ignore-not-found
kubectl -n "$NAMESPACE" delete ingress supercrud --ignore-not-found
elimina_risorse supercruds.example.alnao.it    # Kubernetes cancella anche Deployment e Service creati
elimina_risorse replicatori.example.alnao.it   # dall'operator, grazie all'ownerReference
elimina_risorse messaggi.example.alnao.it
kubectl delete -f supercrud-operator.yaml --ignore-not-found
kubectl delete -f supercrud-database.yaml --ignore-not-found
kubectl delete -f replicatore-operator.yaml --ignore-not-found
kubectl delete -f namespace.yaml --ignore-not-found
kubectl delete -f supercrud-crd.yaml -f replicatore-crd.yaml -f messaggio-crd.yaml --ignore-not-found
minikube image rm supercrud-controller:latest supercrud-application:latest replicatore-operator:latest || true

echo "Esempi CRD rimossi (minikube resta acceso: 'minikube stop' per spegnerlo)."
