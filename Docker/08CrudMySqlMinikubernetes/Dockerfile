FROM python:3.13-slim
WORKDIR /app

COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN apt-get update && apt-get install -y --no-install-recommends \
    wget \
    curl \
    iputils-ping \
    dnsutils \
    netcat-openbsd \
    telnet \
    && rm -rf /var/lib/apt/lists/*

COPY app/ .
EXPOSE 5000
CMD ["python", "app.py"]

