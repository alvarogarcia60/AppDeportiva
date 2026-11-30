import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import { todayLocal } from "../utils/date";
import { TrendingUp, Scale, Target, Activity, Calendar } from "lucide-react";

interface BodyStat {
  id: string;
  weight: number;
  body_fat_percentage?: number;
  recorded_at: string;
}

interface ExercisePoint {
  date: string;
  max_weight: number;
  estimated_1rm: number;
}

interface ExerciseProgress {
  exercise_id: string;
  exercise_name: string;
  muscle_group: string;
  history: ExercisePoint[];
}

interface DashboardData {
  weight_history: BodyStat[];
  exercise_progress: ExerciseProgress[];
}

interface DailyMealItem {
  calculated_calories: number;
  calculated_protein: number;
  calculated_carbs: number;
  calculated_fat: number;
}

interface DailyMeal {
  meal_items: DailyMealItem[];
}

interface DailyLog {
  water_intake_ml: number;
  meals: DailyMeal[];
}

interface MacroTarget {
  calories: number;
  protein: number;
  carbs: number;
  fat: number;
}

export const Dashboard: React.FC = () => {
  const [loading, setLoading] = useState(true);
  const [data, setData] = useState<DashboardData | null>(null);
  const [dailyLog, setDailyLog] = useState<DailyLog | null>(null);
  const [macroTarget, setMacroTarget] = useState<MacroTarget | null>(null);
  const [selectedExerciseId, setSelectedExerciseId] = useState<string>("");

  useEffect(() => {
    const fetchData = async () => {
      try {
        const todayStr = todayLocal();
        
        // Cargar Dashboard (peso y marcas)
        const dashData = await api.get<DashboardData>("/stats/dashboard");
        setData(dashData);

        if (dashData.exercise_progress.length > 0) {
          setSelectedExerciseId(dashData.exercise_progress[0].exercise_id);
        }

        // Cargar diario de comidas de hoy
        const log = await api.get<DailyLog>(`/nutrition/daily-logs/${todayStr}`);
        setDailyLog(log);

        // Cargar metas de macros
        const targets = await api.get<MacroTarget[]>("/nutrition/macro-targets");
        if (targets.length > 0) {
          setMacroTarget(targets[0]); // El más reciente
        }
      } catch (err) {
        console.error("Error al cargar dashboard:", err);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, []);

  if (loading) {
    return <div style={{ padding: "2rem", textAlign: "center", color: "var(--text-secondary)" }}>Cargando dashboard...</div>;
  }

  // Cálculos de Nutrición de hoy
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

  // Peso actual y progreso
  const latestWeight = data && data.weight_history.length > 0 
    ? data.weight_history[data.weight_history.length - 1].weight 
    : null;
  const initialWeight = data && data.weight_history.length > 0 
    ? data.weight_history[0].weight 
    : null;
  const weightChange = latestWeight && initialWeight ? latestWeight - initialWeight : 0;

  // Gráfico SVG personalizado para el historial
  const renderSVGChart = (points: { xLabel: string; yValue: number }[], color: string = "#8b5cf6") => {
    if (points.length < 2) {
      return (
        <div style={{ height: "200px", display: "flex", alignItems: "center", justifyContent: "center", color: "var(--text-muted)", border: "1px dashed var(--border-color)", borderRadius: "var(--radius-md)" }}>
          Se requieren al menos 2 registros históricos para graficar la progresión.
        </div>
      );
    }

    const width = 500;
    const height = 200;
    const padding = 30;

    const yValues = points.map((p) => p.yValue);
    const minY = Math.min(...yValues) * 0.95;
    const maxY = Math.max(...yValues) * 1.05;
    const rangeY = maxY - minY || 1;

    // Generar coordenadas de puntos en el canvas SVG
    const svgPoints = points.map((p, idx) => {
      const x = padding + (idx / (points.length - 1)) * (width - padding * 2);
      const y = height - padding - ((p.yValue - minY) / rangeY) * (height - padding * 2);
      return { x, y, label: p.xLabel, val: p.yValue };
    });

    const pathData = svgPoints.reduce((acc, p, idx) => {
      return acc + `${idx === 0 ? "M" : "L"} ${p.x} ${p.y}`;
    }, "");

    const areaData = pathData + ` L ${svgPoints[svgPoints.length - 1].x} ${height - padding} L ${svgPoints[0].x} ${height - padding} Z`;

    return (
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height: "auto" }}>
        <defs>
          <linearGradient id={`grad-${color}`} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.3" />
            <stop offset="100%" stopColor={color} stopOpacity="0.0" />
          </linearGradient>
        </defs>
        
        {/* Grilla horizontal de referencia */}
        <line x1={padding} y1={padding} x2={width - padding} y2={padding} stroke="var(--border-color)" strokeDasharray="4 4" />
        <line x1={padding} y1={height / 2} x2={width - padding} y2={height / 2} stroke="var(--border-color)" strokeDasharray="4 4" />
        <line x1={padding} y1={height - padding} x2={width - padding} y2={height - padding} stroke="var(--border-color)" />

        {/* Área rellena */}
        <path d={areaData} fill={`url(#grad-${color})`} />

        {/* Línea de tendencia */}
        <path d={pathData} fill="none" stroke={color} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />

        {/* Puntos y etiquetas */}
        {svgPoints.map((p, idx) => (
          <g key={idx}>
            <circle cx={p.x} cy={p.y} r="5" fill={color} stroke="var(--bg-dark)" strokeWidth="2" />
            
            {/* Solo mostrar etiqueta cada 2-3 puntos o el primero/último para no saturar */}
            {(idx === 0 || idx === svgPoints.length - 1 || svgPoints.length < 5) && (
              <>
                <text x={p.x} y={p.y - 12} fill="var(--text-primary)" fontSize="10" textAnchor="middle" fontWeight="bold">
                  {p.val}
                </text>
                <text x={p.x} y={height - 10} fill="var(--text-muted)" fontSize="9" textAnchor="middle">
                  {p.label.split("-").slice(1).join("/")} {/* MM/DD */}
                </text>
              </>
            )}
          </g>
        ))}
      </svg>
    );
  };

  const selectedExercise = data?.exercise_progress.find((ex) => ex.exercise_id === selectedExerciseId);
  const exerciseChartPoints = selectedExercise
    ? selectedExercise.history.map((pt) => ({ xLabel: pt.date, yValue: pt.estimated_1rm }))
    : [];

  const weightChartPoints = data
    ? data.weight_history.map((pt) => ({ xLabel: pt.recorded_at, yValue: pt.weight }))
    : [];

  return (
    <div className="content-area">
      <div className="page-header">
        <div>
          <h1 className="page-title">Panel de Control</h1>
          <p className="page-subtitle">Progreso consolidado de tus entrenamientos y alimentación diaria.</p>
        </div>
        <div style={{ display: "flex", gap: "0.5rem", color: "var(--text-secondary)", fontSize: "0.9rem", alignItems: "center" }} className="glass-card">
          <Calendar size={18} color="var(--color-secondary)" />
          <span>Hoy: {new Date().toLocaleDateString("es-ES", { weekday: "long", day: "numeric", month: "short" })}</span>
        </div>
      </div>

      {/* Tarjetas de Resumen Rápido */}
      <div className="stats-summary-grid">
        <div className="stat-box glass-card">
          <div>
            <span className="stat-lbl">Peso Actual</span>
            <div className="stat-val">{latestWeight ? `${latestWeight} kg` : "N/A"}</div>
            {latestWeight && (
              <span style={{ fontSize: "0.8rem", color: weightChange <= 0 ? "var(--color-success)" : "var(--color-accent)", fontWeight: 600 }}>
                {weightChange <= 0 ? `Perdido: ${Math.abs(weightChange).toFixed(1)} kg` : `Subido: +${weightChange.toFixed(1)} kg`}
              </span>
            )}
          </div>
          <Scale size={28} color="var(--color-primary)" />
        </div>

        <div className="stat-box glass-card">
          <div>
            <span className="stat-lbl">Consumo Calórico</span>
            <div className="stat-val">{Math.round(consumedCal)} kcal</div>
            {macroTarget && (
              <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                Meta: {macroTarget.calories} kcal ({Math.round((consumedCal / macroTarget.calories) * 100)}%)
              </span>
            )}
          </div>
          <Target size={28} color="var(--color-secondary)" />
        </div>

        <div className="stat-box glass-card">
          <div>
            <span className="stat-lbl">Agua Consumida</span>
            <div className="stat-val">{dailyLog ? dailyLog.water_intake_ml : 0} ml</div>
            <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>Objetivo: 2500 ml</span>
          </div>
          <Activity size={28} color="#3b82f6" />
        </div>
      </div>

      {/* Grid del Dashboard */}
      <div className="dashboard-grid" style={{ marginBottom: "2rem" }}>
        {/* Progreso de Nutrición */}
        <div className="glass-card">
          <h2 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "1.5rem", display: "flex", gap: "0.5rem", alignItems: "center" }}>
            <Target color="var(--color-secondary)" size={20} />
            Metas y Macros Diarios
          </h2>
          
          {!macroTarget ? (
            <div style={{ textAlign: "center", padding: "2rem", color: "var(--text-secondary)" }}>
              No has definido metas macro-nutricionales todavía. Ve al módulo de Perfil para establecerlas.
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "1.2rem" }}>
              {/* Calorías */}
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.9rem", marginBottom: "0.4rem" }}>
                  <span style={{ fontWeight: 600 }}>Calorías</span>
                  <span style={{ color: "var(--text-secondary)" }}>{Math.round(consumedCal)} / {macroTarget.calories} kcal</span>
                </div>
                <div style={{ height: "10px", background: "rgba(255,255,255,0.05)", borderRadius: "5px", overflow: "hidden" }}>
                  <div style={{
                    height: "100%",
                    background: "linear-gradient(90deg, var(--color-secondary), #0891b2)",
                    width: `${Math.min((consumedCal / macroTarget.calories) * 100, 100)}%`,
                    borderRadius: "5px",
                    transition: "width 0.4s ease"
                  }} />
                </div>
              </div>

              {/* Proteínas */}
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.9rem", marginBottom: "0.4rem" }}>
                  <span style={{ fontWeight: 600 }}>Proteínas</span>
                  <span style={{ color: "var(--text-secondary)" }}>{Math.round(consumedProt)} / {macroTarget.protein}g</span>
                </div>
                <div style={{ height: "6px", background: "rgba(255,255,255,0.05)", borderRadius: "3px", overflow: "hidden" }}>
                  <div style={{
                    height: "100%",
                    background: "#a78bfa",
                    width: `${Math.min((consumedProt / macroTarget.protein) * 100, 100)}%`,
                    borderRadius: "3px"
                  }} />
                </div>
              </div>

              {/* Carbohidratos */}
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.9rem", marginBottom: "0.4rem" }}>
                  <span style={{ fontWeight: 600 }}>Carbohidratos</span>
                  <span style={{ color: "var(--text-secondary)" }}>{Math.round(consumedCarb)} / {macroTarget.carbs}g</span>
                </div>
                <div style={{ height: "6px", background: "rgba(255,255,255,0.05)", borderRadius: "3px", overflow: "hidden" }}>
                  <div style={{
                    height: "100%",
                    background: "#fb7185",
                    width: `${Math.min((consumedCarb / macroTarget.carbs) * 100, 100)}%`,
                    borderRadius: "3px"
                  }} />
                </div>
              </div>

              {/* Grasas */}
              <div>
                <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.9rem", marginBottom: "0.4rem" }}>
                  <span style={{ fontWeight: 600 }}>Grasas</span>
                  <span style={{ color: "var(--text-secondary)" }}>{Math.round(consumedFat)} / {macroTarget.fat}g</span>
                </div>
                <div style={{ height: "6px", background: "rgba(255,255,255,0.05)", borderRadius: "3px", overflow: "hidden" }}>
                  <div style={{
                    height: "100%",
                    background: "#fbbf24",
                    width: `${Math.min((consumedFat / macroTarget.fat) * 100, 100)}%`,
                    borderRadius: "3px"
                  }} />
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Historial de Peso */}
        <div className="glass-card">
          <h2 style={{ fontSize: "1.2rem", fontWeight: 700, marginBottom: "1.5rem", display: "flex", gap: "0.5rem", alignItems: "center" }}>
            <TrendingUp color="var(--color-primary)" size={20} />
            Historial de Peso Corporal
          </h2>
          {renderSVGChart(weightChartPoints, "#8b5cf6")}
        </div>
      </div>

      {/* Fuerza y Marcas */}
      <div className="glass-card" style={{ marginBottom: "2rem" }}>
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: "1rem", marginBottom: "1.5rem" }}>
          <h2 style={{ fontSize: "1.2rem", fontWeight: 700, display: "flex", gap: "0.5rem", alignItems: "center" }}>
            <Activity color="var(--color-secondary)" size={20} />
            Evolución de Marcas (1RM Estimada)
          </h2>
          
          {data && data.exercise_progress.length > 0 && (
            <select
              className="form-select"
              style={{ width: "auto", minWidth: "220px" }}
              value={selectedExerciseId}
              onChange={(e) => setSelectedExerciseId(e.target.value)}
            >
              {data.exercise_progress.map((ex) => (
                <option key={ex.exercise_id} value={ex.exercise_id}>
                  {ex.exercise_name} ({ex.muscle_group})
                </option>
              ))}
            </select>
          )}
        </div>

        {data && data.exercise_progress.length > 0 ? (
          <div>
            {renderSVGChart(exerciseChartPoints, "#06b6d4")}
            <div style={{ marginTop: "1rem", fontSize: "0.85rem", color: "var(--text-secondary)", textAlign: "center" }}>
              * La 1RM (repetición máxima) estimada se calcula usando la fórmula de Epley: peso × (1 + reps/30).
            </div>
          </div>
        ) : (
          <div style={{ textAlign: "center", padding: "3rem", color: "var(--text-muted)", border: "1px dashed var(--border-color)", borderRadius: "var(--radius-md)" }}>
            Registra entrenamientos en la sección del Gimnasio para ver la evolución de tu fuerza aquí.
          </div>
        )}
      </div>
    </div>
  );
};
