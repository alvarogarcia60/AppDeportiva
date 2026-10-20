import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import { Scale, Target, Trash2, Bot, ShieldAlert, Heart, X, Plus } from "lucide-react";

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

interface Food {
  id: string;
  name: string;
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
  allergens?: string;
  disliked_foods?: string;
  favorite_foods?: string;
}

const ALLERGEN_OPTIONS = [
  { id: "gluten", label: "Gluten" },
  { id: "lactosa", label: "Lactosa / Lácteos" },
  { id: "frutos_secos", label: "Frutos Secos" },
  { id: "huevo", label: "Huevo" },
  { id: "pescado", label: "Pescado / Marisco" },
  { id: "soja", label: "Soja" },
];

export const Profile: React.FC = () => {
  const [weightHistory, setWeightHistory] = useState<BodyStat[]>([]);
  const [targetHistory, setTargetHistory] = useState<MacroTarget[]>([]);
  const [foodsList, setFoodsList] = useState<Food[]>([]);
  const [loading, setLoading] = useState(true);

  // Formulario Perfil Físico
  const [profile, setProfile] = useState<UserProfile>({
    gender: "M",
    age: "",
    height: "",
    activity_level: "sedentario",
    goal: "mantenimiento",
    diet_preference: "estandar",
    training_days: 3,
    weight: "",
    allergens: "",
    disliked_foods: "",
    favorite_foods: "",
  });

  // Selectores para añadir alimentos
  const [selectedDislikedFood, setSelectedDislikedFood] = useState("");
  const [selectedFavFood, setSelectedFavFood] = useState("");

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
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
          allergens: prof.allergens || "",
          disliked_foods: prof.disliked_foods || "",
          favorite_foods: prof.favorite_foods || "",
        });
      } catch (e) {
        // Perfil aún no creado
      }

      const stats = await api.get<BodyStat[]>("/stats/body");
      setWeightHistory([...stats].reverse());

      const targets = await api.get<MacroTarget[]>("/nutrition/macro-targets");
      setTargetHistory(targets);

      // Cargar lista de alimentos para sugerencias
      const foods = await api.get<Food[]>("/nutrition/foods");
      setFoodsList(foods);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleProfileChange = (field: keyof UserProfile, value: string | number) => {
    setProfile(prev => ({ ...prev, [field]: value }));
  };

  // Manejo de alérgenos
  const activeAllergens = (profile.allergens || "").split(",").map(s => s.trim().toLowerCase()).filter(Boolean);
  const toggleAllergen = (id: string) => {
    let next: string[];
    if (activeAllergens.includes(id)) {
      next = activeAllergens.filter(a => a !== id);
    } else {
      next = [...activeAllergens, id];
    }
    setProfile(prev => ({ ...prev, allergens: next.join(",") }));
  };

  // Manejo de alimentos no deseados
  const dislikedList = (profile.disliked_foods || "").split(",").map(s => s.trim()).filter(Boolean);
  const addDislikedFood = () => {
    if (!selectedDislikedFood) return;
    if (!dislikedList.includes(selectedDislikedFood)) {
      const next = [...dislikedList, selectedDislikedFood];
      setProfile(prev => ({ ...prev, disliked_foods: next.join(",") }));
    }
    setSelectedDislikedFood("");
  };
  const removeDislikedFood = (name: string) => {
    const next = dislikedList.filter(f => f !== name);
    setProfile(prev => ({ ...prev, disliked_foods: next.join(",") }));
  };

  // Manejo de favoritos
  const favList = (profile.favorite_foods || "").split(",").map(s => s.trim()).filter(Boolean);
  const addFavFood = () => {
    if (!selectedFavFood) return;
    if (!favList.includes(selectedFavFood)) {
      const next = [...favList, selectedFavFood];
      setProfile(prev => ({ ...prev, favorite_foods: next.join(",") }));
    }
    setSelectedFavFood("");
  };
  const removeFavFood = (name: string) => {
    const next = favList.filter(f => f !== name);
    setProfile(prev => ({ ...prev, favorite_foods: next.join(",") }));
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
        weight: Number(profile.weight),
        allergens: profile.allergens || "",
        disliked_foods: profile.disliked_foods || "",
        favorite_foods: profile.favorite_foods || "",
      });
      alert("¡Perfil y preferencias guardados! Tu Super Nutricionista ha actualizado tus macros y restricciones.");
      loadData();
    } catch (err: any) {
      alert("Error al guardar perfil: " + err.message);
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
          <h1 className="page-title">Perfil Físico y Preferencias Nutricionales</h1>
          <p className="page-subtitle">Ajusta tus datos corporales, alérgenos y alimentos favoritos para que la IA diseñe tu dieta perfecta.</p>
        </div>
      </div>

      {loading ? (
        <div style={{ textAlign: "center", color: "var(--text-secondary)", padding: "2rem" }}>Cargando perfil...</div>
      ) : (
        <div className="dashboard-grid">
          {/* Columna Izquierda: Formulario Perfil y Preferencias */}
          <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
            <div className="glass-card" style={{ border: "1px solid var(--color-primary)" }}>
              <h2 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "1.2rem", display: "flex", alignItems: "center", gap: "0.5rem", color: "var(--color-primary)" }}>
                <Bot size={20} />
                Super Nutricionista IA
              </h2>
              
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
                    <option value="muy_activo">Muy Activo (Doble turno o trabajo físico intenso)</option>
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

                {/* SECCIÓN ALÉRGENOS E INTOLERANCIAS */}
                <div style={{ marginTop: "1.5rem", paddingTop: "1.2rem", borderTop: "1px solid var(--border-color)" }}>
                  <label className="form-label" style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontWeight: 700 }}>
                    <ShieldAlert size={16} color="#fb7185" />
                    Alérgenos e Intolerancias (Se excluirán automáticamente)
                  </label>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginTop: "0.5rem" }}>
                    {ALLERGEN_OPTIONS.map((al) => {
                      const isActive = activeAllergens.includes(al.id);
                      return (
                        <button
                          key={al.id}
                          type="button"
                          onClick={() => toggleAllergen(al.id)}
                          style={{
                            padding: "0.4rem 0.8rem",
                            borderRadius: "20px",
                            fontSize: "0.82rem",
                            cursor: "pointer",
                            border: isActive ? "1px solid #fb7185" : "1px solid var(--border-color)",
                            background: isActive ? "rgba(251, 113, 133, 0.15)" : "rgba(255, 255, 255, 0.03)",
                            color: isActive ? "#fb7185" : "var(--text-secondary)",
                            fontWeight: isActive ? 600 : 400,
                            transition: "all 0.2s"
                          }}
                        >
                          {isActive ? "✕ " : "+ "} {al.label}
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* SECCIÓN ALIMENTOS DESAGRADABLES / NO QUERIDOS */}
                <div style={{ marginTop: "1.5rem" }}>
                  <label className="form-label" style={{ fontWeight: 700 }}>
                    Alimentos que NO te gustan (Excluir de la dieta)
                  </label>
                  <div style={{ display: "flex", gap: "0.5rem", marginBottom: "0.5rem" }}>
                    <select
                      className="form-select"
                      style={{ fontSize: "0.85rem" }}
                      value={selectedDislikedFood}
                      onChange={(e) => setSelectedDislikedFood(e.target.value)}
                    >
                      <option value="">-- Elige un alimento para vetar --</option>
                      {foodsList.map((f) => (
                        <option key={f.id} value={f.name}>{f.name}</option>
                      ))}
                    </select>
                    <button type="button" className="btn btn-outline" onClick={addDislikedFood} style={{ padding: "0.4rem 0.8rem" }}>
                      <Plus size={16} /> Vetar
                    </button>
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", minHeight: "28px" }}>
                    {dislikedList.length === 0 ? (
                      <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>Ningún alimento vetado.</span>
                    ) : (
                      dislikedList.map((foodName) => (
                        <span
                          key={foodName}
                          style={{
                            display: "inline-flex",
                            alignItems: "center",
                            gap: "0.3rem",
                            background: "rgba(239, 68, 68, 0.15)",
                            color: "#f87171",
                            border: "1px solid rgba(239, 68, 68, 0.3)",
                            borderRadius: "15px",
                            padding: "0.2rem 0.6rem",
                            fontSize: "0.78rem"
                          }}
                        >
                          {foodName}
                          <X size={12} style={{ cursor: "pointer" }} onClick={() => removeDislikedFood(foodName)} />
                        </span>
                      ))
                    )}
                  </div>
                </div>

                {/* SECCIÓN ALIMENTOS FAVORITOS */}
                <div style={{ marginTop: "1.5rem", marginBottom: "1rem" }}>
                  <label className="form-label" style={{ display: "flex", alignItems: "center", gap: "0.5rem", fontWeight: 700 }}>
                    <Heart size={16} color="#34d399" />
                    Alimentos Favoritos (Priorizar en el menú)
                  </label>
                  <div style={{ display: "flex", gap: "0.5rem", marginBottom: "0.5rem" }}>
                    <select
                      className="form-select"
                      style={{ fontSize: "0.85rem" }}
                      value={selectedFavFood}
                      onChange={(e) => setSelectedFavFood(e.target.value)}
                    >
                      <option value="">-- Elige un alimento favorito --</option>
                      {foodsList.map((f) => (
                        <option key={f.id} value={f.name}>{f.name}</option>
                      ))}
                    </select>
                    <button type="button" className="btn btn-outline" onClick={addFavFood} style={{ padding: "0.4rem 0.8rem" }}>
                      <Plus size={16} /> Añadir
                    </button>
                  </div>
                  <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem", minHeight: "28px" }}>
                    {favList.length === 0 ? (
                      <span style={{ fontSize: "0.8rem", color: "var(--text-muted)" }}>Sin alimentos marcados como favoritos.</span>
                    ) : (
                      favList.map((foodName) => (
                        <span
                          key={foodName}
                          style={{
                            display: "inline-flex",
                            alignItems: "center",
                            gap: "0.3rem",
                            background: "rgba(52, 211, 153, 0.15)",
                            color: "#34d399",
                            border: "1px solid rgba(52, 211, 153, 0.3)",
                            borderRadius: "15px",
                            padding: "0.2rem 0.6rem",
                            fontSize: "0.78rem"
                          }}
                        >
                          {foodName}
                          <X size={12} style={{ cursor: "pointer" }} onClick={() => removeFavFood(foodName)} />
                        </span>
                      ))
                    )}
                  </div>
                </div>

                <button type="submit" className="btn btn-primary" style={{ width: "100%", marginTop: "1.2rem", display: "flex", justifyContent: "center", gap: "0.5rem" }}>
                  <Bot size={18} /> Guardar Preferencias y Calcular Macros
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
                        <div style={{ color: "var(--color-secondary)", fontWeight: "bold" }}>{Math.round(t.calories)} kcal</div>
                        <div style={{ display: "flex", gap: "1rem", color: "var(--text-secondary)", fontSize: "0.85rem" }}>
                          <span><strong style={{ color: "#a78bfa" }}>P:</strong> {Math.round(t.protein)}g</span>
                          <span><strong style={{ color: "#fb7185" }}>C:</strong> {Math.round(t.carbs)}g</span>
                          <span><strong style={{ color: "#fbbf24" }}>G:</strong> {Math.round(t.fat)}g</span>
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
