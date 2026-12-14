#!/usr/bin/env bash
# Rimozione in sequenza degli esempi AWS Lambda (Serverless Framework, "sls remove").
# Gli esempi sono rimossi in ordine inverso rispetto al deploy
# (py-example6-sqs-get prima di py-example6-sqs-post, che possiede la coda SQS).
#
# Uso:
#   ./destroy_all.sh                 menu interattivo
#   ./destroy_all.sh all             tutti gli esempi
#   ./destroy_all.sh 1 6 7           esempi scelti per numero (vedi --list)
#   ./destroy_all.sh py-example9 py-example10-bedrock-ai    per nome o prefisso univoco
#
# Opzioni:
#   -l, --list     mostra l'elenco numerato ed esce
#   -y, --yes      non chiede conferma prima della rimozione
#   -s, --stop     si ferma al primo errore (default: continua e riepiloga)
#   -h, --help     questo aiuto
#
# Serverless Framework: gli esempi richiedono la v3. Si usa 'sls' se e' la v3,
# altrimenti 'npx serverless@3'; per forzare un comando: SLS="osls" ./destroy_all.sh
#
# ATTENZIONE: elimina risorse reali dall'account AWS configurato. Gli stack
# gia' rimossi o mai creati sono segnalati come errore ma non bloccano il resto.
# I bucket S3 di py-example5-file-manager devono essere vuoti, altrimenti la
# rimozione dello stack fallisce: svuotarli prima (aws s3 rm s3://<bucket> --recursive).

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
    -h|--help) stampa_aiuto "${BASH_SOURCE[0]}"; exit 0 ;;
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

# Ordine inverso rispetto al deploy
DA_RIMUOVERE=()
for (( i=${#SELEZIONATI[@]}-1; i>=0; i-- )); do
  DA_RIMUOVERE+=("${SELEZIONATI[i]}")
done

echo
echo "Esempi da RIMUOVERE (in questo ordine):"
stampa_elenco "${DA_RIMUOVERE[@]}"
echo
if (( CONFERMA )); then
  read -r -p "Eseguire 'sls remove' su questi esempi nell'account AWS corrente? [s/N] " ok
  [[ "$ok" =~ ^[sSyY]$ ]] || { echo "Annullato."; exit 0; }
fi

OK=(); KO=()
for e in "${DA_RIMUOVERE[@]}"; do
  echo
  echo "=================== REMOVE $e ==================="
  ( cd "$BASE_DIR/$e" && "${SLS_CMD[@]}" remove )
  if (( $? == 0 )); then
    OK+=("$e")
  else
    KO+=("$e")
    echo "ERRORE nella rimozione di $e" >&2
    if (( FERMA_AL_PRIMO_ERRORE )); then break; fi
  fi
done

echo
echo "=================== RIEPILOGO ==================="
echo "Rimossi (${#OK[@]}): ${OK[*]:-nessuno}"
echo "Falliti (${#KO[@]}): ${KO[*]:-nessuno}"
(( ${#KO[@]} == 0 ))
