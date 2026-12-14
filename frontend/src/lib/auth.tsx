import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { api, getToken, limparToken, setToken } from "./api";
import type { AtendenteAtual } from "../types";

interface AuthContextValor {
  atendente: AtendenteAtual | null;
  carregando: boolean;
  entrar: (email: string, senha: string) => Promise<void>;
  sair: () => void;
}

const AuthContext = createContext<AuthContextValor | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [atendente, setAtendente] = useState<AtendenteAtual | null>(null);
  const [carregando, setCarregando] = useState(true);

  useEffect(() => {
    if (!getToken()) {
      setCarregando(false);
      return;
    }
    api
      .get<AtendenteAtual>("/auth/me")
      .then(setAtendente)
      .catch(() => limparToken())
      .finally(() => setCarregando(false));
  }, []);

  async function entrar(email: string, senha: string) {
    const resposta = await api.post<{ token: string; atendente: AtendenteAtual }>(
      "/auth/login",
      { email, senha },
    );
    setToken(resposta.token);
    setAtendente(resposta.atendente);
  }

  function sair() {
    api.post("/auth/logout").catch(() => undefined);
    limparToken();
    setAtendente(null);
  }

  return (
    <AuthContext.Provider value={{ atendente, carregando, entrar, sair }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValor {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth precisa estar dentro de <AuthProvider>");
  return ctx;
}
