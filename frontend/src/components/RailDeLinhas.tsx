import { corDaLinha } from "../lib/setorCores";
import type { Setor } from "../types";
import "./RailDeLinhas.css";

interface Props {
  setores: Setor[];
  setorAtivoId: number;
  contagemAtiva: number;
}

// Rail da rede de linhas: mostra todas as linhas (setores) pra dar o contexto
// de rede do "Mapa de Linhas", mas só a linha do próprio atendente é
// navegável e tem contagem — ele não tem acesso às conversas das outras.
export function RailDeLinhas({ setores, setorAtivoId, contagemAtiva }: Props) {
  return (
    <nav className="rail-linhas" aria-label="Linhas (setores)">
      {setores.map((setor) => {
        const ativa = setor.id === setorAtivoId;
        return (
          <div
            key={setor.id}
            className={ativa ? "rail-linhas__item rail-linhas__item--ativa" : "rail-linhas__item"}
            style={{ "--cor-linha": corDaLinha(setor.codigo) } as React.CSSProperties}
          >
            <span className="rail-linhas__traco" aria-hidden="true" />
            <span className="rail-linhas__nome">{setor.nome}</span>
            {ativa && <span className="rail-linhas__contagem dado-tabular">{contagemAtiva}</span>}
          </div>
        );
      })}
    </nav>
  );
}
