export interface Setor {
  id: number;
  codigo: string;
  nome: string;
}

export interface AtendenteAtual {
  id: number;
  nome: string;
  email: string;
  setor_id: number;
  setor_nome: string;
  setor_codigo: string;
  is_admin: boolean;
}

export type EstadoConversa =
  | "NOVO"
  | "IDENTIFICANDO_EMPRESA"
  | "ESCOLHENDO_SETOR"
  | "NA_FILA"
  | "EM_ATENDIMENTO"
  | "ENCERRADO";

export interface ConversaResumo {
  id: number;
  contato_nome: string | null;
  contato_telefone: string;
  contato_bloqueado: boolean;
  empresa_nome: string | null;
  setor_id: number | null;
  setor_nome: string | null;
  setor_codigo: string | null;
  estado: EstadoConversa;
  atendente_id: number | null;
  responsavel_sinalizado_id: number | null;
  criado_em: string;
  ultima_mensagem: string | null;
}

export interface Mensagem {
  id: number;
  remetente: "CLIENTE" | "BOT" | "ATENDENTE";
  tipo: string;
  corpo: string | null;
  criado_em: string;
  documento_url: string | null;
  documento_nome: string | null;
}

export interface ContatoBloqueado {
  id: number;
  telefone: string;
  nome: string | null;
}

export interface Faq {
  id: number;
  pergunta: string;
  resposta: string;
  ativo: boolean;
  ordem: number;
}

export interface QrCode {
  qrcode_base64: string | null;
}
