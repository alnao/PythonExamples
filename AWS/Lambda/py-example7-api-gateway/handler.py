"""AWS Lambda example7-api-gateway: API HTTP (API Gateway v2) che saluta e restituisce i dati della richiesta."""
import json
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def _risposta(status, corpo):
    return {
        'statusCode': status,
        'headers': {'Content-Type': 'application/json'},
        'body': json.dumps(corpo),
    }


def hello(event, context):
    """GET /hello?nome=Mario oppure GET /hello/{nome}."""
    params = event.get('queryStringParameters') or {}
    path = event.get('pathParameters') or {}
    nome = path.get('nome') or params.get('nome') or 'mondo'
    logger.info("richiesta %s da %s", event['requestContext']['http']['path'], nome)
    return _risposta(200, {'messaggio': f'Ciao {nome}'})


def echo(event, context):
    """POST /echo: restituisce il body JSON ricevuto; 400 se non e' JSON valido."""
    try:
        dati = json.loads(event.get('body') or '{}')
    except json.JSONDecodeError:
        return _risposta(400, {'errore': 'il body deve essere un JSON valido'})
    return _risposta(200, {'ricevuto': dati})
