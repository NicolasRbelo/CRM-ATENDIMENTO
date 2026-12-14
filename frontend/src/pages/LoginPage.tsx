import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import { ApiError } from "../lib/api";
import "./LoginPage.css";

const CORES_LEGENDA = [
  "var(--linha-fiscal)",
  "var(--linha-dp)",
  "var(--linha-contabil)",
  "var(--linha-societario)",
  "var(--linha-financeiro)",
  "var(--linha-irpf)",
];

export function LoginPage() {
  const { entrar } = useAuth();
  const navegar = useNavigate();
  const [email, setEmail] = useState("");
  const [senha, setSenha] = useState("");
  const [erro, setErro] = useState<string | null>(null);
  const [enviando, setEnviando] = useState(false);

  async function aoSubmeter(e: FormEvent) {
    e.preventDefault();
    setErro(null);
    setEnviando(true);
    try {
      await entrar(email, senha);
      navegar("/fila");
    } catch (e) {
      setErro(e instanceof ApiError ? e.message : "Não foi possível entrar.");
    } finally {
      setEnviando(false);
    }
  }

  return (
    <div className="login-pagina">
      <div className="login-cartao">
        <div className="login-legenda" aria-hidden="true">
          {CORES_LEGENDA.map((cor, i) => (
            <span key={i} className="login-legenda__traco" style={{ background: cor }} />
          ))}
        </div>
        <h1 className="login-titulo">Bot-Fiscal</h1>
        <p className="login-subtitulo">Painel de atendimento</p>

        <form onSubmit={aoSubmeter} className="login-form">
          <label className="login-campo">
            <span>E-mail</span>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              autoFocus
            />
          </label>
          <label className="login-campo">
            <span>Senha</span>
            <input
              type="password"
              value={senha}
              onChange={(e) => setSenha(e.target.value)}
              required
            />
          </label>

          {erro && <p className="login-erro">{erro}</p>}

          <button type="submit" className="login-botao" disabled={enviando}>
            {enviando ? "Entrando…" : "Entrar"}
          </button>
        </form>
      </div>
    </div>
  );
}
