import unicodedata

from app.models.setor import Setor

_OPCAO_FAQ_NOME = "perguntas frequentes"


def montar_texto_menu(setores: list[Setor], tem_faq: bool = False) -> str:
    linhas = ["Escolha uma opção digitando o número ou o nome do setor:"]
    for i, setor in enumerate(setores, start=1):
        linhas.append(f"{i}. {setor.nome}")
    if tem_faq:
        linhas.append(f"{len(setores) + 1}. Perguntas frequentes")
    return "\n".join(linhas)


def normalizar_texto(texto: str) -> str:
    texto = texto.strip().lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


def interpretar_escolha(resposta: str, setores: list[Setor]) -> Setor | None:
    resposta_normalizada = normalizar_texto(resposta)

    if resposta_normalizada.isdigit():
        indice = int(resposta_normalizada) - 1
        if 0 <= indice < len(setores):
            return setores[indice]
        return None

    for setor in setores:
        if normalizar_texto(setor.nome) == resposta_normalizada:
            return setor
    return None


def eh_opcao_faq(resposta: str, setores: list[Setor]) -> bool:
    resposta_normalizada = normalizar_texto(resposta)
    if resposta_normalizada == str(len(setores) + 1):
        return True
    return resposta_normalizada == _OPCAO_FAQ_NOME
