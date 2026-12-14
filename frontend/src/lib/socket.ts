import { io, type Socket } from "socket.io-client";
import { BASE_URL } from "./api";
import { getToken } from "./api";

let socket: Socket | null = null;

export function conectarSocket(): Socket {
  if (socket) return socket;
  socket = io(`${BASE_URL}/painel`, {
    auth: { token: getToken() },
    transports: ["websocket"],
  });
  return socket;
}

export function desconectarSocket(): void {
  socket?.disconnect();
  socket = null;
}
