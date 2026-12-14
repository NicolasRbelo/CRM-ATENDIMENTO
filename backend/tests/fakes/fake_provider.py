from app.providers.base import MidiaBaixada
from app.providers.evolution_api import EvolutionApiProvider


class FakeProvedorWhatsApp(EvolutionApiProvider):
    """Reusa o parsing/validação reais do EvolutionApiProvider (normalizar_evento_recebido),
    mas sem rede: enviar_texto/enviar_midia/baixar_midia só registram chamadas em memória.
    """

    def __init__(self, webhook_secret_token: str = "test-webhook-token") -> None:
        super().__init__(
            base_url="http://fake-evolution",
            api_key="fake-key",
            instance_name="fake-instance",
            webhook_secret_token=webhook_secret_token,
        )
        self.textos_enviados: list[tuple[str, str]] = []
        self.midias_enviadas: list[tuple[str, bytes, str]] = []
        self.midia_para_retornar = MidiaBaixada(
            conteudo=b"conteudo-fake",
            mimetype="application/pdf",
            nome_sugerido="arquivo.pdf",
        )
        self.qrcode_para_retornar: str | None = "ZmFrZS1xcmNvZGU="
        self.webhook_url_solicitado: str | None = None
        self._contador_msg_id = 0

    def _proximo_id(self) -> str:
        self._contador_msg_id += 1
        return f"fake-out-{self._contador_msg_id}"

    def enviar_texto(self, telefone: str, texto: str) -> str:
        self.textos_enviados.append((telefone, texto))
        return self._proximo_id()

    def enviar_midia(self, telefone, conteudo, mimetype, legenda=None) -> str:
        self.midias_enviadas.append((telefone, conteudo, mimetype))
        return self._proximo_id()

    def baixar_midia(self, midia_referencia: str) -> MidiaBaixada:
        return self.midia_para_retornar

    def obter_qrcode_pareamento(self, webhook_url: str) -> str | None:
        self.webhook_url_solicitado = webhook_url
        return self.qrcode_para_retornar
