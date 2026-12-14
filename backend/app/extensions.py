import json
from datetime import datetime, timezone

import socketio
from redis import Redis
from rq import Queue

_redis_conn: Redis | None = None
_whatsapp_queue: Queue | None = None
_emit_sio: socketio.Server | None = None

_STATUS_WHATSAPP_KEY = "whatsapp:status"


def init_redis(redis_url: str) -> None:
    global _redis_conn, _whatsapp_queue
    _redis_conn = Redis.from_url(redis_url)
    _whatsapp_queue = Queue("whatsapp", connection=_redis_conn)


def get_redis_conn() -> Redis:
    if _redis_conn is None:
        raise RuntimeError("Redis não inicializado. Chame init_redis().")
    return _redis_conn


def set_redis_for_tests(conn: Redis) -> None:
    """Permite que os testes injetem um Redis fakeredis sem rodar init_redis()."""
    global _redis_conn
    _redis_conn = conn


def salvar_status_whatsapp(estado: str, motivo: str | None) -> None:
    """Guarda o status mais recente da sessão do WhatsApp (Redis — mesma
    instância usada pela fila), pra quem abrir o painel depois do evento
    ainda ver o estado atual, não só quem estava conectado via socket na hora.
    """
    corpo = {
        "estado": estado,
        "motivo": motivo,
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
    }
    get_redis_conn().set(_STATUS_WHATSAPP_KEY, json.dumps(corpo))


def obter_status_whatsapp() -> dict | None:
    bruto = get_redis_conn().get(_STATUS_WHATSAPP_KEY)
    if not bruto:
        return None
    return json.loads(bruto)


def get_whatsapp_queue() -> Queue:
    if _whatsapp_queue is None:
        raise RuntimeError("Fila não inicializada. Chame init_redis().")
    return _whatsapp_queue


def set_queue_for_tests(queue: Queue) -> None:
    """Permite que os testes injetem uma fila fakeredis/síncrona."""
    global _whatsapp_queue
    _whatsapp_queue = queue


def init_socketio_emitter(redis_url: str) -> None:
    """Emissor Socket.IO "write-only": usado pelo processo do worker (que não
    serve conexões, só publica eventos) para notificar o painel em tempo real.
    Funciona porque o processo web (app/__init__.py) usa um AsyncServer com o
    mesmo Redis como client_manager — o pub/sub do Redis liga os dois processos.
    """
    global _emit_sio
    _emit_sio = socketio.Server(client_manager=socketio.RedisManager(redis_url), write_only=True)


def emit_evento(nome: str, dados: dict, room: str | None = None, namespace: str = "/painel") -> None:
    if _emit_sio is None:
        return  # modo teste, ou emissor não inicializado — no-op
    _emit_sio.emit(nome, dados, room=room, namespace=namespace)
