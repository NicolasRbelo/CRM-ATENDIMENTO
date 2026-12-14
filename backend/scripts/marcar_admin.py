"""Marca um atendente existente como admin do painel (único jeito de acessar
a aba "Conectar número" de reconexão de emergência do WhatsApp — ver
app/api/deps.py::get_atendente_admin). Não existe UI pra isso de propósito:
promover alguém a admin é uma decisão de negócio, não uma ação de rotina do
painel.

Uso:
    docker compose exec backend python -m scripts.marcar_admin ana.fiscal@escritorio.com.br
"""

import sys

from app.config import Settings
from app.db import get_session_factory, init_engine
from app.models.atendente import Atendente


def main() -> None:
    if len(sys.argv) != 2:
        print("Uso: python -m scripts.marcar_admin <email>")
        raise SystemExit(1)

    email = sys.argv[1]
    init_engine(Settings.DATABASE_URL)
    db = get_session_factory()()
    try:
        atendente = db.query(Atendente).filter_by(email=email).first()
        if atendente is None:
            print(f"Nenhum atendente com o e-mail {email!r}.")
            raise SystemExit(1)
        atendente.is_admin = True
        db.commit()
        print(f"{atendente.nome} ({email}) agora é admin do painel.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
