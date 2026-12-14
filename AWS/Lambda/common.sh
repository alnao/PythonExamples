#!/usr/bin/env bash
# Funzioni condivise da deploy_all.sh e destroy_all.sh (da includere con "source", non eseguire).

# Esempi in ordine di DEPLOY. Il destroy usa l'ordine inverso.
# py-example6-sqs-post crea la coda SQS usata anche da py-example6-sqs-get:
# per questo va distribuito prima e rimosso dopo.
ESEMPI=(
  py-example1
  py-example2-timeout
  py-example3-iam
  py-example4-enviroments-variables
  py-example5-file-manager
  py-example6-sqs-post
  py-example6-sqs-get
  py-example7-api-gateway
  py-example8-schedule
  py-example9-dynamodb-crud-api
  py-example10-bedrock-ai
)

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Stampa l'elenco numerato degli esempi nell'ordine dato
stampa_elenco() {
  local i=1 e
  for e in "$@"; do
    printf "  %2d) %s\n" "$i" "$e"
    i=$((i + 1))
  done
}

# Risolve i selettori (numero, nome completo, prefisso univoco, "all") in un elenco
# di esempi, riempiendo l'array SELEZIONATI nell'ordine di ESEMPI.
risolvi_selezione() {
  local -a scelti=()
  local s e i n trovato
  for s in "$@"; do
    if [[ "$s" == "all" || "$s" == "tutti" ]]; then
      SELEZIONATI=("${ESEMPI[@]}")
      return 0
    elif [[ "$s" =~ ^[0-9]+$ ]]; then
      if (( s < 1 || s > ${#ESEMPI[@]} )); then
        echo "Numero non valido: $s (1-${#ESEMPI[@]})" >&2
        return 1
      fi
      scelti+=("${ESEMPI[$((s - 1))]}")
    else
      n=0
      trovato=""
      for e in "${ESEMPI[@]}"; do
        if [[ "$e" == "$s" ]]; then trovato="$e"; n=1; break; fi
        if [[ "$e" == "$s"* ]]; then trovato="$e"; n=$((n + 1)); fi
      done
      if (( n != 1 )); then
        echo "Esempio non trovato o ambiguo: $s" >&2
        return 1
      fi
      scelti+=("$trovato")
    fi
  done
  # Ordine canonico e senza duplicati
  SELEZIONATI=()
  for e in "${ESEMPI[@]}"; do
    for i in "${scelti[@]}"; do
      if [[ "$i" == "$e" ]]; then SELEZIONATI+=("$e"); break; fi
    done
  done
}

# Selezione interattiva: legge numeri/nomi separati da spazio, oppure "all"
chiedi_selezione() {
  local risposta
  echo "Esempi disponibili:"
  stampa_elenco "${ESEMPI[@]}"
  echo
  read -r -p "Quali esempi? (all, oppure numeri/nomi separati da spazio, invio per annullare): " risposta
  if [[ -z "$risposta" ]]; then echo "Annullato."; exit 0; fi
  # word splitting voluto: ogni parola e' un selettore
  # shellcheck disable=SC2086
  risolvi_selezione $risposta || exit 1
}

# Verifica che serverless sia disponibile
controlla_prerequisiti() {
  if ! command -v sls >/dev/null 2>&1; then
    echo "Errore: comando 'sls' non trovato (npm install -g serverless@3)." >&2
    exit 1
  fi
}
