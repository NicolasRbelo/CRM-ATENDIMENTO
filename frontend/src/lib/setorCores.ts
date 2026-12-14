// Cor de "linha" por setor — ver /.impeccable/surfaces/frontend.md.
// Mantido por `codigo` (estável), não por id (pode variar entre bancos).
const CORES: Record<string, string> = {
  fiscal: "var(--linha-fiscal)",
  dp: "var(--linha-dp)",
  contabil: "var(--linha-contabil)",
  societario: "var(--linha-societario)",
  financeiro: "var(--linha-financeiro)",
  irpf: "var(--linha-irpf)",
  quero_ser_cliente: "var(--linha-quero-ser-cliente)",
  falar_com_analista: "var(--linha-falar-com-analista)",
  deixar_de_ser_cliente: "var(--linha-deixar-de-ser-cliente)",
};

export function corDaLinha(codigoSetor: string | null | undefined): string {
  if (!codigoSetor) return "var(--cor-tinta-fraca)";
  return CORES[codigoSetor] ?? "var(--cor-tinta-fraca)";
}
