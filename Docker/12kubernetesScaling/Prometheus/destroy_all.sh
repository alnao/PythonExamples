#!/usr/bin/env bash
# Rimuove l'esempio Prometheus: HPA, dashboard, ServiceMonitor, task-metrics (namespace scaling-prometheus),
# immagine in minikube e, se non si passa --keep-monitoring, anche prometheus-adapter, kube-prometheus-stack,
# il namespace monitoring e i CRD di prometheus-operator (monitoring.coreos.com) che helm non rimuove.
# Uso: ./destroy_all.sh [--keep-monitoring]
set -euo pipefail
cd "$(dirname "$0")"
source ../common.sh

NAMESPACE=scaling-prometheus
KEEP_MONITORING=false
if [ "${1:-}" = "--keep-monitoring" ]; then
  KEEP_MONITORING=true
fi

verifica_cluster
kubectl delete -f hpa.yaml --ignore-not-found
kubectl -n monitoring delete configmap task-metrics-dashboard --ignore-not-found
# se i CRD di Prometheus sono già stati rimossi il tipo ServiceMonitor non esiste più
kubectl delete -f serviceMonitor.yaml --ignore-not-found 2>/dev/null || true
# prima il Deployment (il preStop dei pod usa ancora il ServiceAccount), poi il resto
kubectl -n "$NAMESPACE" delete deployment task-metrics --ignore-not-found --wait=true
kubectl delete -f deployment.yaml --ignore-not-found
kubectl delete -f namespace.yaml --ignore-not-found
minikube image rm task-metrics:latest || true

if [ "$KEEP_MONITORING" = false ]; then
  helm uninstall prometheus-adapter --namespace monitoring --ignore-not-found
  helm uninstall prometheus --namespace monitoring --ignore-not-found
  kubectl delete namespace monitoring --ignore-not-found
  CRD_MONITORING=$(kubectl get crd -o name | grep 'monitoring.coreos.com' || true)
  if [ -n "$CRD_MONITORING" ]; then
    # shellcheck disable=SC2086  # senza virgolette: un argomento per ogni CRD
    kubectl delete $CRD_MONITORING
  fi
fi

echo "Esempio Prometheus rimosso (minikube resta acceso: 'minikube stop' per spegnerlo)."
