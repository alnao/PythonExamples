#!/usr/bin/env bash
# Esempio Prometheus: kube-prometheus-stack e prometheus-adapter (namespace monitoring),
# applicazione task-metrics con ServiceMonitor e HPA su custom metric (namespace scaling-prometheus),
# dashboard Grafana caricata in automatico. Si può lanciare da qualunque cartella.
set -euo pipefail
cd "$(dirname "$0")"
source ../common.sh

NAMESPACE=scaling-prometheus

avvia_cluster

echo ">> kube-prometheus-stack: Prometheus, Grafana e prometheus-operator (alcuni minuti la prima volta)"
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts --force-update
helm repo update prometheus-community
helm upgrade --install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace \
  --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false \
  --wait --timeout 15m

build_immagine task-metrics:latest

ESISTEVA=$(deployment_esistente "$NAMESPACE" task-metrics)
kubectl apply -f namespace.yaml
kubectl apply -f deployment.yaml
kubectl apply -f serviceMonitor.yaml
attendi_deployment "$NAMESPACE" task-metrics "$ESISTEVA"

echo ">> prometheus-adapter: numero_task diventa la custom metric custom_numero_task"
helm upgrade --install prometheus-adapter prometheus-community/prometheus-adapter \
  --namespace monitoring --values adapter-values.yaml \
  --wait --timeout 5m

echo ">> Dashboard Grafana (ConfigMap con label grafana_dashboard=1, letta dal sidecar di Grafana)"
kubectl -n monitoring create configmap task-metrics-dashboard \
  --from-file=task-metrics.json=grafana.json --dry-run=client -o yaml | kubectl apply -f -
kubectl -n monitoring label configmap task-metrics-dashboard grafana_dashboard=1 --overwrite

kubectl apply -f hpa.yaml

cat <<EOF

Esempio Prometheus pronto (la custom metric compare dopo 1-2 minuti). Prova dello scaling:
  kubectl -n $NAMESPACE exec deploy/task-metrics -- curl -s localhost:8000/change/80
  kubectl -n $NAMESPACE get hpa task-metrics-hpa -w
Grafana (admin / prom-operator):
  kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80
Rimozione: ./destroy_all.sh  (con --keep-monitoring lascia installati Prometheus e Grafana)
EOF
