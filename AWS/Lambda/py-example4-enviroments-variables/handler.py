"""AWS Lambda example4: legge una variabile d'ambiente definita nel serverless.yml."""
import logging
import os

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def hello(event, context):
    """Restituisce FIRST_NAME: il valore cambia per ogni funzione (override nel serverless.yml)."""
    nome = os.environ.get('FIRST_NAME', 'sconosciuto')
    logger.info("FIRST_NAME = %s", nome)
    return "Ciao %s" % nome
