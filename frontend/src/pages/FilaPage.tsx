import { useEffect, useState, useCallback } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api } from "../lib/api";
import { useAuth } from "../lib/auth";
import { conectarSocket, desconectarSocket } from "../lib/socket";
import { corDaLinha } from "../lib/setorCores";
import { EstacaoCard } from "../components/EstacaoCard";
import { RailDeLinhas } from "../components/RailDeLinhas";
import { RodapeLicenca } from "../components/RodapeLicenca";
import { StatusWhatsAppBanner } from "../components/StatusWhatsAppBanner";
import type { ConversaResumo, Setor } from "../types";
import "./FilaPage.css";

type Aba = "fila" | "minhas";

export function FilaPage() {
  const { atendente, sair } = useAuth();
  const navegar = useNavigate();
  const [aba, setAba] = useState<Aba>("fila");
  const [fila, setFila] = useState<ConversaResumo[]>([]);
  const [minhas, setMinhas] = useState<ConversaResumo[]>([]);
  const [setores, setSetores] = useState<Setor[]>([]);
  const [carregando, setCarregando] = useState(true);

  const recarregar = useCallback(() => {
    Promise.all([
      api.get<ConversaResumo[]>("/painel/fila"),
      api.get<ConversaResumo[]>("/painel/minhas-conversas"),
    ])
      .then(([filaResp, minhasResp]) => {
        setFila(filaResp);
        setMinhas(minhasResp);
      })
      .finally(() => setCarregando(false));
  }, []);

  useEffect(() => {
    recarregar();
    api.get<Setor[]>("/painel/setores").then(setSetores);

    const socket = conectarSocket();
    socket.on("conversa_atualizada", recarregar);
    return () => {
      socket.off("conversa_atualizada", recarregar);
      desconectarSocket();
    };
  }, [recarregar]);

  async function assumir(conversaId: number) {
    await api.post(`/painel/conversas/${conversaId}/assumir`);
    navegar(`/conversas/${conversaId}`);
  }

  if (!atendente) return null;

  const lista = aba === "fila" ? fila : minhas;

  return (
    <div className="fila-pagina">
      <StatusWhatsAppBanner />
      <header className="fila-topo">
        <div className="fila-topo__marca">
          <span className="fila-topo__nome-produto">Bot-Fiscal</span>
          <span
            className="fila-topo__linha-mobile"
            style={{ "--cor-linha": corDaLinha(atendente.setor_codigo) } as React.CSSProperties}
          >
            <span className="fila-topo__linha-mobile-traco" aria-hidden="true" />
            {atendente.setor_nome}
          </span>
        </div>
        <div className="fila-topo__usuario">
          <Link to="/faqs" className="fila-topo__link">
            Perguntas frequentes
          </Link>
          {atendente.is_admin && (
            <Link to="/conectar-numero" className="fila-topo__link">
              Conectar número
            </Link>
          )}
          <span>{atendente.nome}</span>
          <button type="button" className="fila-topo__sair" onClick={sair}>
            Sair
          </button>
        </div>
      </header>

      <div className="fila-corpo">
        <RailDeLinhas
          setores={setores}
          setorAtivoId={atendente.setor_id}
          contagemAtiva={fila.length + minhas.length}
        />

        <div className="fila-conteudo">
          <nav className="fila-abas">
            <button
              type="button"
              className={aba === "fila" ? "fila-aba fila-aba--ativa" : "fila-aba"}
              onClick={() => setAba("fila")}
            >
              Na fila <span className="dado-tabular">({fila.length})</span>
            </button>
            <button
              type="button"
              className={aba === "minhas" ? "fila-aba fila-aba--ativa" : "fila-aba"}
              onClick={() => setAba("minhas")}
            >
              Em atendimento <span className="dado-tabular">({minhas.length})</span>
            </button>
          </nav>

          <main className="fila-lista">
            {carregando && <p className="fila-vazio">Carregando…</p>}
            {!carregando && lista.length === 0 && (
              <p className="fila-vazio">
                {aba === "fila" ? "Nenhuma conversa na fila agora." : "Você não tem conversas em atendimento."}
              </p>
            )}
            {lista.map((conversa) => (
              <EstacaoCard
                key={conversa.id}
                conversa={conversa}
                codigoSetor={atendente.setor_codigo}
                acaoLabel={aba === "fila" ? "Assumir" : "Abrir"}
                aoAcionar={() =>
                  aba === "fila" ? assumir(conversa.id) : navegar(`/conversas/${conversa.id}`)
                }
              />
            ))}
          </main>
        </div>
      </div>

      <RodapeLicenca />
    </div>
  );
}
