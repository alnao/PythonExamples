"""AWS Lambda example2-timeout: dorme 5 secondi per mostrare l'effetto del timeout."""
import logging
import time

logger = logging.getLogger()
logger.setLevel(logging.INFO)

SECONDI_DI_ATTESA = 5


def hello(event, context):
    """Con timeout < 5 secondi va in errore, con timeout > 5 secondi termina regolarmente."""
    logger.info("sto per dormire per %s secondi", SECONDI_DI_ATTESA)
    time.sleep(SECONDI_DI_ATTESA)
    logger.info("ho dormito %s secondi", SECONDI_DI_ATTESA)
    return "Dormito nel py-example2-timeout per %s secondi" % SECONDI_DI_ATTESA
