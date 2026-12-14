"""AWS Lambda example6-sqs-get: legge e cancella un messaggio dalla coda SQS creata da py-example6-sqs-post."""
import logging
import os

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

sqs = boto3.client('sqs')
QUEUE_NAME = os.environ['QUEUE_NAME']


def lambda_handler(event, context):
    """Restituisce il corpo del primo messaggio (204 se la coda e' vuota) dopo averlo cancellato."""
    queue_url = sqs.get_queue_url(QueueName=QUEUE_NAME)['QueueUrl']
    response = sqs.receive_message(
        QueueUrl=queue_url,
        AttributeNames=['SentTimestamp'],
        MaxNumberOfMessages=1,
        MessageAttributeNames=['All'],
        WaitTimeSeconds=0,
    )
    messaggi = response.get('Messages', [])
    if not messaggi:
        logger.info("nessun messaggio in coda")
        return {'statusCode': 204, 'body': ''}

    message = messaggi[0]
    body = message['Body']
    sqs.delete_message(QueueUrl=queue_url, ReceiptHandle=message['ReceiptHandle'])
    logger.info("ricevuto e cancellato il messaggio: %s", body)
    return {'statusCode': 200, 'body': body}
