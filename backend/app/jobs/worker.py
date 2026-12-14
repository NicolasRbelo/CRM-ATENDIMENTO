"""Entrypoint do worker RQ. Diferente do processo web (FastAPI/uvicorn), o
worker não tem nenhum "app" para inicializar engine/Redis/Socket.IO — por isso
fazemos isso aqui, antes de começar a processar jobs.

Uso (já é o CMD do serviço `worker` no docker-compose):
    python -m app.jobs.worker
"""

from redis import Redis
from rq import Queue, Worker

from app.config import Settings
from app.db import init_engine
from app.extensions import init_redis, init_socketio_emitter

if __name__ == "__main__":
    init_engine(Settings.DATABASE_URL)
    init_redis(Settings.REDIS_URL)
    init_socketio_emitter(Settings.REDIS_URL)

    conn = Redis.from_url(Settings.REDIS_URL)
    worker = Worker([Queue("whatsapp", connection=conn)], connection=conn)
    worker.work()
