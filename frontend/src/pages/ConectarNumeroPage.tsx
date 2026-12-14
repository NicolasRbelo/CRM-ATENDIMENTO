import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../lib/api";
import { useStatusWhatsApp } from "../lib/statusWhatsapp";
import type { QrCode } from "../types";
import "./ConectarNumeroPage.css";

function descricaoEstado(estado: string): string {
  switch (estado) {
    case "aberta":
      return "Conectado";
    case "conectando":
      return "Conectando…";
    case "fechada":
      return "Desconectado";
    default:
      return "Desconhecido";
  }
}

export function ConectarNumeroPage() {
  const navegar = useNavigate();
  const status = useStatusWhatsApp();
  const [qrcode, setQrcode] = useState<string | null>(null);
  const [carregando, setCarregando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  async function gerarQrCode() {
    setCarregando(true);
    setErro(null);
    setQrcode(null);
    try {
      const resposta = await api.get<QrCode>("/painel/whatsapp/qrcode");
      setQrcode(resposta.qrcode_base64);
      if (!resposta.qrcode_base64) {
        setErro("A Evolution API não retornou um QR code — o número já pode estar conectado.");
      }
    } catch (erro) {
      setErro(erro instanceof ApiError ? erro.message : "Não foi possível gerar o QR code.");
    } finally {
      setCarregando(false);
    }
  }

  return (
    <div className="conectar-pagina">
      <header className="conectar-topo">
        <button type="button" className="conectar-voltar" onClick={() => navegar("/fila")}>
          ← Fila
        </button>
        <strong>Conectar número (emergência)</strong>
      </header>

      <main className="conectar-corpo">
        <p className="conectar-aviso">
          Use isso só se o número atual caiu ou foi bloqueado pelo WhatsApp. Gerar um QR code
          reconecta a instância — se o número atual ainda estiver funcionando, isso pode
          interromper a sessão dele.
        </p>

        <p className={`conectar-status conectar-status--${status.estado}`}>
          Status atual: <strong>{descricaoEstado(status.estado)}</strong>
          {status.motivo && <span className="conectar-status__motivo"> ({status.motivo})</span>}
        </p>

        <button
          type="button"
          className="conectar-gerar"
          onClick={gerarQrCode}
          disabled={carregando}
        >
          {carregando ? "Gerando…" : "Gerar QR code"}
        </button>

        {erro && <p className="conectar-erro">{erro}</p>}

        {qrcode && (
          <div className="conectar-qrcode">
            <img
              src={`data:image/png;base64,${qrcode}`}
              alt="QR code para pareamento do WhatsApp"
            />
            <p>
              Abra o WhatsApp do número novo em <strong>Aparelhos conectados → Conectar um
              aparelho</strong> e escaneie em até ~30 segundos.
            </p>
          </div>
        )}
      </main>
    </div>
  );
}
