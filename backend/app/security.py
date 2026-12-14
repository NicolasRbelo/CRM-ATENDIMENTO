from datetime import datetime, timedelta, timezone

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.config import Settings

_ph = PasswordHasher()

JWT_ALGORITHM = "HS256"
JWT_EXPIRA_HORAS = 12


def hash_senha(senha: str) -> str:
    return _ph.hash(senha)


def verificar_senha(senha: str, senha_hash: str) -> bool:
    try:
        return _ph.verify(senha_hash, senha)
    except VerifyMismatchError:
        return False


def criar_token(atendente_id: int) -> str:
    agora = datetime.now(timezone.utc)
    payload = {
        "sub": str(atendente_id),
        "iat": agora,
        "exp": agora + timedelta(hours=JWT_EXPIRA_HORAS),
    }
    return jwt.encode(payload, Settings.JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)


def decodificar_token(token: str) -> int:
    """Retorna o id do atendente. Levanta jwt.PyJWTError se inválido/expirado."""
    payload = jwt.decode(token, Settings.JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
    return int(payload["sub"])
