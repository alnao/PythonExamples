"""AWS Lambda example1: risponde con un messaggio e con l'evento ricevuto."""
import json
import logging

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def hello(event, context):
    """Handler base, risposta nel formato Lambda-proxy (statusCode + body)."""
    logger.info("Evento ricevuto: %s", json.dumps(event))

    body = {
        "message": "Go Serverless v3.0! Your function executed successfully! Ciao",
        "input": event,
    }

    return {
        "statusCode": 200,
        "body": json.dumps(body),
    }
