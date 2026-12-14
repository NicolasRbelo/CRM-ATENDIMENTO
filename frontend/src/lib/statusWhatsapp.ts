import { useEffect, useState } from "react";
import { api } from "./api";
import { conectarSocket } from "./socket";

export type StatusWhatsApp = {
  estado: "aberta" | "conectando" | "fechada" | "desconhecido";
  motivo: string | null;
};

const STATUS_INICIAL: StatusWhatsApp = { estado: "desconhecido", motivo: null };

/** Status da sessão do WhatsApp no provedor — atualiza sozinho via socket
 * quando a rede cai ou o número é desconectado/bloqueado (e quando reconecta).
 * Não gerencia o ciclo de vida do socket: a página (FilaPage/ChatPage) que já
 * chama conectarSocket()/desconectarSocket() continua responsável por isso.
 */
export function useStatusWhatsApp(): StatusWhatsApp {
  const [status, setStatus] = useState<StatusWhatsApp>(STATUS_INICIAL);

  useEffect(() => {
    api
      .get<StatusWhatsApp & { atualizado_em: string | null }>("/painel/status-whatsapp")
      .then(setStatus)
      .catch(() => {
        /* se a checagem inicial falhar, o socket ainda pode atualizar depois */
      });

    const socket = conectarSocket();
    const aoAtualizar = (payload: StatusWhatsApp) => setStatus(payload);
    socket.on("whatsapp_status", aoAtualizar);
    return () => {
      socket.off("whatsapp_status", aoAtualizar);
    };
  }, []);

  return status;
}
