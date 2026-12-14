import type { Setor } from "../types";
import { corDaLinha } from "../lib/setorCores";
import "./TransferirModal.css";

interface Props {
  setores: Setor[];
  setorAtualId: number | null;
  aoEscolher: (setorId: number) => void;
  aoFechar: () => void;
}

export function TransferirModal({ setores, setorAtualId, aoEscolher, aoFechar }: Props) {
  return (
    <div className="transferir-modal__fundo" onClick={aoFechar}>
      <div className="transferir-modal" onClick={(e) => e.stopPropagation()}>
        <h2 className="transferir-modal__titulo">Transferir para qual linha?</h2>
        <p className="transferir-modal__ajuda">
          A conversa volta pra fila do setor escolhido.
        </p>
        <div className="transferir-modal__lista">
          {setores
            .filter((s) => s.id !== setorAtualId)
            .map((setor) => (
              <button
                key={setor.id}
                type="button"
                className="transferir-modal__item"
                style={{ "--cor-linha": corDaLinha(setor.codigo) } as React.CSSProperties}
                onClick={() => aoEscolher(setor.id)}
              >
                <span className="transferir-modal__traco" aria-hidden="true" />
                {setor.nome}
              </button>
            ))}
        </div>
        <button type="button" className="transferir-modal__cancelar" onClick={aoFechar}>
          Cancelar
        </button>
      </div>
    </div>
  );
}
