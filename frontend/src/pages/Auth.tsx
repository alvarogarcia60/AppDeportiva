import React, { useState } from "react";
import { api, API_BASE_URL } from "../services/api";
import { Dumbbell } from "lucide-react";

interface AuthProps {
  onLoginSuccess: () => void;
}

export const Auth: React.FC<AuthProps> = ({ onLoginSuccess }) => {
  const [isLogin, setIsLogin] = useState(true);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      if (isLogin) {
        // Enviar login como form-urlencoded
        const params = new URLSearchParams();
        params.append("username", email);
        params.append("password", password);

        const response = await fetch(`${API_BASE_URL}/auth/login`, {
          method: "POST",
          headers: {
            "Content-Type": "application/x-www-form-urlencoded",
          },
          body: params.toString(),
        });

        const data = await response.json();
        if (!response.ok) {
          throw new Error(data.detail || "Error al iniciar sesión");
        }

        api.setToken(data.access_token);
        onLoginSuccess();
      } else {
        // Registrar usuario nuevo
        await api.post("/auth/register", { email, password });
        setIsLogin(true);
        setError("Usuario registrado con éxito. Ahora puedes iniciar sesión.");
      }
    } catch (err: any) {
      setError(err.message || "Ocurrió un error inesperado");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="glass-card auth-card">
        <div style={{ textAlign: "center", marginBottom: "2rem" }}>
          <div style={{ display: "inline-flex", padding: "1rem", borderRadius: "50%", background: "rgba(139, 92, 246, 0.1)", marginBottom: "1rem" }}>
            <Dumbbell size={40} color="#8b5cf6" />
          </div>
          <h1 className="logo-text" style={{ fontSize: "2rem" }}>FitTrack MVP</h1>
          <p style={{ color: "var(--text-secondary)", marginTop: "0.5rem" }}>
            {isLogin ? "Tu portal de entrenamiento y nutrición inteligente" : "Comienza a registrar tu progreso"}
          </p>
        </div>

        {error && (
          <div style={{
            padding: "0.8rem 1rem",
            borderRadius: "var(--radius-sm)",
            backgroundColor: error.includes("éxito") ? "rgba(16, 185, 129, 0.15)" : "rgba(244, 63, 94, 0.15)",
            color: error.includes("éxito") ? "var(--color-success)" : "var(--color-accent)",
            fontSize: "0.9rem",
            marginBottom: "1.5rem",
            border: `1px solid ${error.includes("éxito") ? "rgba(16, 185, 129, 0.3)" : "rgba(244, 63, 94, 0.3)"}`
          }}>
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label className="form-label">Email</label>
            <input
              type="email"
              className="form-input"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="nombre@ejemplo.com"
              required
            />
          </div>

          <div className="form-group">
            <label className="form-label">Contraseña</label>
            <input
              type="password"
              className="form-input"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
              required
              minLength={8}
            />
          </div>

          <button type="submit" className="btn btn-primary" style={{ width: "100%", marginTop: "1rem", padding: "0.8rem" }} disabled={loading}>
            {loading ? "Cargando..." : isLogin ? "Iniciar Sesión" : "Crear Cuenta"}
          </button>
        </form>

        <div style={{ marginTop: "1.5rem", textAlign: "center", fontSize: "0.9rem" }}>
          <span style={{ color: "var(--text-secondary)" }}>
            {isLogin ? "¿No tienes cuenta? " : "¿Ya tienes cuenta? "}
          </span>
          <button
            onClick={() => {
              setIsLogin(!isLogin);
              setError(null);
            }}
            style={{
              background: "none",
              border: "none",
              color: "var(--color-secondary)",
              fontWeight: 600,
              cursor: "pointer",
              textDecoration: "underline"
            }}
          >
            {isLogin ? "Regístrate aquí" : "Inicia sesión aquí"}
          </button>
        </div>
      </div>
    </div>
  );
};
