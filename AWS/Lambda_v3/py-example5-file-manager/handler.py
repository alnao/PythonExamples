"""AWS Lambda example5-file-manager: alla creazione di un .txt nel bucket sorgente ne copia il contenuto
nel bucket di destinazione con un nome nuovo (<nome><SUFFISSO>.file)."""
import logging
import os
from urllib.parse import unquote_plus

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3 = boto3.client('s3')
SUFFISSO = os.environ['SUFFISSO']
DESTINATION = os.environ['DESTINATION']


def s3_copy_generator(event, context):
    """Gestisce l'evento S3 ObjectCreated e restituisce l'URI dell'oggetto creato."""
    logger.info("evento: %s", event)
    record = event['Records'][0]['s3']
    bucket = record['bucket']['name']
    # la chiave nell'evento e' codificata (spazi come '+', caratteri speciali come %XX)
    key = unquote_plus(record['object']['key'])
    contenuto = get_file(bucket, key)
    nuova_key = new_file_name(key)
    return upload_to_s3(DESTINATION, nuova_key, contenuto)


def get_file(bucket, key):
    """Legge il contenuto dell'oggetto S3."""
    return s3.get_object(Bucket=bucket, Key=key)['Body'].read()


def new_file_name(key):
    """'cartella/file.txt' diventa 'cartella/fileNEW.file'."""
    base = key.rsplit('.', 1)[0]
    return base + SUFFISSO + ".file"


def upload_to_s3(bucket, key, content):
    """Scrive il contenuto nel bucket di destinazione (bucket privato, nessuna ACL)."""
    s3.put_object(Body=content, Bucket=bucket, ContentType='text/plain', Key=key)
    uri = 's3://{}/{}'.format(bucket, key)
    logger.info("creato %s", uri)
    return uri
