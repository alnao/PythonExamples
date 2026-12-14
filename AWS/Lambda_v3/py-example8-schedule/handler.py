"""AWS Lambda example8-schedule: funzione eseguita da EventBridge in modo periodico."""
import logging
from datetime import datetime, timezone

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):
    """Scrive nei log l'ora di esecuzione e l'evento ricevuto da EventBridge."""
    ora = datetime.now(timezone.utc).isoformat()
    logger.info("esecuzione pianificata alle %s UTC, evento: %s", ora, event)
    return {'eseguitoAlle': ora, 'sorgente': event.get('source', 'invocazione manuale')}
