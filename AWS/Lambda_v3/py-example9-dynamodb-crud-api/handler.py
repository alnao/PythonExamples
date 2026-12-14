"""AWS Lambda example9-dynamodb-crud-api: API CRUD su una tabella DynamoDB (HTTP API, payload 2.0)."""
import json
import logging
import os
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

tabella = boto3.resource('dynamodb').Table(os.environ['TABLE_NAME'])

# campi modificabili dal client (id e date sono gestiti dal server)
CAMPI = ('nome', 'descrizione', 'prezzo')


def _default(valore):
    """DynamoDB restituisce i numeri come Decimal, che json non sa serializzare."""
    if isinstance(valore, Decimal):
        return int(valore) if valore == valore.to_integral_value() else float(valore)
    raise TypeError(type(valore))


def _risposta(status, corpo=None):
    return {
        'statusCode': status,
        'headers': {'Content-Type': 'application/json'},
        'body': json.dumps(corpo, default=_default) if corpo is not None else '',
    }


def _leggi_body(event):
    """Restituisce i campi ammessi del body JSON, oppure solleva ValueError."""
    try:
        dati = json.loads(event.get('body') or '{}')
    except json.JSONDecodeError:
        raise ValueError('il body deve essere un JSON valido')
    if not isinstance(dati, dict):
        raise ValueError('il body deve essere un oggetto JSON')
    risultato = {k: dati[k] for k in CAMPI if k in dati}
    if 'prezzo' in risultato:
        try:
            risultato['prezzo'] = Decimal(str(risultato['prezzo']))
        except Exception:
            raise ValueError('prezzo deve essere un numero')
    return risultato


def lista(event, context):
    """GET /items: elenco completo (scan paginato; per tabelle grandi servirebbe la paginazione verso il client)."""
    items = []
    kwargs = {}
    while True:
        r = tabella.scan(**kwargs)
        items.extend(r['Items'])
        if 'LastEvaluatedKey' not in r:
            break
        kwargs['ExclusiveStartKey'] = r['LastEvaluatedKey']
    items.sort(key=lambda i: i.get('createdAt', ''))
    return _risposta(200, items)


def leggi(event, context):
    """GET /items/{id}."""
    item = tabella.get_item(Key={'id': event['pathParameters']['id']}).get('Item')
    if not item:
        return _risposta(404, {'errore': 'elemento non trovato'})
    return _risposta(200, item)


def crea(event, context):
    """POST /items: crea un elemento con id UUID generato dal server."""
    try:
        dati = _leggi_body(event)
    except ValueError as e:
        return _risposta(400, {'errore': str(e)})
    if not dati.get('nome'):
        return _risposta(400, {'errore': 'il campo nome è obbligatorio'})
    ora = datetime.now(timezone.utc).isoformat()
    item = {'id': str(uuid.uuid4()), 'createdAt': ora, 'updatedAt': ora, **dati}
    tabella.put_item(Item=item)
    logger.info("creato %s", item['id'])
    return _risposta(201, item)


def aggiorna(event, context):
    """PUT /items/{id}: aggiorna i campi inviati; 404 se l'elemento non esiste."""
    try:
        dati = _leggi_body(event)
    except ValueError as e:
        return _risposta(400, {'errore': str(e)})
    if 'nome' in dati and not dati['nome']:
        return _risposta(400, {'errore': 'il campo nome non può essere vuoto'})
    dati['updatedAt'] = datetime.now(timezone.utc).isoformat()
    # nomi segnaposto (#c) per evitare conflitti con le parole riservate di DynamoDB
    espressione = 'SET ' + ', '.join(f'#{k} = :{k}' for k in dati)
    try:
        r = tabella.update_item(
            Key={'id': event['pathParameters']['id']},
            UpdateExpression=espressione,
            ExpressionAttributeNames={f'#{k}': k for k in dati},
            ExpressionAttributeValues={f':{k}': v for k, v in dati.items()},
            ConditionExpression='attribute_exists(id)',
            ReturnValues='ALL_NEW',
        )
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
            return _risposta(404, {'errore': 'elemento non trovato'})
        raise
    return _risposta(200, r['Attributes'])


def elimina(event, context):
    """DELETE /items/{id}: 204 se eliminato, 404 se non esisteva."""
    try:
        tabella.delete_item(
            Key={'id': event['pathParameters']['id']},
            ConditionExpression='attribute_exists(id)',
        )
    except ClientError as e:
        if e.response['Error']['Code'] == 'ConditionalCheckFailedException':
            return _risposta(404, {'errore': 'elemento non trovato'})
        raise
    return _risposta(204)
