import "./RodapeLicenca.css";

// Requisito de licença da Evolution API (Apache 2.0 com condição adicional):
// manter um aviso visível de que o sistema usa Evolution API. Ver CLAUDE.md.
export function RodapeLicenca() {
  return (
    <footer className="rodape-licenca">
      Bot-Fiscal · atendimento via WhatsApp com{" "}
      <a href="https://doc.evolution-api.com" target="_blank" rel="noreferrer">
        Evolution API
      </a>
    </footer>
  );
}
