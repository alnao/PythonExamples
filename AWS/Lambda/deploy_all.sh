#!/usr/bin/env bash
# Deploy in sequenza degli esempi AWS Lambda (Serverless Framework).
#
# Uso:
#   ./deploy_all.sh                  menu interattivo
#   ./deploy_all.sh all              tutti gli esempi
#   ./deploy_all.sh 1 6 7            esempi scelti per numero (vedi --list)
#   ./deploy_all.sh py-example9 py-example10-bedrock-ai    per nome o prefisso univoco
#
# Opzioni:
#   -l, --list     mostra l'elenco numerato ed esce
#   -y, --yes      non chiede conferma prima del deploy
#   -s, --stop     si ferma al primo errore (default: continua e riepiloga)
#   -h, --help     questo aiuto
#
# ATTENZIONE: crea risorse reali sull'account AWS configurato (Lambda, API Gateway,
# SQS, S3, DynamoDB, EventBridge): alcune possono generare costi.
# py-example8-schedule parte da sola ogni 5 minuti e py-example10-bedrock-ai
# paga ogni chiamata a Bedrock: usare ./destroy_all.sh a fine prova.

set -u
source "$(dirname "${BASH_SOURCE[0]}")/common.sh"

CONFERMA=1
FERMA_AL_PRIMO_ERRORE=0
SELETTORI=()

while (( $# > 0 )); do
  case "$1" in
    -l|--list) stampa_elenco "${ESEMPI[@]}"; exit 0 ;;
    -y|--yes)  CONFERMA=0 ;;
    -s|--stop) FERMA_AL_PRIMO_ERRORE=1 ;;
    -h|--help) sed -n '2,19p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    -*) echo "Opzione sconosciuta: $1" >&2; exit 1 ;;
    *) SELETTORI+=("$1") ;;
  esac
  shift
done

controlla_prerequisiti

if (( ${#SELETTORI[@]} == 0 )); then
  chiedi_selezione
else
  risolvi_selezione "${SELETTORI[@]}" || exit 1
fi

echo
echo "Esempi da distribuire (in questo ordine):"
stampa_elenco "${SELEZIONATI[@]}"
echo
if (( CONFERMA )); then
  read -r -p "Eseguire 'sls deploy' su questi esempi nell'account AWS corrente? [s/N] " ok
  [[ "$ok" =~ ^[sSyY]$ ]] || { echo "Annullato."; exit 0; }
fi

OK=(); KO=()
for e in "${SELEZIONATI[@]}"; do
  echo
  echo "=================== DEPLOY $e ==================="
  (
    set -e
    cd "$BASE_DIR/$e"
    # Plugin serverless-python-requirements (es. py-example5-file-manager)
    if [[ -f package.json && ! -d node_modules ]]; then
      npm install
    fi
    sls deploy
  )
  if (( $? == 0 )); then
    OK+=("$e")
  else
    KO+=("$e")
    echo "ERRORE nel deploy di $e" >&2
    if (( FERMA_AL_PRIMO_ERRORE )); then break; fi
  fi
done

echo
echo "=================== RIEPILOGO ==================="
echo "Riusciti (${#OK[@]}): ${OK[*]:-nessuno}"
echo "Falliti  (${#KO[@]}): ${KO[*]:-nessuno}"
(( ${#KO[@]} == 0 ))
