import { useStatusWhatsApp } from "../lib/statusWhatsapp";
import "./StatusWhatsAppBanner.css";

export function StatusWhatsAppBanner() {
  const status = useStatusWhatsApp();

  if (status.estado === "fechada") {
    return (
      <div className="aviso-whatsapp aviso-whatsapp--erro" role="alert">
        <span className="aviso-whatsapp__ponto" aria-hidden="true" />
        <span>
          Conexão com o WhatsApp caiu — pode ser a rede ou o número ter sido desconectado.
          Mensagens não estão sendo enviadas nem recebidas até reconectar.
        </span>
      </div>
    );
  }

  if (status.estado === "conectando") {
    return (
      <div className="aviso-whatsapp aviso-whatsapp--atencao" role="status">
        <span className="aviso-whatsapp__ponto" aria-hidden="true" />
        <span>Reconectando ao WhatsApp…</span>
      </div>
    );
  }

  return null;
}
