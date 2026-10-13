import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import { Scale, Target, Trash2, Bot } from "lucide-react";

interface BodyStat {
  id: string;
  weight: number;
  body_fat_percentage?: number;
  recorded_at: string;
}

interface MacroTarget {
  id: string;
  calories: number;
  protein: number;
  carbs: number;
  fat: number;
  start_date: string;
}

interface UserProfile {
  gender: string;
  age: number | "";
  height: number | "";
  activity_level: string;
  goal: string;
  diet_preference: string;
  training_days: number | "";
  weight: number | "";
}

export const Profile: React.FC = () => {
  const [weightHistory, setWeightHistory] = useState<BodyStat[]>([]);
  const [targetHistory, setTargetHistory] = useState<MacroTarget[]>([]);
  const [loading, setLoading] = useState(true);

  // Formulario Perfil Físico (Super IA)
  const [profile, setProfile] = useState<UserProfile>({
    gender: "M",
    age: "",
    height: "",
    activity_level: "sedentario",
    goal: "mantenimiento",
    diet_preference: "estandar",
    training_days: 3,
    weight: "",
  });

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      // Intentar cargar perfil
      try {
        const prof = await api.get<UserProfile>("/profile");
        setProfile({
          gender: prof.gender || "M",
          age: prof.age || "",
          height: prof.height || "",
          activity_level: prof.activity_level || "sedentario",
          goal: prof.goal || "mantenimiento",
          diet_preference: prof.diet_preference || "estandar",
          training_days: prof.training_days || 3,
          weight: prof.weight || "",
        });
      } catch (e) {
        // Ignorar si no existe
      }

      const stats = await api.get<BodyStat[]>("/stats/body");
      setWeightHistory([...stats].reverse());

      const targets = await api.get<MacroTarget[]>("/nutrition/macro-targets");
      setTargetHistory(targets);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleProfileChange = (field: keyof UserProfile, value: string | number) => {
    setProfile(prev => ({ ...prev, [field]: value }));
  };

  const handleCalculateAI = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile.weight || !profile.age || !profile.height) {
      alert("Por favor completa tu peso, altura y edad.");
      return;
    }

    try {
      await api.post("/profile", {
        gender: profile.gender,
        age: Number(profile.age),
        height: Number(profile.height),
        activity_level: profile.activity_level,
        goal: profile.goal,
        diet_preference: profile.diet_preference,
        training_days: Number(profile.training_days),
        weight: Number(profile.weight)
      });
      alert("¡Perfil guardado! Tu Super Nutricionista ha calculado tus nuevos macros y se han establecido como objetivo activo.");
      loadData();
    } catch (err: any) {
      alert("Error al calcular macros: " + err.message);
    }
  };

  const handleDeleteWeight = async (id: string) => {
    if (!confirm("¿Deseas eliminar este registro de peso?")) return;
    try {
      await api.delete(`/stats/body/${id}`);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="content-area">
      <div className="page-header">
        <div>
          <h1 className="page-title">Perfil Físico e Inteligencia Artificial</h1>
          <p className="page-subtitle">Configura tus datos para que tu Super Nutricionista y Entrenador IA hagan el trabajo pesado.</p>
        </div>
      </div>

      {loading ? (
        <div style={{ textAlign: "center", color: "var(--text-secondary)", padding: "2rem" }}>Cargando perfil...</div>
      ) : (
        <div className="dashboard-grid">
          {/* Columna Izquierda: Perfil para IA */}
          <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
            <div className="glass-card" style={{ border: "1px solid var(--color-primary)" }}>
              <h2 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "1.2rem", display: "flex", alignItems: "center", gap: "0.5rem", color: "var(--color-primary)" }}>
                <Bot size={20} />
                Super Nutricionista (IA)
              </h2>
              <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginBottom: "1rem" }}>
                Introduce tus datos reales. Calcularemos tu gasto calórico basal (Mifflin-St Jeor) y ajustaremos tus macros exactos para tu objetivo.
              </p>
              
              <form onSubmit={handleCalculateAI}>
                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                  <div className="form-group">
                    <label className="form-label">Género</label>
                    <select className="form-select" value={profile.gender} onChange={(e) => handleProfileChange('gender', e.target.value)}>
                      <option value="M">Hombre</option>
                      <option value="F">Mujer</option>
                    </select>
                  </div>
                  <div className="form-group">
                    <label className="form-label">Edad (años)</label>
                    <input type="number" className="form-input" value={profile.age} onChange={(e) => handleProfileChange('age', e.target.value)} required />
                  </div>
                </div>

                <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                  <div className="form-group">
                    <label className="form-label">Peso Actual (kg)</label>
                    <input type="number" step="0.1" className="form-input" value={profile.weight} onChange={(e) => handleProfileChange('weight', e.target.value)} required />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Altura (cm)</label>
                    <input type="number" className="form-input" value={profile.height} onChange={(e) => handleProfileChange('height', e.target.value)} required />
                  </div>
                </div>

                <div className="form-group">
                  <label className="form-label">Nivel de Actividad Diaria</label>
                  <select className="form-select" value={profile.activity_level} onChange={(e) => handleProfileChange('activity_level', e.target.value)}>
                    <option value="sedentario">Sedentario (Poco o ningún ejercicio)</option>
                    <option value="ligero">Ligero (Ejercicio 1-3 días/semana)</option>
                    <option value="moderado">Moderado (Ejercicio 3-5 días/semana)</option>
                    <option value="activo">Activo (Ejercicio 6-7 días/semana)</option>
                    <option value="muy_activo">Muy Activo (Doble turno, trabajo físico intenso)</option>
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Objetivo Físico Principal</label>
                  <select className="form-select" value={profile.goal} onChange={(e) => handleProfileChange('goal', e.target.value)}>
                    <option value="perder_grasa">Perder Grasa (Déficit Calórico)</option>
                    <option value="mantenimiento">Mantenimiento (Recomposición)</option>
                    <option value="ganar_musculo">Ganar Músculo (Superávit Calórico)</option>
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Preferencia de Dieta (Reparto Macros)</label>
                  <select className="form-select" value={profile.diet_preference} onChange={(e) => handleProfileChange('diet_preference', e.target.value)}>
                    <option value="estandar">Estándar (Equilibrado)</option>
                    <option value="alta_proteina">Alta en Proteínas</option>
                    <option value="low_carb">Baja en Carbohidratos (Low Carb)</option>
                    <option value="keto">Cetogénica (Keto)</option>
                  </select>
                </div>

                <div className="form-group">
                  <label className="form-label">Días de Entrenamiento a la Semana</label>
                  <input type="number" min="3" max="6" className="form-input" value={profile.training_days} onChange={(e) => handleProfileChange('training_days', e.target.value)} required />
                </div>

                <button type="submit" className="btn btn-primary" style={{ width: "100%", marginTop: "1rem", display: "flex", justifyContent: "center", gap: "0.5rem" }}>
                  <Bot size={18} /> Calcular Mis Macros Ideales
                </button>
              </form>
            </div>
          </div>

          {/* Columna Derecha: Historiales */}
          <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
            
            {/* Metas Activas / Historial de Metas */}
            <div className="glass-card">
              <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "1rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                <Target color="var(--color-secondary)" size={20} />
                Historial de Objetivos Nutricionales
              </h3>
              {targetHistory.length === 0 ? (
                <div style={{ color: "var(--text-muted)", fontSize: "0.85rem", padding: "1rem 0", textAlign: "center" }}>
                  Aún no has definido objetivos nutricionales. Configura tu perfil a la izquierda.
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.8rem", maxHeight: "300px", overflowY: "auto" }}>
                  {targetHistory.map((t, idx) => (
                    <div key={t.id} style={{ background: "rgba(255,255,255,0.01)", padding: "0.8rem", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.8rem", color: "var(--text-secondary)", marginBottom: "0.5rem" }}>
                        <span style={{ fontWeight: 600 }}>Fecha: {new Date(t.start_date + "T00:00:00").toLocaleDateString("es-ES")}</span>
                        {idx === 0 && <span className="badge badge-success" style={{ fontSize: "0.6rem" }}>Activa</span>}
                      </div>
                      <div style={{ display: "flex", flexDirection: "column", gap: "0.3rem", fontSize: "0.9rem" }}>
                        <div style={{ color: "var(--color-secondary)", fontWeight: "bold" }}>{t.calories} kcal</div>
                        <div style={{ display: "flex", gap: "1rem", color: "var(--text-secondary)", fontSize: "0.85rem" }}>
                          <span><strong style={{ color: "#a78bfa" }}>P:</strong> {t.protein}g</span>
                          <span><strong style={{ color: "#fb7185" }}>C:</strong> {t.carbs}g</span>
                          <span><strong style={{ color: "#fbbf24" }}>G:</strong> {t.fat}g</span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Tabla Historial de Peso */}
            <div className="glass-card">
              <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "1rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
                 <Scale color="var(--color-primary)" size={20} />
                 Historial de Evolución Corporal
              </h3>
              {weightHistory.length === 0 ? (
                <div style={{ color: "var(--text-muted)", fontSize: "0.85rem", padding: "1rem 0", textAlign: "center" }}>
                  Aún no has registrado mediciones de peso.
                </div>
              ) : (
                <div style={{ maxHeight: "250px", overflowY: "auto" }}>
                  <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid var(--border-color)", textAlign: "left", color: "var(--text-secondary)" }}>
                        <th style={{ padding: "0.4rem 0" }}>Fecha</th>
                        <th style={{ padding: "0.4rem 0", textAlign: "right" }}>Peso</th>
                        <th style={{ padding: "0.4rem 0", textAlign: "right" }}>% Grasa</th>
                        <th style={{ padding: "0.4rem 0", width: "40px" }}></th>
                      </tr>
                    </thead>
                    <tbody>
                      {weightHistory.map((stat) => (
                        <tr key={stat.id} style={{ borderBottom: "1px solid rgba(255,255,255,0.02)" }}>
                          <td style={{ padding: "0.4rem 0" }}>{new Date(stat.recorded_at + "T00:00:00").toLocaleDateString("es-ES")}</td>
                          <td style={{ padding: "0.4rem 0", textAlign: "right", fontWeight: 600 }}>{stat.weight} kg</td>
                          <td style={{ padding: "0.4rem 0", textAlign: "right" }}>{stat.body_fat_percentage ? `${stat.body_fat_percentage}%` : "-"}</td>
                          <td style={{ padding: "0.4rem 0", textAlign: "right" }}>
                            <button onClick={() => handleDeleteWeight(stat.id)} style={{ background: "none", border: "none", color: "var(--color-accent)", cursor: "pointer" }}>
                              <Trash2 size={14} />
                            </button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
