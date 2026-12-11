#!/usr/bin/env bash
# Esempio Simple: immagine cpu-burner, Deployment, Service NodePort e HPA su CPU e memoria
# nel namespace scaling-simple. Si può lanciare da qualunque cartella.
set -euo pipefail
cd "$(dirname "$0")"
source ../common.sh

NAMESPACE=scaling-simple

avvia_cluster
minikube addons enable metrics-server   # l'HPA legge CPU e memoria dei pod da metrics-server

build_immagine cpu-burner:latest

ESISTEVA=$(deployment_esistente "$NAMESPACE" cpu-burner)
kubectl apply -f namespace.yaml
kubectl apply -f deployment.yaml
kubectl apply -f hpa.yaml
attendi_deployment "$NAMESPACE" cpu-burner "$ESISTEVA"

cat <<EOF

Esempio Simple pronto. Prova dello scaling:
  kubectl -n $NAMESPACE exec deploy/cpu-burner -- curl -s localhost:8000/change/80/0
  kubectl -n $NAMESPACE get hpa cpu-burner -w
Rimozione: ./destroy_all.sh
EOF
