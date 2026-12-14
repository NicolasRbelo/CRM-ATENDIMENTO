import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./lib/auth";
import { LoginPage } from "./pages/LoginPage";
import { FilaPage } from "./pages/FilaPage";
import { ChatPage } from "./pages/ChatPage";
import { FaqsPage } from "./pages/FaqsPage";
import { ConectarNumeroPage } from "./pages/ConectarNumeroPage";

function RotaProtegida({ children }: { children: React.ReactNode }) {
  const { atendente, carregando } = useAuth();
  if (carregando) return null;
  if (!atendente) return <Navigate to="/login" replace />;
  return <>{children}</>;
}

function RotaAdmin({ children }: { children: React.ReactNode }) {
  const { atendente, carregando } = useAuth();
  if (carregando) return null;
  if (!atendente) return <Navigate to="/login" replace />;
  if (!atendente.is_admin) return <Navigate to="/fila" replace />;
  return <>{children}</>;
}

export default function App() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/fila"
        element={
          <RotaProtegida>
            <FilaPage />
          </RotaProtegida>
        }
      />
      <Route
        path="/conversas/:id"
        element={
          <RotaProtegida>
            <ChatPage />
          </RotaProtegida>
        }
      />
      <Route
        path="/faqs"
        element={
          <RotaProtegida>
            <FaqsPage />
          </RotaProtegida>
        }
      />
      <Route
        path="/conectar-numero"
        element={
          <RotaAdmin>
            <ConectarNumeroPage />
          </RotaAdmin>
        }
      />
      <Route path="*" element={<Navigate to="/fila" replace />} />
    </Routes>
  );
}
