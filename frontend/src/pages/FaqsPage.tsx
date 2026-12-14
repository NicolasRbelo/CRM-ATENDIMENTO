import { useEffect, useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api, ApiError } from "../lib/api";
import type { Faq } from "../types";
import "./FaqsPage.css";

export function FaqsPage() {
  const navegar = useNavigate();
  const [faqs, setFaqs] = useState<Faq[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [novaPergunta, setNovaPergunta] = useState("");
  const [novaResposta, setNovaResposta] = useState("");
  const [salvando, setSalvando] = useState(false);
  const [editandoId, setEditandoId] = useState<number | null>(null);
  const [edicaoPergunta, setEdicaoPergunta] = useState("");
  const [edicaoResposta, setEdicaoResposta] = useState("");

  function recarregar() {
    api
      .get<Faq[]>("/painel/faqs")
      .then(setFaqs)
      .finally(() => setCarregando(false));
  }

  useEffect(() => {
    recarregar();
  }, []);

  async function aoAdicionar(e: FormEvent) {
    e.preventDefault();
    if (!novaPergunta.trim() || !novaResposta.trim()) return;
    setSalvando(true);
    setErro(null);
    try {
      await api.post("/painel/faqs", {
        pergunta: novaPergunta.trim(),
        resposta: novaResposta.trim(),
        ordem: faqs.length,
      });
      setNovaPergunta("");
      setNovaResposta("");
      recarregar();
    } catch (erro) {
      setErro(erro instanceof ApiError ? erro.message : "Não foi possível salvar.");
    } finally {
      setSalvando(false);
    }
  }

  function iniciarEdicao(faq: Faq) {
    setEditandoId(faq.id);
    setEdicaoPergunta(faq.pergunta);
    setEdicaoResposta(faq.resposta);
  }

  async function salvarEdicao(id: number) {
    if (!edicaoPergunta.trim() || !edicaoResposta.trim()) return;
    await api.put(`/painel/faqs/${id}`, {
      pergunta: edicaoPergunta.trim(),
      resposta: edicaoResposta.trim(),
    });
    setEditandoId(null);
    recarregar();
  }

  async function alternarAtivo(faq: Faq) {
    await api.put(`/painel/faqs/${faq.id}`, { ativo: !faq.ativo });
    recarregar();
  }

  async function remover(id: number) {
    const confirmado = window.confirm("Remover esta pergunta frequente?");
    if (!confirmado) return;
    await api.delete(`/painel/faqs/${id}`);
    recarregar();
  }

  return (
    <div className="faqs-pagina">
      <header className="faqs-topo">
        <button type="button" className="faqs-voltar" onClick={() => navegar("/fila")}>
          ← Fila
        </button>
        <strong>Perguntas frequentes</strong>
      </header>

      <main className="faqs-corpo">
        <p className="faqs-explicacao">
          O cliente vê essas perguntas como uma opção no menu do bot (autoatendimento) e recebe a
          resposta na hora, sem precisar falar com um atendente.
        </p>

        {carregando && <p className="faqs-vazio">Carregando…</p>}
        {!carregando && faqs.length === 0 && (
          <p className="faqs-vazio">Nenhuma pergunta cadastrada ainda.</p>
        )}

        <ul className="faqs-lista">
          {faqs.map((faq) => (
            <li key={faq.id} className={faq.ativo ? "faq-item" : "faq-item faq-item--inativa"}>
              {editandoId === faq.id ? (
                <div className="faq-item__edicao">
                  <input
                    value={edicaoPergunta}
                    onChange={(e) => setEdicaoPergunta(e.target.value)}
                  />
                  <textarea
                    value={edicaoResposta}
                    onChange={(e) => setEdicaoResposta(e.target.value)}
                  />
                  <div className="faq-item__acoes">
                    <button type="button" onClick={() => salvarEdicao(faq.id)}>
                      Salvar
                    </button>
                    <button
                      type="button"
                      className="faq-item__cancelar"
                      onClick={() => setEditandoId(null)}
                    >
                      Cancelar
                    </button>
                  </div>
                </div>
              ) : (
                <>
                  <div className="faq-item__texto">
                    <strong>{faq.pergunta}</strong>
                    <p>{faq.resposta}</p>
                    {!faq.ativo && <span className="faq-item__etiqueta">Desativada</span>}
                  </div>
                  <div className="faq-item__acoes">
                    <button type="button" onClick={() => iniciarEdicao(faq)}>
                      Editar
                    </button>
                    <button type="button" onClick={() => alternarAtivo(faq)}>
                      {faq.ativo ? "Desativar" : "Ativar"}
                    </button>
                    <button
                      type="button"
                      className="faq-item__remover"
                      onClick={() => remover(faq.id)}
                    >
                      Remover
                    </button>
                  </div>
                </>
              )}
            </li>
          ))}
        </ul>

        <form className="faq-novo" onSubmit={aoAdicionar}>
          <h2>Nova pergunta</h2>
          {erro && <p className="faq-erro">{erro}</p>}
          <input
            value={novaPergunta}
            onChange={(e) => setNovaPergunta(e.target.value)}
            placeholder="Pergunta (ex: Qual o horário de atendimento?)"
          />
          <textarea
            value={novaResposta}
            onChange={(e) => setNovaResposta(e.target.value)}
            placeholder="Resposta que o bot vai enviar"
          />
          <button
            type="submit"
            disabled={salvando || !novaPergunta.trim() || !novaResposta.trim()}
          >
            Adicionar
          </button>
        </form>
      </main>
    </div>
  );
}
