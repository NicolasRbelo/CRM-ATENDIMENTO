FROM python:3.12-slim

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends libpq-dev gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements.txt -r requirements-dev.txt

COPY . .

ENV PORT=5000
EXPOSE 5000

# Forma shell (não exec) de propósito: precisa expandir $PORT — o Render
# injeta essa variável com uma porta diferente a cada deploy; localmente
# (docker-compose) ela não é definida e cai no default do ENV acima.
CMD uvicorn app:create_app --factory --host 0.0.0.0 --port ${PORT}
