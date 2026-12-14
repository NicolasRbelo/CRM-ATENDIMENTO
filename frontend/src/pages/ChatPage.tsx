import { useEffect, useRef, useState, type FormEvent } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api, ApiError } from "../lib/api";
import { useAuth } from "../lib/auth";
import { conectarSocket, desconectarSocket } from "../lib/socket";
import { TransferirModal } from "../components/TransferirModal";
import { StatusWhatsAppBanner } from "../components/StatusWhatsAppBanner";
import { corDaLinha } from "../lib/setorCores";
import { horaCurta } from "../lib/tempo";
import type { ConversaResumo, Mensagem, Setor } from "../types";
import "./ChatPage.css";

export function ChatPage() {
  const { id } = useParams();
  const conversaId = Number(id);
  const navegar = useNavigate();
  const { atendente } = useAuth();

  const [conversa, setConversa] = useState<ConversaResumo | null>(null);
  const [mensagens, setMensagens] = useState<Mensagem[]>([]);
  const [texto, setTexto] = useState("");
  const [enviando, setEnviando] = useState(false);
  const [mostrarTransferir, setMostrarTransferir] = useState(false);
  const [setores, setSetores] = useState<Setor[]>([]);
  const [erroEnvio, setErroEnvio] = useState<string | null>(null);
  const fimDaLista = useRef<HTMLDivElement>(null);
  const inputArquivo = useRef<HTMLInputElement>(null);

  function recarregar() {
    api.get<ConversaResumo>(`/painel/conversas/${conversaId}`).then(setConversa);
    api.get<Mensagem[]>(`/painel/conversas/${conversaId}/mensagens`).then(setMensagens);
  }

  useEffect(() => {
    recarregar();
    api.get<Setor[]>("/painel/setores").then(setSetores);

    const socket = conectarSocket();
    const aoAtualizar = (payload: { conversa_id: number }) => {
      if (payload.conversa_id === conversaId) recarregar();
    };
    socket.on("conversa_atualizada", aoAtualizar);
    return () => {
      socket.off("conversa_atualizada", aoAtualizar);
      desconectarSocket();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [conversaId]);

  useEffect(() => {
    fimDaLista.current?.scrollIntoView({ behavior: "smooth" });
  }, [mensagens]);

  async function aoEnviar(e: FormEvent) {
    e.preventDefault();
    if (!texto.trim()) return;
    setEnviando(true);
    setErroEnvio(null);
    try {
      await api.post(`/painel/conversas/${conversaId}/mensagens`, { texto });
      setTexto("");
      recarregar();
    } catch (erro) {
      setErroEnvio(
        erro instanceof ApiError ? erro.message : "Não foi possível enviar. Tente de novo.",
      );
    } finally {
      setEnviando(false);
    }
  }

  async function aoTransferir(setorId: number) {
    await api.post(`/painel/conversas/${conversaId}/transferir`, { setor_id: setorId });
    setMostrarTransferir(false);
    navegar("/fila");
  }

  async function aoEncerrar() {
    await api.post(`/painel/conversas/${conversaId}/encerrar`);
    navegar("/fila");
  }

  async function aoBloquear() {
    const confirmado = window.confirm(
      "Bloquear este número? A conversa será encerrada e o bot vai ignorar novas mensagens dele.",
    );
    if (!confirmado) return;
    await api.post(`/painel/conversas/${conversaId}/bloquear`);
    navegar("/fila");
  }

  async function aoEscolherArquivo(e: React.ChangeEvent<HTMLInputElement>) {
    const arquivo = e.target.files?.[0];
    e.target.value = "";
    if (!arquivo) return;
    setEnviando(true);
    setErroEnvio(null);
    try {
      const formData = new FormData();
      formData.append("arquivo", arquivo);
      await api.postArquivo(`/painel/conversas/${conversaId}/midia`, formData);
      recarregar();
    } catch (erro) {
      setErroEnvio(
        erro instanceof ApiError ? erro.message : "Não foi possível enviar o arquivo.",
      );
    } finally {
      setEnviando(false);
    }
  }

  if (!conversa || !atendente) return null;

  const podeResponder = conversa.estado === "EM_ATENDIMENTO" && conversa.atendente_id === atendente.id;

  return (
    <div className="chat-pagina" style={{ "--cor-linha": corDaLinha(conversa.setor_codigo) } as React.CSSProperties}>
      <StatusWhatsAppBanner />
      <header className="chat-topo">
        <button type="button" className="chat-voltar" onClick={() => navegar("/fila")}>
          ← Fila
        </button>
        <div className="chat-topo__identidade">
          <strong>{conversa.contato_nome || conversa.contato_telefone}</strong>
          {conversa.empresa_nome && <span className="chat-topo__empresa">{conversa.empresa_nome}</span>}
        </div>
        <div className="chat-topo__acoes">
          <button type="button" className="chat-acao-secundaria" onClick={() => setMostrarTransferir(true)}>
            Transferir
          </button>
          <button type="button" className="chat-acao-perigo" onClick={aoBloquear}>
            Bloquear
          </button>
          <button type="button" className="chat-acao-perigo" onClick={aoEncerrar}>
            Encerrar
          </button>
        </div>
      </header>

      <main className="chat-mensagens">
        {mensagens.length === 0 && (
          <p className="chat-sem-mensagens">Nenhuma mensagem ainda nesta conversa.</p>
        )}
        {mensagens.map((m) => (
          <div
            key={m.id}
            className={
              m.remetente === "CLIENTE" ? "balao balao--cliente" : "balao balao--equipe"
            }
          >
            {m.documento_url && m.tipo === "IMAGEM" && (
              <a href={m.documento_url} target="_blank" rel="noreferrer" className="balao__imagem-link">
                <img src={m.documento_url} alt={m.documento_nome ?? "imagem"} className="balao__imagem" />
              </a>
            )}
            {m.documento_url && m.tipo !== "IMAGEM" && (
              <a href={m.documento_url} target="_blank" rel="noreferrer" className="balao__documento">
                📎 {m.documento_nome ?? "arquivo"}
              </a>
            )}
            {m.corpo && <p className="balao__texto">{m.corpo}</p>}
            <span className="balao__hora dado-tabular">{horaCurta(m.criado_em)}</span>
          </div>
        ))}
        <div ref={fimDaLista} />
      </main>

      {podeResponder ? (
        <div className="chat-compositor-area">
          {erroEnvio && <p className="chat-erro-envio">{erroEnvio}</p>}
          <form className="chat-compositor" onSubmit={aoEnviar}>
            <input
              ref={inputArquivo}
              type="file"
              className="chat-compositor__arquivo-oculto"
              onChange={aoEscolherArquivo}
            />
            <button
              type="button"
              className="chat-compositor__anexar"
              onClick={() => inputArquivo.current?.click()}
              disabled={enviando}
              aria-label="Anexar imagem ou documento"
              title="Anexar imagem ou documento"
            >
              📎
            </button>
            <input
              type="text"
              value={texto}
              onChange={(e) => setTexto(e.target.value)}
              placeholder="Escreva uma resposta…"
              autoFocus
            />
            <button type="submit" disabled={enviando || !texto.trim()}>
              Enviar
            </button>
          </form>
        </div>
      ) : (
        <p className="chat-somente-leitura">
          {conversa.estado === "ENCERRADO" ? "Conversa encerrada." : "Esta conversa está com outro atendente."}
        </p>
      )}

      {mostrarTransferir && (
        <TransferirModal
          setores={setores}
          setorAtualId={conversa.setor_id}
          aoEscolher={aoTransferir}
          aoFechar={() => setMostrarTransferir(false)}
        />
      )}
    </div>
  );
}
