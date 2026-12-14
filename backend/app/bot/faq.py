from app.bot.menu import normalizar_texto
from app.models.faq import Faq

OPCAO_VOLTAR = "0"


def montar_texto_faq(faqs: list[Faq]) -> str:
    linhas = ["Perguntas frequentes — digite o número da pergunta:"]
    for i, faq in enumerate(faqs, start=1):
        linhas.append(f"{i}. {faq.pergunta}")
    linhas.append(f"{OPCAO_VOLTAR}. Voltar ao menu anterior")
    return "\n".join(linhas)


def interpretar_escolha_faq(resposta: str, faqs: list[Faq]) -> Faq | None:
    resposta_normalizada = normalizar_texto(resposta)
    if not resposta_normalizada.isdigit():
        return None
    indice = int(resposta_normalizada) - 1
    if 0 <= indice < len(faqs):
        return faqs[indice]
    return None


def eh_opcao_voltar(resposta: str) -> bool:
    return normalizar_texto(resposta) == OPCAO_VOLTAR
