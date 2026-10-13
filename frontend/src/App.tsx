import React, { useState, useEffect } from "react";
import { Auth } from "./pages/Auth";
import { Dashboard } from "./pages/Dashboard";
import { Gym } from "./pages/Gym";
import { Nutrition } from "./pages/Nutrition";
import { Profile } from "./pages/Profile";
import { api } from "./services/api";
import { LayoutDashboard, Dumbbell, Utensils, User, LogOut } from "lucide-react";
import "./styles/app.css";

type Tab = "dashboard" | "gym" | "nutrition" | "profile";

export const App: React.FC = () => {
  const [isAuthenticated, setIsAuthenticated] = useState<boolean>(false);
  const [activeTab, setActiveTab] = useState<Tab>("dashboard");
  const [checkingAuth, setCheckingAuth] = useState<boolean>(true);

  useEffect(() => {
    // Verificar token al cargar la app
    const token = api.getToken();
    if (token) {
      setIsAuthenticated(true);
    }
    setCheckingAuth(false);
  }, []);

  const handleLoginSuccess = () => {
    setIsAuthenticated(true);
    setActiveTab("dashboard");
  };

  const handleLogout = () => {
    api.setToken(null);
    setIsAuthenticated(false);
  };

  if (checkingAuth) {
    return <div style={{ display: "flex", height: "100vh", alignItems: "center", justifyContent: "center", color: "var(--text-secondary)" }}>Verificando sesión...</div>;
  }

  if (!isAuthenticated) {
    return <Auth onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <div className="main-layout">
      {/* Barra Lateral de Navegación */}
      <aside className="sidebar">
        <div>
          <div className="logo-container">
            <div style={{ display: "flex", padding: "0.5rem", borderRadius: "8px", background: "rgba(139, 92, 246, 0.1)" }}>
              <Dumbbell size={20} color="#8b5cf6" />
            </div>
            <span className="logo-text">FitTrack</span>
          </div>
          
          <nav>
            <ul className="nav-links">
              <li>
                <button
                  onClick={() => setActiveTab("dashboard")}
                  className={`nav-link ${activeTab === "dashboard" ? "active" : ""}`}
                  style={{ background: "none", border: "none", width: "100%", cursor: "pointer", textAlign: "left" }}
                >
                  <LayoutDashboard size={18} />
                  Dashboard
                </button>
              </li>
              <li>
                <button
                  onClick={() => setActiveTab("gym")}
                  className={`nav-link ${activeTab === "gym" ? "active" : ""}`}
                  style={{ background: "none", border: "none", width: "100%", cursor: "pointer", textAlign: "left" }}
                >
                  <Dumbbell size={18} />
                  Gimnasio
                </button>
              </li>
              <li>
                <button
                  onClick={() => setActiveTab("nutrition")}
                  className={`nav-link ${activeTab === "nutrition" ? "active" : ""}`}
                  style={{ background: "none", border: "none", width: "100%", cursor: "pointer", textAlign: "left" }}
                >
                  <Utensils size={18} />
                  Nutrición
                </button>
              </li>
              <li>
                <button
                  onClick={() => setActiveTab("profile")}
                  className={`nav-link ${activeTab === "profile" ? "active" : ""}`}
                  style={{ background: "none", border: "none", width: "100%", cursor: "pointer", textAlign: "left" }}
                >
                  <User size={18} />
                  Perfil
                </button>
              </li>
            </ul>
          </nav>
        </div>

        {/* Botón de Salir */}
        <button
          onClick={handleLogout}
          className="nav-link"
          style={{ background: "none", border: "none", cursor: "pointer", textAlign: "left", width: "100%", marginTop: "auto" }}
        >
          <LogOut size={18} color="var(--color-accent)" />
          <span style={{ color: "var(--color-accent)" }}>Cerrar Sesión</span>
        </button>
      </aside>

      {/* Contenido Principal de las Pestañas */}
      <main style={{ height: "100vh", overflowY: "auto" }}>
        {activeTab === "dashboard" && <Dashboard />}
        {activeTab === "gym" && <Gym />}
        {activeTab === "nutrition" && <Nutrition />}
        {activeTab === "profile" && <Profile />}
      </main>
    </div>
  );
};

export default App;
