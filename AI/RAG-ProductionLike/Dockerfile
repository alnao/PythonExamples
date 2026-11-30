FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN pip install --no-cache-dir uv && uv sync --locked --no-dev
COPY app.py ./app.py
COPY rag_prod ./rag_prod
COPY examples ./examples

EXPOSE 8011
HEALTHCHECK --interval=5s --timeout=3s --retries=20 CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8011/health')"
CMD ["uv", "run", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8011"]
