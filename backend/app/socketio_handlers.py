import jwt
import socketio

from app.db import get_session_factory
from app.models.atendente import Atendente
from app.security import decodificar_token


def registrar_handlers(sio: socketio.AsyncServer) -> None:
    @sio.event(namespace="/painel")
    async def connect(sid, environ, auth):
        token = (auth or {}).get("token")
        if not token:
            return False

        try:
            atendente_id = decodificar_token(token)
        except jwt.PyJWTError:
            return False

        db = get_session_factory()()
        try:
            atendente = db.query(Atendente).filter_by(id=atendente_id, ativo=True).first()
        finally:
            db.close()

        if atendente is None:
            return False

        await sio.save_session(sid, {"setor_id": atendente.setor_id}, namespace="/painel")
        await sio.enter_room(sid, f"setor-{atendente.setor_id}", namespace="/painel")
        return True
