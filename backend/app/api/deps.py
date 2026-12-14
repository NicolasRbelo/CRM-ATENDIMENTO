import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models.atendente import Atendente
from app.security import decodificar_token

_bearer = HTTPBearer()


def get_atendente_atual(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer),
    db: Session = Depends(get_db),
) -> Atendente:
    try:
        atendente_id = decodificar_token(credentials.credentials)
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="token inválido ou expirado") from None

    atendente = db.query(Atendente).filter_by(id=atendente_id, ativo=True).first()
    if atendente is None:
        raise HTTPException(status_code=401, detail="atendente não encontrado")
    return atendente


def get_atendente_admin(
    atendente: Atendente = Depends(get_atendente_atual),
) -> Atendente:
    if not atendente.is_admin:
        raise HTTPException(status_code=403, detail="ação restrita a administradores")
    return atendente
