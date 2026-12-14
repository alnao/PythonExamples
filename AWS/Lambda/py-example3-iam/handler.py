"""AWS Lambda example3-iam: elenca le funzioni Lambda dell'account (serve il permesso IAM lambda:ListFunctions)."""
import logging

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

client = boto3.client('lambda')


def hello(event, context):
    """Senza il permesso IAM nel serverless.yml la chiamata fallisce con AccessDeniedException."""
    nomi = []
    for pagina in client.get_paginator('list_functions').paginate():
        nomi.extend(f['FunctionName'] for f in pagina['Functions'])
    logger.info("trovate %s funzioni Lambda", len(nomi))
    return {'statusCode': 200, 'functions': nomi}
