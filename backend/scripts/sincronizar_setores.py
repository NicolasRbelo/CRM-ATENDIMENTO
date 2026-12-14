"""Garante que todo setor em SETORES_PADRAO existe no banco — insere só os
que faltam, sem tocar nos já existentes. Útil depois de adicionar um setor
novo em app/models/setor.py num banco que já passou pelo seed (seeds/seed_dev
é pulado inteiro se já houver qualquer setor, então não serve pra isso).

Uso:
    docker compose exec backend python -m scripts.sincronizar_setores
"""

from app.config import Settings
from app.db import get_session_factory, init_engine
from app.models.setor import SETORES_PADRAO, Setor

HORARIO_COMERCIAL = {
    "seg": ["08:00", "18:00"],
    "ter": ["08:00", "18:00"],
    "qua": ["08:00", "18:00"],
    "qui": ["08:00", "18:00"],
    "sex": ["08:00", "17:00"],
    "sab": None,
    "dom": None,
}


def main() -> None:
    init_engine(Settings.DATABASE_URL)
    db = get_session_factory()()
    try:
        existentes = {s.codigo for s in db.query(Setor).all()}
        proxima_ordem = db.query(Setor).count()
        criados = []
        for dados in SETORES_PADRAO:
            if dados["codigo"] in existentes:
                continue
            db.add(
                Setor(
                    codigo=dados["codigo"],
                    nome=dados["nome"],
                    especial=dados["especial"],
                    ordem=proxima_ordem,
                    horarios=HORARIO_COMERCIAL,
                )
            )
            criados.append(dados["codigo"])
            proxima_ordem += 1
        db.commit()
        print(f"Setores criados: {criados or '(nenhum — já estava tudo sincronizado)'}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
