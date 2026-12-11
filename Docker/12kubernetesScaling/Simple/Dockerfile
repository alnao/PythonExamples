FROM python:3.13-slim

# curl serve per provare le API da dentro il pod (kubectl exec ... curl), procps per "top"
RUN apt-get update \
 && apt-get install -y --no-install-recommends curl procps \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY cpu.py .

EXPOSE 8000
CMD ["python", "cpu.py"]
