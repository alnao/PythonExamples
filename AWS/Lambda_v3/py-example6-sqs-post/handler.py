"""AWS Lambda example6-sqs-post: invia un messaggio JSON sulla coda SQS dell'esempio."""
import json
import logging
import os
from datetime import datetime, timezone

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

sqs = boto3.client('sqs')
QUEUE_NAME = os.environ['QUEUE_NAME']


def lambda_handler(event, context):
    """Spedisce un messaggio di prova e restituisce l'id assegnato da SQS."""
    queue_url = sqs.get_queue_url(QueueName=QUEUE_NAME)['QueueUrl']
    oggetto = {
        'arrivato': 'si',
        'messaggio': 'ciao mondo',
        'createdAt': datetime.now(timezone.utc).isoformat(),
    }
    response = sqs.send_message(QueueUrl=queue_url, MessageBody=json.dumps(oggetto))
    logger.info("messaggio inviato: %s", response['MessageId'])
    return {
        'statusCode': 200,
        'body': json.dumps({'MessageId': response['MessageId']}),
    }
