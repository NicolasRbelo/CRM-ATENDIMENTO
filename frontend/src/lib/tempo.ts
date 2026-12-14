export function tempoRelativo(isoDatetime: string): string {
  const diffMs = Date.now() - new Date(isoDatetime).getTime();
  const minutos = Math.floor(diffMs / 60000);

  if (minutos < 1) return "agora mesmo";
  if (minutos < 60) return `há ${minutos} min`;

  const horas = Math.floor(minutos / 60);
  if (horas < 24) return `há ${horas}h`;

  const dias = Math.floor(horas / 24);
  return `há ${dias}d`;
}

export function horaCurta(isoDatetime: string): string {
  return new Date(isoDatetime).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });
}
