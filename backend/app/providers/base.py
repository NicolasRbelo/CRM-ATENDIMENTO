from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass
class EventoWhatsApp:
    """Evento recebido já normalizado — nada no bot conhece o formato do provedor."""

    message_id: str
    telefone: str
    tipo: str  # "texto", "imagem", "documento", "audio", "video"
    texto: str | None
    midia_referencia: str | None  # opaco: passar de volta para baixar_midia()
    nome_contato: str | None
    recebido_em: datetime


@dataclass
class MidiaBaixada:
    conteudo: bytes
    mimetype: str
    nome_sugerido: str


@dataclass
class StatusConexao:
    """Status da sessão do WhatsApp no provedor — não é uma mensagem.

    Dispara em eventos como `connection.update` (Evolution API): a rede caiu,
    o WhatsApp desconectou/bloqueou o número, ou a sessão reconectou.
    """

    estado: str  # "aberta", "conectando", "fechada", "desconhecido"
    motivo: str | None  # detalhe técnico cru do provedor, nunca conteúdo de mensagem


class ProvedorWhatsApp(ABC):
    """Interface que isola o bot e o painel do provedor de WhatsApp concreto.

    Nenhum outro módulo deve falar com a Evolution Go (ou qualquer provedor)
    diretamente. Para trocar de provedor (ex: WhatsApp Cloud API oficial),
    crie outra implementação desta interface — o resto da aplicação não muda.
    """

    @abstractmethod
    def enviar_texto(self, telefone: str, texto: str) -> str:
        """Envia uma mensagem de texto. Retorna o message_id do provedor."""

    @abstractmethod
    def enviar_midia(
        self, telefone: str, conteudo: bytes, mimetype: str, legenda: str | None = None
    ) -> str:
        """Envia uma mídia. Retorna o message_id do provedor."""

    @abstractmethod
    def baixar_midia(self, midia_referencia: str) -> MidiaBaixada:
        """Baixa o conteúdo binário de uma mídia recebida."""

    @abstractmethod
    def normalizar_evento_recebido(
        self, payload: dict, token_recebido: str
    ) -> EventoWhatsApp | None:
        """Converte o payload bruto do webhook num EventoWhatsApp canônico.

        Levanta TokenInvalidoError se `token_recebido` não corresponder ao
        configurado. Retorna None para eventos que não interessam ao bot
        (ex: confirmação de mensagem enviada por nós mesmos).
        """

    @abstractmethod
    def normalizar_evento_status(
        self, payload: dict, token_recebido: str
    ) -> StatusConexao | None:
        """Converte um evento de status de conexão (ex: `connection.update`)
        num StatusConexao canônico.

        Levanta TokenInvalidoError se `token_recebido` não corresponder ao
        configurado. Retorna None para qualquer payload que não seja desse
        tipo (ex: mensagem recebida).
        """


class TokenInvalidoError(Exception):
    pass


class ProvedorError(Exception):
    pass
