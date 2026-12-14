const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:5000";
const CHAVE_TOKEN = "botfiscal_token";

export function getToken(): string | null {
  return localStorage.getItem(CHAVE_TOKEN);
}

export function setToken(token: string): void {
  localStorage.setItem(CHAVE_TOKEN, token);
}

export function limparToken(): void {
  localStorage.removeItem(CHAVE_TOKEN);
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, mensagem: string) {
    super(mensagem);
    this.status = status;
  }
}

async function requisicao<T>(
  caminho: string,
  opcoes: { metodo?: string; corpo?: unknown; autenticado?: boolean } = {},
): Promise<T> {
  const { metodo = "GET", corpo, autenticado = true } = opcoes;
  const headers: Record<string, string> = { "Content-Type": "application/json" };

  if (autenticado) {
    const token = getToken();
    if (token) headers.Authorization = `Bearer ${token}`;
  }

  const resposta = await fetch(`${BASE_URL}${caminho}`, {
    method: metodo,
    headers,
    body: corpo !== undefined ? JSON.stringify(corpo) : undefined,
  });

  if (!resposta.ok) {
    const detalhe = await resposta.json().catch(() => ({ detail: resposta.statusText }));
    throw new ApiError(resposta.status, detalhe.detail ?? "Erro inesperado");
  }

  if (resposta.status === 204) return undefined as T;
  return resposta.json() as Promise<T>;
}

async function enviarArquivo<T>(caminho: string, formData: FormData): Promise<T> {
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;

  const resposta = await fetch(`${BASE_URL}${caminho}`, {
    method: "POST",
    headers,
    body: formData,
  });

  if (!resposta.ok) {
    const detalhe = await resposta.json().catch(() => ({ detail: resposta.statusText }));
    throw new ApiError(resposta.status, detalhe.detail ?? "Erro inesperado");
  }
  return resposta.json() as Promise<T>;
}

export const api = {
  get: <T>(caminho: string) => requisicao<T>(caminho),
  post: <T>(caminho: string, corpo?: unknown) =>
    requisicao<T>(caminho, { metodo: "POST", corpo }),
  put: <T>(caminho: string, corpo?: unknown) =>
    requisicao<T>(caminho, { metodo: "PUT", corpo }),
  delete: <T>(caminho: string) => requisicao<T>(caminho, { metodo: "DELETE" }),
  postArquivo: <T>(caminho: string, formData: FormData) => enviarArquivo<T>(caminho, formData),
};

export { BASE_URL };
