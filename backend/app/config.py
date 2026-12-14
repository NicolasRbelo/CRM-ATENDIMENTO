import os

from dotenv import load_dotenv

# Garante que `DATABASE_URL`/etc estejam disponíveis mesmo quando um script é
# chamado direto (ex: `python -m alembic`, `python -m seeds.seed_dev`) fora do
# docker-compose, que já injeta o .env via `env_file`.
load_dotenv()


class Settings:
    TESTING = False

    DATABASE_URL = os.environ.get("DATABASE_URL", "sqlite:///dev.db")

    APP_SECRET_KEY = os.environ.get("APP_SECRET_KEY", "dev-insecure-key")
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-insecure-jwt-key")

    REDIS_URL = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

    EVOLUTION_BASE_URL = os.environ.get("EVOLUTION_BASE_URL", "http://evolution-go:8080")
    EVOLUTION_API_KEY = os.environ.get("EVOLUTION_API_KEY", "")
    EVOLUTION_INSTANCE_NAME = os.environ.get("EVOLUTION_INSTANCE_NAME", "botfiscal")

    WEBHOOK_SECRET_TOKEN = os.environ.get("WEBHOOK_SECRET_TOKEN", "")

    # Storage (Supabase, S3-compatible) — bucket criado manualmente no painel
    # do Supabase; endpoint/região vêm de Storage > Settings > S3 Connection.
    SUPABASE_S3_ENDPOINT = os.environ.get("SUPABASE_S3_ENDPOINT", "")
    SUPABASE_S3_ACCESS_KEY = os.environ.get("SUPABASE_S3_ACCESS_KEY", "")
    SUPABASE_S3_SECRET_KEY = os.environ.get("SUPABASE_S3_SECRET_KEY", "")
    SUPABASE_S3_REGION = os.environ.get("SUPABASE_S3_REGION", "us-east-1")
    SUPABASE_STORAGE_BUCKET = os.environ.get("SUPABASE_STORAGE_BUCKET", "documentos")

    TIMEZONE = os.environ.get("TZ", "America/Sao_Paulo")


class TestSettings(Settings):
    TESTING = True
    # SQLite em memória por padrão: os modelos usam só tipos portáveis (sem
    # ENUM/UUID nativos do Postgres), então os testes não precisam de infra
    # extra. Para rodar contra Postgres real (paridade com o Supabase), defina
    # TEST_DATABASE_URL.
    DATABASE_URL = os.environ.get("TEST_DATABASE_URL", "sqlite:///:memory:")
    WEBHOOK_SECRET_TOKEN = "test-webhook-token"
