#!/usr/bin/env bash
# Rimuove l'esempio Simple: HPA, Deployment, Service, namespace scaling-simple e immagine in minikube.
# metrics-server resta attivo (minikube addons disable metrics-server per spegnerlo).
set -euo pipefail
cd "$(dirname "$0")"
source ../common.sh

verifica_cluster
kubectl delete -f hpa.yaml --ignore-not-found
kubectl delete -f deployment.yaml --ignore-not-found
kubectl delete -f namespace.yaml --ignore-not-found
minikube image rm cpu-burner:latest || true

echo "Esempio Simple rimosso (minikube resta acceso: 'minikube stop' per spegnerlo)."
