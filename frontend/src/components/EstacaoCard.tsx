import type { ConversaResumo } from "../types";
import { corDaLinha } from "../lib/setorCores";
import { tempoRelativo } from "../lib/tempo";
import "./EstacaoCard.css";

interface Props {
  conversa: ConversaResumo;
  codigoSetor: string | null;
  acaoLabel: string;
  aoAcionar: () => void;
  mostrarAvisoResponsavel?: string;
}

export function EstacaoCard({ conversa, codigoSetor, acaoLabel, aoAcionar, mostrarAvisoResponsavel }: Props) {
  const nome = conversa.contato_nome || conversa.contato_telefone;

  return (
    <div className="estacao" style={{ "--cor-linha": corDaLinha(codigoSetor) } as React.CSSProperties}>
      <span className="estacao__marcador" aria-hidden="true" />
      <div className="estacao__corpo">
        <div className="estacao__linha-principal">
          <span className="estacao__nome">{nome}</span>
          {conversa.empresa_nome && <span className="estacao__empresa">· {conversa.empresa_nome}</span>}
        </div>
        {conversa.ultima_mensagem && <div className="estacao__preview">{conversa.ultima_mensagem}</div>}
      </div>
      <div className="estacao__meta">
        {mostrarAvisoResponsavel && (
          <span className="estacao__aviso-responsavel">responsável: {mostrarAvisoResponsavel} (offline)</span>
        )}
        <span className="estacao__tempo dado-tabular">{tempoRelativo(conversa.criado_em)}</span>
      </div>
      <button type="button" className="estacao__acao" onClick={aoAcionar}>
        {acaoLabel}
      </button>
    </div>
  );
}
