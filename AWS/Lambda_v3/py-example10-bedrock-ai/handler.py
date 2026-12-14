"""AWS Lambda example10-bedrock-ai: analizza un testo (riassunto, sentiment, traduzione) con un modello di Amazon Bedrock."""
import json
import logging
import os

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

bedrock = boto3.client('bedrock-runtime')
MODEL_ID = os.environ['MODEL_ID']
MAX_CARATTERI = 20000

# istruzioni di sistema per ogni operazione supportata
OPERAZIONI = {
    'riassunto': "Riassumi il testo dell'utente in italiano in al massimo 3 frasi.",
    'sentiment': (
        "Analizza il sentiment del testo dell'utente. Rispondi solo con un JSON "
        '{"sentiment": "positivo|neutro|negativo", "motivo": "<una frase in italiano>"}.'
    ),
    'traduzione': "Traduci il testo dell'utente in inglese. Rispondi solo con la traduzione.",
}


def _risposta(status, corpo):
    return {
        'statusCode': status,
        'headers': {'Content-Type': 'application/json'},
        'body': json.dumps(corpo, ensure_ascii=False),
    }


def lambda_handler(event, context):
    """POST /analizza con body {"testo": "...", "operazione": "riassunto|sentiment|traduzione"}."""
    try:
        dati = json.loads(event.get('body') or '{}')
    except json.JSONDecodeError:
        return _risposta(400, {'errore': 'il body deve essere un JSON valido'})
    testo = (dati.get('testo') or '').strip() if isinstance(dati, dict) else ''
    operazione = dati.get('operazione', 'riassunto') if isinstance(dati, dict) else ''
    if not testo:
        return _risposta(400, {'errore': 'il campo testo è obbligatorio'})
    if len(testo) > MAX_CARATTERI:
        return _risposta(400, {'errore': f'testo troppo lungo (massimo {MAX_CARATTERI} caratteri)'})
    if operazione not in OPERAZIONI:
        return _risposta(400, {'errore': f"operazione non valida, valori ammessi: {', '.join(OPERAZIONI)}"})

    # API Converse: stesso formato per tutti i modelli di Bedrock
    response = bedrock.converse(
        modelId=MODEL_ID,
        system=[{'text': OPERAZIONI[operazione]}],
        messages=[{'role': 'user', 'content': [{'text': testo}]}],
        inferenceConfig={'maxTokens': 500, 'temperature': 0.2},
    )
    risultato = response['output']['message']['content'][0]['text']
    uso = response['usage']
    logger.info("operazione=%s token in=%s out=%s", operazione, uso['inputTokens'], uso['outputTokens'])
    return _risposta(200, {
        'operazione': operazione,
        'modello': MODEL_ID,
        'risultato': risultato,
        'token': {'input': uso['inputTokens'], 'output': uso['outputTokens']},
    })
