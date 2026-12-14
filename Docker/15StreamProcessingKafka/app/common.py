import os


BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "localhost:9092")
TOPIC = os.getenv("KAFKA_TOPIC", "demo-topic")
GROUP_ID = os.getenv("KAFKA_GROUP_ID", "demo-group")

# porte delle interfacce web e link tra le due pagine (aperte dal browser, quindi localhost)
PRODUCER_PORT = int(os.getenv("PRODUCER_PORT", "5010"))
CONSUMER_PORT = int(os.getenv("CONSUMER_PORT", "5011"))
PRODUCER_UI_URL = os.getenv("PRODUCER_UI_URL", f"http://localhost:{PRODUCER_PORT}")
CONSUMER_UI_URL = os.getenv("CONSUMER_UI_URL", f"http://localhost:{CONSUMER_PORT}")

# quanti messaggi inviati / esecuzioni del consumer tenere in memoria
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "200"))
