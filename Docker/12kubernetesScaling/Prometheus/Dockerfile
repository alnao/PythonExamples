FROM python:3.13-slim

# curl serve per provare le API da dentro il pod (kubectl exec ... curl)
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY metrics.py .

EXPOSE 8000 8001
CMD ["python", "metrics.py"]
