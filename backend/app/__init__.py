import socketio
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import Settings
from app.db import init_engine
from app.extensions import init_redis


def create_app(settings: type[Settings] = Settings) -> FastAPI:
    app = FastAPI(title="Bot-Fiscal")
    app.state.settings = settings

    # Painel (React) roda em origem separada (porta do Vite em dev, domínio
    # próprio depois). Sem cookies/sessão — só Bearer token — então liberar
    # geral não expõe credenciais de terceiros.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/")
    def raiz() -> dict:
        # Sem rota nenhuma em "/" antes disso, o health check do Render (e
        # qualquer outro monitor simples) batia aqui e recebia 404 — o deploy
        # nunca ficava "live" mesmo com o app respondendo normal nas outras rotas.
        return {"status": "ok", "app": "Bot-Fiscal"}

    if not settings.TESTING:
        init_engine(settings.DATABASE_URL)
        init_redis(settings.REDIS_URL)

    from app.api.auth import router as auth_router
    from app.api.painel import router as painel_router
    from app.webhooks.whatsapp import router as webhooks_router

    app.include_router(webhooks_router)
    app.include_router(auth_router)
    app.include_router(painel_router)

    # Servidor Socket.IO assíncrono. Em produção usa Redis como
    # client_manager, para receber os emits que o worker RQ publica de outro
    # processo (ver app/extensions.py::emit_evento) e para o próprio painel
    # notificar outros atendentes em tempo real (ver app/api/painel.py).
    sio = socketio.AsyncServer(
        async_mode="asgi",
        cors_allowed_origins="*",
        client_manager=None if settings.TESTING else socketio.AsyncRedisManager(settings.REDIS_URL),
    )
    app.state.sio = sio
    app.mount("/socket.io", socketio.ASGIApp(sio))

    from app.socketio_handlers import registrar_handlers

    registrar_handlers(sio)

    return app
