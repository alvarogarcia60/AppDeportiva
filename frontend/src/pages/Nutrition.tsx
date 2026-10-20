import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import { Coffee, Plus, Trash2, RefreshCw, ChevronLeft, ChevronRight, Droplet, Sparkles } from "lucide-react";

interface Food {
  id: string;
  name: string;
  calories_per_100g: number;
  protein_per_100g: number;
  carbs_per_100g: number;
  fat_per_100g: number;
  serving_unit: string;
}

interface MealItem {
  id: string;
  quantity: number;
  calculated_calories: number;
  calculated_protein: number;
  calculated_carbs: number;
  calculated_fat: number;
  food: Food;
}

interface Meal {
  id: string;
  name: string;
  meal_items: MealItem[];
}

interface DailyLog {
  id: string;
  date: string;
  water_intake_ml: number;
  meals: Meal[];
}

interface MacroTarget {
  calories: number;
  protein: number;
  carbs: number;
  fat: number;
}

interface SwapResponse {
  target_food: Food;
  target_quantity: number;
  original_calories: number;
  original_protein: number;
  original_carbs: number;
  original_fat: number;
  new_calories: number;
  new_protein: number;
  new_carbs: number;
  new_fat: number;
}

export const Nutrition: React.FC = () => {
  const [activeTab, setActiveTab] = useState<"diario" | "semanal" | "plantilla">("diario");
  const [selectedDate, setSelectedDate] = useState<string>(new Date().toISOString().split("T")[0]);
  const [dailyLog, setDailyLog] = useState<DailyLog | null>(null);
  const [foods, setFoods] = useState<Food[]>([]);
  const [macroTarget, setMacroTarget] = useState<MacroTarget | null>(null);
  const [userProfile, setUserProfile] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  // Modales
  const [showAddModal, setShowAddModal] = useState(false);
  const [activeMealId, setActiveMealId] = useState<string | null>(null);
  
  // Agregar Alimento Form
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedFoodId, setSelectedFoodId] = useState("");
  const [itemQuantity, setItemQuantity] = useState("100");

  // Crear Alimento Personalizado Form
  const [showFoodModal, setShowFoodModal] = useState(false);
  const [newFoodName, setNewFoodName] = useState("");
  const [newFoodCal, setNewFoodCal] = useState("");
  const [newFoodProt, setNewFoodProt] = useState("");
  const [newFoodCarb, setNewFoodCarb] = useState("");
  const [newFoodFat, setNewFoodFat] = useState("");
  
  // Rotación / Sustitución de Alimentos Modal
  const [showSwapModal, setShowSwapModal] = useState(false);
  const [originalItem, setOriginalItem] = useState<MealItem | null>(null);
  const [swapTargetFoodId, setSwapTargetFoodId] = useState("");
  const [swapMatchNutrient, setSwapMatchNutrient] = useState("carbs");
  const [swapResult, setSwapResult] = useState<SwapResponse | null>(null);

  useEffect(() => {
    loadData();
  }, [selectedDate]);

  const loadData = async () => {
    setLoading(true);
    try {
      // 1. Diario del día seleccionado
      const log = await api.get<DailyLog>(`/nutrition/daily-logs/${selectedDate}`);
      setDailyLog(log);
      
      // 2. Alimentos disponibles
      const fdList = await api.get<Food[]>("/nutrition/foods");
      setFoods(fdList);
      
      // 3. Metas de macros
      const targets = await api.get<MacroTarget[]>("/nutrition/macro-targets");
      if (targets.length > 0) {
        setMacroTarget(targets[0]);
      }
      try {
        const prof = await api.get("/profile");
        setUserProfile(prof);
      } catch (e) {}
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handlePrevDate = () => {
    const d = new Date(selectedDate);
    d.setDate(d.getDate() - 1);
    setSelectedDate(d.toISOString().split("T")[0]);
  };

  const handleNextDate = () => {
    const d = new Date(selectedDate);
    d.setDate(d.getDate() + 1);
    setSelectedDate(d.toISOString().split("T")[0]);
  };

  const handleAddItem = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeMealId || !selectedFoodId) return;

    try {
      await api.post(`/nutrition/meals/${activeMealId}/items`, {
        food_id: selectedFoodId,
        quantity: parseFloat(itemQuantity) || 100
      });
      setShowAddModal(false);
      setSelectedFoodId("");
      setItemQuantity("100");
      setSearchQuery("");
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleRemoveItem = async (itemId: string) => {
    try {
      await api.delete(`/nutrition/meals/items/${itemId}`);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const handleCreateFood = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/nutrition/foods", {
        name: newFoodName,
        calories_per_100g: parseFloat(newFoodCal) || 0,
        protein_per_100g: parseFloat(newFoodProt) || 0,
        carbs_per_100g: parseFloat(newFoodCarb) || 0,
        fat_per_100g: parseFloat(newFoodFat) || 0,
        serving_unit: "g"
      });
      setNewFoodName("");
      setNewFoodCal("");
      setNewFoodProt("");
      setNewFoodCarb("");
      setNewFoodFat("");
      setShowFoodModal(false);
      loadData();
    } catch (err: any) {
      alert(err.message || "Error al crear alimento");
    }
  };

  const handleAddWater = async (amount: number) => {
    if (!dailyLog) return;
    try {
      const newWater = Math.max(0, dailyLog.water_intake_ml + amount);
      await api.post(`/nutrition/daily-logs/${selectedDate}/water?water_ml=${newWater}`);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const openSwapDialog = (item: MealItem) => {
    setOriginalItem(item);
    setSwapTargetFoodId("");
    setSwapResult(null);
    setShowSwapModal(true);
  };

  // Magic Shuffle Action
  const handleMagicShuffle = async (item: MealItem) => {
    try {
      await api.post(`/nutrition/meals/items/${item.id}/shuffle`, {});
      loadData(); // recargar
    } catch (err: any) {
      alert(err.message || "No se pudo realizar el shuffle mágico");
    }
  };

  const handleGenerateWeek = async () => {
    try {
      setLoading(true);
      await api.post("/nutrition/generate-week", { start_date: selectedDate });
      await loadData();
      alert("¡Plan semanal generado con éxito!");
    } catch (err: any) {
      alert(err.message || "Error al generar el plan semanal");
    } finally {
      setLoading(false);
    }
  };

  const handleCreateDefaultTemplate = async () => {
    try {
      setLoading(true);
      await api.post("/nutrition/templates/default", {});
      alert("Plantilla por defecto generada.");
    } catch (err: any) {
      alert(err.message || "Error al generar la plantilla");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const calculateSwap = async () => {
      if (!originalItem || !swapTargetFoodId) {
        setSwapResult(null);
        return;
      }
      try {
        const result = await api.post<SwapResponse>("/nutrition/swap-food", {
          original_food_id: originalItem.food.id,
          original_quantity: originalItem.quantity,
          target_food_id: swapTargetFoodId,
          match_nutrient: swapMatchNutrient
        });
        setSwapResult(result);
      } catch (err: any) {
        alert(err.message || "No se pudo realizar el cuadre macro-nutricional.");
        setSwapTargetFoodId("");
        setSwapResult(null);
      }
    };

    calculateSwap();
  }, [swapTargetFoodId, swapMatchNutrient, originalItem]);

  const confirmSwap = async () => {
    if (!originalItem || !swapResult || !activeMealId) return;
    try {
      await api.delete(`/nutrition/meals/items/${originalItem.id}`);
      await api.post(`/nutrition/meals/${activeMealId}/items`, {
        food_id: swapResult.target_food.id,
        quantity: swapResult.target_quantity
      });
      setShowSwapModal(false);
      setOriginalItem(null);
      setSwapResult(null);
      loadData();
    } catch (err) {
      console.error(err);
    }
  };

  const filteredFoods = foods.filter((f) =>
    f.name.toLowerCase().includes(searchQuery.toLowerCase())
  );

  let consumedCal = 0;
  let consumedProt = 0;
  let consumedCarb = 0;
  let consumedFat = 0;

  if (dailyLog) {
    dailyLog.meals.forEach((m) => {
      m.meal_items.forEach((item) => {
        consumedCal += item.calculated_calories;
        consumedProt += item.calculated_protein;
        consumedCarb += item.calculated_carbs;
        consumedFat += item.calculated_fat;
      });
    });
  }

  return (
    <div className="content-area">
      <div className="page-header" style={{ flexWrap: "wrap", gap: "1rem" }}>
        <div>
          <h1 className="page-title">Nutrición Inteligente</h1>
          <p className="page-subtitle">Genera dietas y cuadra tus macros con un clic.</p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem" }}>
          <button className="btn btn-outline" onClick={() => setShowFoodModal(true)}>Nuevo Alimento</button>
        </div>
      </div>

      <div style={{ display: "flex", gap: "1rem", marginBottom: "2rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "1rem" }}>
        <button 
          className={`btn ${activeTab === 'diario' ? 'btn-primary' : 'btn-outline'}`}
          onClick={() => setActiveTab('diario')}
        >
          Registro Diario
        </button>
        <button 
          className={`btn ${activeTab === 'semanal' ? 'btn-primary' : 'btn-outline'}`}
          onClick={() => setActiveTab('semanal')}
        >
          Plan Semanal
        </button>
        <button 
          className={`btn ${activeTab === 'plantilla' ? 'btn-primary' : 'btn-outline'}`}
          onClick={() => setActiveTab('plantilla')}
        >
          Plantilla Maestra
        </button>
      </div>

      {loading ? (
        <div style={{ textAlign: "center", color: "var(--text-secondary)", padding: "2rem" }}>Cargando información nutricional...</div>
      ) : (
        <>
          {activeTab === 'diario' && (
            <div style={{ display: "flex", flexDirection: "column", gap: "2rem" }}>
              {/* Selector de Fecha */}
              <div className="glass-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.8rem 1.5rem" }}>
                <button className="btn btn-outline" style={{ padding: "0.4rem" }} onClick={handlePrevDate}>
                  <ChevronLeft size={20} />
                </button>
                <span style={{ fontSize: "1.1rem", fontWeight: 700 }}>
                  {new Date(selectedDate + "T00:00:00").toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "long", year: "numeric" })}
                </span>
                <button className="btn btn-outline" style={{ padding: "0.4rem" }} onClick={handleNextDate}>
                  <ChevronRight size={20} />
                </button>
              </div>

              {macroTarget && (
                <div className="glass-card" style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: "1.5rem" }}>
                  <div>
                    <span className="stat-lbl">Calorías</span>
                    <div className="stat-val" style={{ color: "var(--color-secondary)" }}>
                      {Math.round(consumedCal)} <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>/ {macroTarget.calories} kcal</span>
                    </div>
                    <div style={{ height: "6px", background: "rgba(255,255,255,0.05)", borderRadius: "3px", marginTop: "0.5rem" }}>
                      <div style={{ height: "100%", background: "var(--color-secondary)", width: `${Math.min((consumedCal / macroTarget.calories) * 100, 100)}%`, borderRadius: "3px" }} />
                    </div>
                  </div>

                  <div>
                    <span className="stat-lbl">Proteínas</span>
                    <div className="stat-val" style={{ color: "#a78bfa" }}>
                      {Math.round(consumedProt)}g <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>/ {macroTarget.protein}g</span>
                    </div>
                    <div style={{ height: "6px", background: "rgba(255,255,255,0.05)", borderRadius: "3px", marginTop: "0.5rem" }}>
                      <div style={{ height: "100%", background: "#a78bfa", width: `${Math.min((consumedProt / macroTarget.protein) * 100, 100)}%`, borderRadius: "3px" }} />
                    </div>
                  </div>

                  <div>
                    <span className="stat-lbl">Carbohidratos</span>
                    <div className="stat-val" style={{ color: "#fb7185" }}>
                      {Math.round(consumedCarb)}g <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>/ {macroTarget.carbs}g</span>
                    </div>
                    <div style={{ height: "6px", background: "rgba(255,255,255,0.05)", borderRadius: "3px", marginTop: "0.5rem" }}>
                      <div style={{ height: "100%", background: "#fb7185", width: `${Math.min((consumedCarb / macroTarget.carbs) * 100, 100)}%`, borderRadius: "3px" }} />
                    </div>
                  </div>

                  <div>
                    <span className="stat-lbl">Grasas</span>
                    <div className="stat-val" style={{ color: "#fbbf24" }}>
                      {Math.round(consumedFat)}g <span style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>/ {macroTarget.fat}g</span>
                    </div>
                    <div style={{ height: "6px", background: "rgba(255,255,255,0.05)", borderRadius: "3px", marginTop: "0.5rem" }}>
                      <div style={{ height: "100%", background: "#fbbf24", width: `${Math.min((consumedFat / macroTarget.fat) * 100, 100)}%`, borderRadius: "3px" }} />
                    </div>
                  </div>
                </div>
              )}

              {/* Registro de Comidas */}
              <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
                {dailyLog?.meals.map((meal) => {
                  let mealCal = 0;
                  let mealProt = 0;
                  let mealCarb = 0;
                  let mealFat = 0;

                  meal.meal_items.forEach((item) => {
                    mealCal += item.calculated_calories;
                    mealProt += item.calculated_protein;
                    mealCarb += item.calculated_carbs;
                    mealFat += item.calculated_fat;
                  });

                  return (
                    <div key={meal.id} className="glass-card">
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.8rem", marginBottom: "1rem", flexWrap: "wrap", gap: "0.5rem" }}>
                        <div style={{ display: "flex", alignItems: "center", gap: "0.6rem" }}>
                          <Coffee size={20} color="var(--color-primary)" />
                          <h3 style={{ fontSize: "1.1rem", fontWeight: 700 }}>{meal.name}</h3>
                          <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)", fontWeight: 500 }}>
                            ({Math.round(mealCal)} kcal | P: {Math.round(mealProt)}g | C: {Math.round(mealCarb)}g | G: {Math.round(mealFat)}g)
                          </span>
                        </div>
                        
                        <button
                          className="btn btn-outline"
                          style={{ padding: "0.3rem 0.6rem", fontSize: "0.8rem" }}
                          onClick={() => {
                            setActiveMealId(meal.id);
                            setShowAddModal(true);
                          }}
                        >
                          <Plus size={14} /> Añadir Alimento
                        </button>
                      </div>

                      {meal.meal_items.length === 0 ? (
                        <div style={{ color: "var(--text-muted)", fontSize: "0.85rem", padding: "0.5rem 0" }}>No has añadido alimentos a esta comida.</div>
                      ) : (
                        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.9rem" }}>
                          <thead>
                            <tr style={{ borderBottom: "1px solid rgba(255,255,255,0.03)", textAlign: "left", color: "var(--text-muted)", fontSize: "0.8rem" }}>
                              <th style={{ padding: "0.5rem 0" }}>Alimento</th>
                              <th style={{ padding: "0.5rem 0", textAlign: "right" }}>Cantidad</th>
                              <th style={{ padding: "0.5rem 0", textAlign: "right" }}>Calorías</th>
                              <th style={{ padding: "0.5rem 0", textAlign: "right" }}>Prot</th>
                              <th style={{ padding: "0.5rem 0", textAlign: "right" }}>Carb</th>
                              <th style={{ padding: "0.5rem 0", textAlign: "right" }}>Grasas</th>
                              <th style={{ padding: "0.5rem 0", width: "100px" }}></th>
                            </tr>
                          </thead>
                          <tbody>
                            {meal.meal_items.map((item) => (
                              <tr key={item.id} style={{ borderBottom: "1px solid rgba(255,255,255,0.02)" }}>
                                <td style={{ padding: "0.5rem 0", fontWeight: 500 }}>{item.food.name}</td>
                                <td style={{ padding: "0.5rem 0", textAlign: "right", color: "var(--text-secondary)" }}>{Math.round(item.quantity)}g</td>
                                <td style={{ padding: "0.5rem 0", textAlign: "right" }}>{Math.round(item.calculated_calories)} kcal</td>
                                <td style={{ padding: "0.5rem 0", textAlign: "right" }}>{Math.round(item.calculated_protein)}g</td>
                                <td style={{ padding: "0.5rem 0", textAlign: "right" }}>{Math.round(item.calculated_carbs)}g</td>
                                <td style={{ padding: "0.5rem 0", textAlign: "right" }}>{Math.round(item.calculated_fat)}g</td>
                                <td style={{ padding: "0.5rem 0", textAlign: "right" }}>
                                  <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.5rem" }}>
                                    <button
                                      onClick={() => handleMagicShuffle(item)}
                                      title="Shuffle Mágico"
                                      style={{ background: "none", border: "none", color: "#a78bfa", cursor: "pointer" }}
                                    >
                                      <Sparkles size={14} />
                                    </button>
                                    <button
                                      onClick={() => {
                                        setActiveMealId(meal.id);
                                        openSwapDialog(item);
                                      }}
                                      title="Sustituir Alimento Manual"
                                      style={{ background: "none", border: "none", color: "var(--color-secondary)", cursor: "pointer" }}
                                    >
                                      <RefreshCw size={14} />
                                    </button>
                                    <button
                                      onClick={() => handleRemoveItem(item.id)}
                                      title="Eliminar Alimento"
                                      style={{ background: "none", border: "none", color: "var(--color-accent)", cursor: "pointer" }}
                                    >
                                      <Trash2 size={14} />
                                    </button>
                                  </div>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      )}
                    </div>
                  );
                })}
              </div>

              {dailyLog && (
                <div className="glass-card" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem" }}>
                  <div style={{ display: "flex", alignItems: "center", gap: "0.8rem" }}>
                    <div style={{ background: "rgba(59, 130, 246, 0.1)", padding: "0.8rem", borderRadius: "50%" }}>
                      <Droplet size={24} color="#3b82f6" />
                    </div>
                    <div>
                      <h3 style={{ fontSize: "1.1rem", fontWeight: 700 }}>Registro de Hidratación</h3>
                      <span style={{ fontSize: "0.9rem", color: "var(--text-secondary)" }}>
                        Llevas consumidos <strong style={{ color: "var(--text-primary)" }}>{dailyLog.water_intake_ml} ml</strong> de agua hoy.
                      </span>
                    </div>
                  </div>
                  
                  <div style={{ display: "flex", gap: "0.5rem" }}>
                    <button className="btn btn-outline" style={{ borderColor: "#3b82f6", color: "#3b82f6" }} onClick={() => handleAddWater(-250)}>-</button>
                    <button className="btn btn-primary" style={{ background: "#3b82f6", boxShadow: "none" }} onClick={() => handleAddWater(250)}>+ 250ml</button>
                    <button className="btn btn-primary" style={{ background: "#2563eb", boxShadow: "none" }} onClick={() => handleAddWater(500)}>+ 500ml</button>
                  </div>
                </div>
              )}
            </div>
          )}

          {activeTab === 'semanal' && (
            <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem" }}>
              <div className="glass-card" style={{ border: "1px solid var(--color-primary)" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem", flexWrap: "wrap", gap: "1rem" }}>
                  <div>
                    <h2 style={{ fontSize: "1.3rem", fontWeight: 700, display: "flex", alignItems: "center", gap: "0.5rem", color: "var(--color-primary)" }}>
                      <Sparkles size={20} /> Generador de Dieta Semanal Inteligente
                    </h2>
                    <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginTop: "0.25rem" }}>
                      Diseña un menú de Lunes a Viernes con raciones redondas (sin decimales), respetando tus alérgenos, descartando alimentos vetados y comidas favoritas, número de comidas y cuadrando tus macros (P, C, G) a ±10g y calorías a ±100 kcal.
                    </p>
                  </div>

                  <button className="btn btn-primary" onClick={handleGenerateWeek} style={{ gap: "0.5rem", display: "flex", alignItems: "center", padding: "0.6rem 1.2rem", fontWeight: 700 }}>
                    <Sparkles size={18} /> Generar Plan Semanal con IA
                  </button>
                </div>

                {/* Resumen de Preferencias y Filtros Activos */}
                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))", gap: "1rem", background: "rgba(255,255,255,0.02)", padding: "1rem", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)", fontSize: "0.85rem" }}>
                  <div>
                    <strong style={{ color: "var(--color-secondary)", display: "block", marginBottom: "0.25rem" }}>🎯 Objetivo Calórico</strong>
                    {macroTarget ? (
                      <span>{Math.round(macroTarget.calories)} kcal (P: {Math.round(macroTarget.protein)}g | C: {Math.round(macroTarget.carbs)}g | G: {Math.round(macroTarget.fat)}g)</span>
                    ) : (
                      <span style={{ color: "var(--text-muted)" }}>Calcula tus macros en Perfil</span>
                    )}
                  </div>

                  <div>
                    <strong style={{ color: "var(--color-primary)", display: "block", marginBottom: "0.25rem" }}>🍽️ Comidas al Día</strong>
                    <span>{userProfile?.meals_count || 3} comidas configuradas</span>
                  </div>

                  <div>
                    <strong style={{ color: "#fb7185", display: "block", marginBottom: "0.25rem" }}>🛡️ Alérgenos Excluidos</strong>
                    {userProfile?.allergens ? (
                      <span style={{ color: "#fb7185" }}>{userProfile.allergens}</span>
                    ) : (
                      <span style={{ color: "var(--text-muted)" }}>Ninguno seleccionado</span>
                    )}
                  </div>

                  <div>
                    <strong style={{ color: "#f87171", display: "block", marginBottom: "0.25rem" }}>🚫 Alimentos Vetados</strong>
                    {userProfile?.disliked_foods ? (
                      <span>{userProfile.disliked_foods}</span>
                    ) : (
                      <span style={{ color: "var(--text-muted)" }}>Ninguno vetado</span>
                    )}
                  </div>

                  <div>
                    <strong style={{ color: "#34d399", display: "block", marginBottom: "0.25rem" }}>⭐ Favoritos Priorizados</strong>
                    {userProfile?.favorite_foods ? (
                      <span style={{ color: "#34d399" }}>{userProfile.favorite_foods}</span>
                    ) : (
                      <span style={{ color: "var(--text-muted)" }}>Ninguno específico</span>
                    )}
                  </div>
                </div>

                <div style={{ marginTop: "1rem", fontSize: "0.8rem", color: "var(--text-muted)" }}>
                  💡 Para modificar tus alérgenos, gustos personales o calcular tus macros ideales, ve a la sección <strong>Perfil</strong>.
                </div>
              </div>

              {/* Selector de fecha de inicio y acceso a días de la semana */}
              <div className="glass-card">
                <h3 style={{ fontSize: "1.1rem", fontWeight: 700, marginBottom: "0.8rem" }}>Semana Activa</h3>
                <div style={{ display: "flex", alignItems: "center", gap: "1rem", flexWrap: "wrap", marginBottom: "1rem" }}>
                  <label style={{ fontSize: "0.85rem", color: "var(--text-secondary)" }}>Fecha de inicio (Lunes):</label>
                  <input
                    type="date"
                    className="form-input"
                    style={{ maxWidth: "200px" }}
                    value={selectedDate}
                    onChange={(e) => setSelectedDate(e.target.value)}
                  />
                </div>

                <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginBottom: "1rem" }}>
                  Días del menú semanal generado. Haz clic en cualquiera para abrir su desglose en el <strong>Registro Diario</strong>:
                </p>

                <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))", gap: "0.8rem" }}>
                  {["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"].map((dayName, idx) => {
                    const d = new Date(selectedDate + "T00:00:00");
                    d.setDate(d.getDate() + idx);
                    const iso = d.toISOString().split("T")[0];
                    const isSelected = iso === selectedDate;
                    return (
                      <button
                        key={dayName}
                        onClick={() => {
                          setSelectedDate(iso);
                          setActiveTab("diario");
                        }}
                        className={`btn ${isSelected ? "btn-primary" : "btn-outline"}`}
                        style={{ display: "flex", flexDirection: "column", padding: "0.6rem 0.8rem", alignItems: "center", gap: "0.2rem" }}
                      >
                        <span style={{ fontWeight: 700 }}>{dayName}</span>
                        <span style={{ fontSize: "0.75rem", opacity: 0.8 }}>{d.toLocaleDateString("es-ES", { day: "numeric", month: "short" })}</span>
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'plantilla' && (
            <div>
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
                <h2>Plantilla Maestra</h2>
                <button className="btn btn-outline" onClick={handleCreateDefaultTemplate}>Generar Plantilla por Defecto</button>
              </div>
              <p style={{ color: "var(--text-secondary)" }}>
                Aquí se configuran los slots para tu semana de Lunes a Viernes. Cada slot define un porcentaje de macros a cubrir con una categoría específica (ej. Proteína Magra).
              </p>
            </div>
          )}
        </>
      )}

      {/* MODAL PARA AGREGAR ALIMENTO A UNA COMIDA */}
      {showAddModal && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div className="modal-header">
              <h3 className="modal-title">Añadir Alimento</h3>
              <button className="close-btn" onClick={() => setShowAddModal(false)}>×</button>
            </div>
            
            <form onSubmit={handleAddItem}>
              <div className="form-group">
                <label className="form-label">Buscar Alimento</label>
                <input
                  type="text"
                  className="form-input"
                  placeholder="Escribe para buscar..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label">Selecciona el Alimento</label>
                <select
                  className="form-select"
                  value={selectedFoodId}
                  onChange={(e) => setSelectedFoodId(e.target.value)}
                  required
                >
                  <option value="">-- Elige un alimento --</option>
                  {filteredFoods.map((f) => (
                    <option key={f.id} value={f.id}>
                      {f.name} ({f.calories_per_100g} kcal / 100g)
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Cantidad (Gramos o ml)</label>
                <input
                  type="number"
                  className="form-input"
                  value={itemQuantity}
                  onChange={(e) => setItemQuantity(e.target.value)}
                  placeholder="100"
                  required
                />
              </div>

              <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.8rem", marginTop: "1.5rem" }}>
                <button type="button" className="btn btn-outline" onClick={() => setShowAddModal(false)}>Cancelar</button>
                <button type="submit" className="btn btn-primary">Añadir</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL PARA CREAR UN ALIMENTO PERSONALIZADO */}
      {showFoodModal && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div className="modal-header">
              <h3 className="modal-title">Nuevo Alimento Personalizado</h3>
              <button className="close-btn" onClick={() => setShowFoodModal(false)}>×</button>
            </div>

            <form onSubmit={handleCreateFood}>
              <div className="form-group">
                <label className="form-label">Nombre del Alimento</label>
                <input
                  type="text"
                  className="form-input"
                  value={newFoodName}
                  onChange={(e) => setNewFoodName(e.target.value)}
                  placeholder="ej. Arroz Integral"
                  required
                />
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                <div className="form-group">
                  <label className="form-label">Kcal por 100g</label>
                  <input
                    type="number"
                    step="0.1"
                    className="form-input"
                    value={newFoodCal}
                    onChange={(e) => setNewFoodCal(e.target.value)}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Proteínas por 100g</label>
                  <input
                    type="number"
                    step="0.1"
                    className="form-input"
                    value={newFoodProt}
                    onChange={(e) => setNewFoodProt(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
                <div className="form-group">
                  <label className="form-label">Carbohidratos por 100g</label>
                  <input
                    type="number"
                    step="0.1"
                    className="form-input"
                    value={newFoodCarb}
                    onChange={(e) => setNewFoodCarb(e.target.value)}
                    required
                  />
                </div>
                <div className="form-group">
                  <label className="form-label">Grasas por 100g</label>
                  <input
                    type="number"
                    step="0.1"
                    className="form-input"
                    value={newFoodFat}
                    onChange={(e) => setNewFoodFat(e.target.value)}
                    required
                  />
                </div>
              </div>

              <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.8rem", marginTop: "1.5rem" }}>
                <button type="button" className="btn btn-outline" onClick={() => setShowFoodModal(false)}>Cancelar</button>
                <button type="submit" className="btn btn-primary">Crear Alimento</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL DE SUSTITUCIÓN INTELIGENTE (SMART DIET ROTATION) */}
      {showSwapModal && originalItem && (
        <div className="modal-overlay">
          <div className="modal-content" style={{ maxWidth: "550px" }}>
            <div className="modal-header">
              <h3 className="modal-title">Sustitución Inteligente</h3>
              <button className="close-btn" onClick={() => setShowSwapModal(false)}>×</button>
            </div>

            <div style={{ background: "rgba(255,255,255,0.02)", padding: "1rem", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)", marginBottom: "1.2rem", fontSize: "0.85rem" }}>
              Vas a reemplazar: <strong>{originalItem.quantity}g de {originalItem.food.name}</strong>
              <div style={{ color: "var(--text-secondary)", marginTop: "0.25rem" }}>
                Macros: {Math.round(originalItem.calculated_calories)} kcal | P: {originalItem.calculated_protein}g | C: {originalItem.calculated_carbs}g | G: {originalItem.calculated_fat}g
              </div>
            </div>

            <div className="form-group">
              <label className="form-label">Nutriente Objetivo para el Cuadre</label>
              <select
                className="form-select"
                value={swapMatchNutrient}
                onChange={(e) => setSwapMatchNutrient(e.target.value)}
              >
                <option value="carbs">Carbohidratos (Ideal para arroces, patatas, avena)</option>
                <option value="protein">Proteínas (Ideal para pollo, carne, pescados)</option>
                <option value="fat">Grasas (Ideal para aceites, aguacates)</option>
                <option value="calories">Calorías Totales</option>
              </select>
            </div>

            <div className="form-group" style={{ marginBottom: "1.5rem" }}>
              <label className="form-label">Sustituir por</label>
              <select
                className="form-select"
                value={swapTargetFoodId}
                onChange={(e) => setSwapTargetFoodId(e.target.value)}
                required
              >
                <option value="">-- Selecciona alimento de intercambio --</option>
                {foods.filter(f => f.id !== originalItem.food.id).map((f) => (
                  <option key={f.id} value={f.id}>
                    {f.name}
                  </option>
                ))}
              </select>
            </div>

            {swapResult && (
              <div style={{ marginBottom: "1.5rem" }}>
                <div style={{ textAlign: "center", padding: "1rem", background: "rgba(6, 182, 212, 0.1)", borderRadius: "var(--radius-sm)", border: "1px solid rgba(6, 182, 212, 0.3)", marginBottom: "1.2rem" }}>
                  <span style={{ fontSize: "0.95rem" }}>Debes consumir exactamente:</span>
                  <div style={{ fontSize: "1.6rem", fontWeight: 800, color: "var(--color-secondary)", margin: "0.25rem 0" }}>
                    {swapResult.target_quantity}g
                  </div>
                  <span style={{ fontSize: "0.9rem", fontWeight: 600 }}>de {swapResult.target_food.name}</span>
                </div>

                <div style={{ fontSize: "0.85rem" }}>
                  <h4 style={{ fontWeight: 700, marginBottom: "0.5rem" }}>Comparación Nutricional</h4>
                  <table style={{ width: "100%", borderCollapse: "collapse" }}>
                    <thead>
                      <tr style={{ borderBottom: "1px solid var(--border-color)", textAlign: "left", color: "var(--text-muted)" }}>
                        <th style={{ padding: "0.3rem 0" }}>Macronutriente</th>
                        <th style={{ padding: "0.3rem 0" }}>Antes ({originalItem.food.name})</th>
                        <th style={{ padding: "0.3rem 0" }}>Después ({swapResult.target_food.name})</th>
                      </tr>
                    </thead>
                    <tbody>
                      <tr>
                        <td style={{ padding: "0.3rem 0" }}>Calorías</td>
                        <td style={{ padding: "0.3rem 0" }}>{Math.round(swapResult.original_calories)} kcal</td>
                        <td style={{ padding: "0.3rem 0" }}>{Math.round(swapResult.new_calories)} kcal</td>
                      </tr>
                      <tr style={{ color: swapMatchNutrient === 'protein' ? 'var(--color-secondary)' : 'inherit', fontWeight: swapMatchNutrient === 'protein' ? 'bold' : 'normal' }}>
                        <td style={{ padding: "0.3rem 0" }}>Proteínas</td>
                        <td style={{ padding: "0.3rem 0" }}>{Math.round(swapResult.original_protein)}g</td>
                        <td style={{ padding: "0.3rem 0" }}>{Math.round(swapResult.new_protein)}g</td>
                      </tr>
                      <tr style={{ color: swapMatchNutrient === 'carbs' ? 'var(--color-secondary)' : 'inherit', fontWeight: swapMatchNutrient === 'carbs' ? 'bold' : 'normal' }}>
                        <td style={{ padding: "0.3rem 0" }}>Carbohidratos</td>
                        <td style={{ padding: "0.3rem 0" }}>{Math.round(swapResult.original_carbs)}g</td>
                        <td style={{ padding: "0.3rem 0" }}>{Math.round(swapResult.new_carbs)}g</td>
                      </tr>
                      <tr style={{ color: swapMatchNutrient === 'fat' ? 'var(--color-secondary)' : 'inherit', fontWeight: swapMatchNutrient === 'fat' ? 'bold' : 'normal' }}>
                        <td style={{ padding: "0.3rem 0" }}>Grasas</td>
                        <td style={{ padding: "0.3rem 0" }}>{Math.round(swapResult.original_fat)}g</td>
                        <td style={{ padding: "0.3rem 0" }}>{Math.round(swapResult.new_fat)}g</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.8rem", marginTop: "1.5rem" }}>
              <button type="button" className="btn btn-outline" onClick={() => setShowSwapModal(false)}>Cancelar</button>
              <button type="button" className="btn btn-primary" onClick={confirmSwap} disabled={!swapResult}>
                Confirmar Intercambio
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
