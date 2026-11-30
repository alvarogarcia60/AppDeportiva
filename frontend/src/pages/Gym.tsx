import React, { useEffect, useState } from "react";
import { api } from "../services/api";
import { Dumbbell, Plus, Trash2, Calendar, CheckCircle2, Play } from "lucide-react";

interface Exercise {
  id: string;
  name: string;
  muscle_group: string;
  equipment_type: string;
  description?: string;
}

interface RoutineExercise {
  id: string;
  exercise: Exercise;
  order_index: number;
  target_sets: number;
  target_reps: number;
}

interface Routine {
  id: string;
  name: string;
  description?: string;
  created_at: string;
  routine_exercises: RoutineExercise[];
}

interface WorkoutSet {
  id: string;
  set_number: number;
  weight: number;
  reps: number;
  rpe?: number;
  is_completed: boolean;
  exercise: Exercise;
}

interface WorkoutSession {
  id: string;
  name: string;
  date: string;
  notes?: string;
  workout_sets: WorkoutSet[];
}

interface ActiveSet {
  exercise_id: string;
  exercise_name: string;
  set_number: number;
  weight: string;
  reps: string;
  rpe: string;
}

export const Gym: React.FC = () => {
  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [routines, setRoutines] = useState<Routine[]>([]);
  const [history, setHistory] = useState<WorkoutSession[]>([]);
  
  // UI Panels
  const [view, setView] = useState<"list" | "create_routine" | "active_workout" | "exercises">("list");
  
  // Create Routine Form
  const [newRoutineName, setNewRoutineName] = useState("");
  const [newRoutineDesc, setNewRoutineDesc] = useState("");
  const [selectedExs, setSelectedExs] = useState<{ exercise_id: string; target_sets: number; target_reps: number }[]>([]);
  
  // Active Workout Log Form
  const [activeName, setActiveName] = useState("");
  const [activeRoutineId, setActiveRoutineId] = useState<string | undefined>(undefined);
  const [activeNotes, setActiveNotes] = useState("");
  const [activeSets, setActiveSets] = useState<ActiveSet[]>([]);
  
  // Create Custom Exercise Form
  const [exName, setExName] = useState("");
  const [exMuscle, setExMuscle] = useState("Pecho");
  const [exEquip, setExEquip] = useState("Barra");
  const [exDesc, setExDesc] = useState("");
  const [showExModal, setShowExModal] = useState(false);

  useEffect(() => {
    loadAll();
  }, []);

  const loadAll = async () => {
    try {
      const exs = await api.get<Exercise[]>("/workouts/exercises");
      setExercises(exs);
      
      const rts = await api.get<Routine[]>("/workouts/routines");
      setRoutines(rts);
      
      const hist = await api.get<WorkoutSession[]>("/workouts/sessions");
      setHistory(hist);
    } catch (err) {
      console.error("Error al cargar datos:", err);
    }
  };

  // Crear Ejercicio
  const handleCreateExercise = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/workouts/exercises", {
        name: exName,
        muscle_group: exMuscle,
        equipment_type: exEquip,
        description: exDesc
      });
      setExName("");
      setExDesc("");
      setShowExModal(false);
      loadAll();
    } catch (err: any) {
      alert(err.message || "Error al crear el ejercicio");
    }
  };

  // Rutina: añadir ejercicio a la plantilla
  const addExerciseToTemplate = (exId: string) => {
    setSelectedExs([...selectedExs, { exercise_id: exId, target_sets: 3, target_reps: 10 }]);
  };

  const removeExerciseFromTemplate = (idx: number) => {
    setSelectedExs(selectedExs.filter((_, i) => i !== idx));
  };

  // Crear Rutina completa
  const handleSaveRoutine = async () => {
    if (!newRoutineName.trim()) return alert("Asigna un nombre a la rutina");
    if (selectedExs.length === 0) return alert("Añade al menos un ejercicio");
    
    try {
      await api.post("/workouts/routines", {
        name: newRoutineName,
        description: newRoutineDesc,
        routine_exercises: selectedExs.map((se, idx) => ({
          exercise_id: se.exercise_id,
          order_index: idx,
          target_sets: se.target_sets,
          target_reps: se.target_reps
        }))
      });
      setNewRoutineName("");
      setNewRoutineDesc("");
      setSelectedExs([]);
      setView("list");
      loadAll();
    } catch (err) {
      console.error(err);
    }
  };

  const handleDeleteRoutine = async (id: string) => {
    if (!confirm("¿Seguro que deseas eliminar esta rutina?")) return;
    try {
      await api.delete(`/workouts/routines/${id}`);
      loadAll();
    } catch (err) {
      console.error(err);
    }
  };

  const handleGenerateAITraining = async () => {
    if (!confirm("¿Generar rutinas según tu perfil? Se sustituirán las rutinas generadas antes; las que creaste a mano se conservan.")) return;
    try {
      await api.post("/workouts/generate-plan", {});
      alert("¡Plan de entrenamiento generado con éxito!");
      loadAll();
    } catch (err: any) {
      alert(err.message || "Error al generar el plan de entrenamiento (Asegúrate de haber guardado tu Perfil primero).");
    }
  };

  // Activar Entrenamiento desde una Rutina
  const startRoutineWorkout = (routine: Routine) => {
    setActiveName(`Sesión: ${routine.name}`);
    setActiveRoutineId(routine.id);
    setActiveNotes("");
    
    // Pre-poblar los sets a registrar según la plantilla
    const initialSets: ActiveSet[] = [];
    routine.routine_exercises.forEach((re) => {
      for (let s = 1; s <= re.target_sets; s++) {
        initialSets.push({
          exercise_id: re.exercise.id,
          exercise_name: re.exercise.name,
          set_number: s,
          weight: "",
          reps: re.target_reps.toString(),
          rpe: ""
        });
      }
    });
    
    setActiveSets(initialSets);
    setView("active_workout");
  };

  // Empezar entrenamiento libre
  const startFreeWorkout = () => {
    setActiveName("Entrenamiento Libre");
    setActiveRoutineId(undefined);
    setActiveNotes("");
    setActiveSets([]);
    setView("active_workout");
  };

  const addActiveSet = (exercise: Exercise) => {
    // Buscar cuántos sets de este ejercicio ya hay
    const existingSetsCount = activeSets.filter(s => s.exercise_id === exercise.id).length;
    
    setActiveSets([
      ...activeSets,
      {
        exercise_id: exercise.id,
        exercise_name: exercise.name,
        set_number: existingSetsCount + 1,
        weight: "",
        reps: "10",
        rpe: ""
      }
    ]);
  };

  const updateActiveSet = (index: number, field: keyof ActiveSet, value: string) => {
    const copy = [...activeSets];
    copy[index] = { ...copy[index], [field]: value };
    setActiveSets(copy);
  };

  const removeActiveSet = (index: number) => {
    setActiveSets(activeSets.filter((_, i) => i !== index));
  };

  // Guardar Entrenamiento real
  const handleSaveWorkoutSession = async () => {
    if (activeSets.length === 0) return alert("Registra al menos una serie levantada");
    
    // Validar datos ingresados
    const formattedSets = activeSets.map((s) => {
      const weightNum = parseFloat(s.weight);
      const repsNum = parseInt(s.reps);
      const rpeNum = s.rpe ? parseInt(s.rpe) : undefined;
      
      if (isNaN(weightNum) || isNaN(repsNum)) {
        return null;
      }
      
      return {
        exercise_id: s.exercise_id,
        set_number: s.set_number,
        weight: weightNum,
        reps: repsNum,
        rpe: rpeNum,
        is_completed: true
      };
    });

    if (formattedSets.includes(null)) {
      return alert("Por favor, introduce valores numéricos válidos en Peso y Repeticiones de todas las series.");
    }

    try {
      await api.post("/workouts/sessions", {
        routine_id: activeRoutineId,
        name: activeName,
        date: new Date().toISOString(),
        notes: activeNotes,
        workout_sets: formattedSets
      });
      setView("list");
      loadAll();
    } catch (err) {
      console.error(err);
    }
  };

  const handleDeleteSession = async (id: string) => {
    if (!confirm("¿Deseas eliminar este registro de entrenamiento?")) return;
    try {
      await api.delete(`/workouts/sessions/${id}`);
      loadAll();
    } catch (err) {
      console.error(err);
    }
  };

  return (
    <div className="content-area">
      {/* Cabecera dinámica según vista */}
      {view === "list" && (
        <div className="page-header" style={{ flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <h1 className="page-title">Entrenamientos</h1>
            <p className="page-subtitle">Crea rutinas, gestiona cargas y registra tus entrenamientos.</p>
          </div>
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            <button className="btn btn-outline" style={{ borderColor: "var(--color-primary)", color: "var(--color-primary)" }} onClick={handleGenerateAITraining}>
              ✨ Generar rutinas
            </button>
            <button className="btn btn-outline" onClick={() => setView("exercises")}>
              Gestionar Ejercicios
            </button>
            <button className="btn btn-secondary" onClick={startFreeWorkout}>
              <Play size={16} /> Entreno Libre
            </button>
            <button className="btn btn-primary" onClick={() => setView("create_routine")}>
              <Plus size={16} /> Nueva Rutina
            </button>
          </div>
        </div>
      )}

      {/* --- PANEL DE LISTAS (VISTA PRINCIPAL) --- */}
      {view === "list" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "2.5rem" }}>
          {/* Listado de Rutinas */}
          <div>
            <h2 style={{ fontSize: "1.4rem", fontWeight: 700, marginBottom: "1.2rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <Dumbbell color="var(--color-primary)" />
              Mis Rutinas de Fuerza
            </h2>
            
            {routines.length === 0 ? (
              <div style={{ textAlign: "center", padding: "2.5rem", border: "1px dashed var(--border-color)", borderRadius: "var(--radius-md)" }}>
                <p style={{ color: "var(--text-secondary)", marginBottom: "1rem" }}>No has creado ninguna rutina de entrenamiento aún.</p>
                <button className="btn btn-outline" onClick={() => setView("create_routine")}>Crear mi primera rutina</button>
              </div>
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1.5rem" }}>
                {routines.map((r) => (
                  <div key={r.id} className="glass-card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%" }}>
                    <div>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "0.5rem" }}>
                        <h3 style={{ fontSize: "1.15rem", fontWeight: 700 }}>{r.name}</h3>
                        <button onClick={() => handleDeleteRoutine(r.id)} style={{ background: "none", border: "none", color: "var(--text-muted)", cursor: "pointer" }}>
                          <Trash2 size={16} className="btn-danger-outline" style={{ border: "none", padding: 0 }} />
                        </button>
                      </div>
                      <p style={{ color: "var(--text-secondary)", fontSize: "0.85rem", marginBottom: "1rem" }}>{r.description || "Sin descripción"}</p>
                      
                      <div style={{ fontSize: "0.85rem", marginBottom: "1.5rem" }}>
                        <strong style={{ color: "var(--text-muted)", display: "block", marginBottom: "0.4rem" }}>Ejercicios:</strong>
                        <ul style={{ listStyle: "none", padding: 0, display: "flex", flexDirection: "column", gap: "0.25rem" }}>
                          {r.routine_exercises.map((re) => (
                            <li key={re.id} style={{ display: "flex", justifyContent: "space-between", color: "var(--text-primary)" }}>
                              <span>• {re.exercise.name}</span>
                              <span style={{ color: "var(--text-secondary)", fontWeight: 500 }}>{re.target_sets}x{re.target_reps}</span>
                            </li>
                          ))}
                        </ul>
                      </div>
                    </div>
                    
                    <button className="btn btn-primary" style={{ width: "100%" }} onClick={() => startRoutineWorkout(r)}>
                      <Play size={14} /> Registrar Entreno
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Historial de Entrenamientos */}
          <div>
            <h2 style={{ fontSize: "1.4rem", fontWeight: 700, marginBottom: "1.2rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <Calendar color="var(--color-secondary)" />
              Historial de Sesiones
            </h2>

            {history.length === 0 ? (
              <div style={{ textAlign: "center", padding: "2.5rem", border: "1px dashed var(--border-color)", borderRadius: "var(--radius-md)", color: "var(--text-secondary)" }}>
                Aún no has completado y guardado ningún entrenamiento.
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                {history.map((h) => {
                  // Agrupar sets por ejercicio para mostrarlos ordenados
                  const groupedSets: Record<string, { exercise: Exercise; sets: WorkoutSet[] }> = {};
                  h.workout_sets.forEach((set) => {
                    if (!groupedSets[set.exercise.id]) {
                      groupedSets[set.exercise.id] = { exercise: set.exercise, sets: [] };
                    }
                    groupedSets[set.exercise.id].sets.push(set);
                  });

                  return (
                    <div key={h.id} className="glass-card">
                      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.8rem", marginBottom: "0.8rem" }}>
                        <div>
                          <h3 style={{ fontSize: "1.1rem", fontWeight: 700 }}>{h.name}</h3>
                          <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                            {new Date(h.date).toLocaleDateString("es-ES", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" })}
                          </span>
                        </div>
                        <button onClick={() => handleDeleteSession(h.id)} style={{ background: "none", border: "none", color: "var(--color-accent)", cursor: "pointer", fontSize: "0.85rem", fontWeight: 600 }}>
                          Eliminar
                        </button>
                      </div>

                      {h.notes && <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginBottom: "1rem", fontStyle: "italic" }}>Nota: {h.notes}</p>}

                      <div style={{ display: "flex", flexDirection: "column", gap: "0.8rem" }}>
                        {Object.values(groupedSets).map(({ exercise, sets }) => (
                          <div key={exercise.id} style={{ display: "flex", flexDirection: "column", gap: "0.3rem" }}>
                            <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                              <span style={{ fontWeight: 600 }}>{exercise.name}</span>
                              <span className="badge badge-secondary" style={{ fontSize: "0.65rem", padding: "0.1rem 0.3rem" }}>
                                {exercise.equipment_type}
                              </span>
                            </div>
                            <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", fontSize: "0.85rem", color: "var(--text-secondary)" }}>
                              {sets.map((set) => (
                                <span key={set.id} style={{ background: "rgba(255,255,255,0.03)", padding: "0.2rem 0.5rem", borderRadius: "4px", border: "1px solid var(--border-color)" }}>
                                  S{set.set_number}: <strong style={{ color: "var(--text-primary)" }}>{set.weight} kg</strong> × {set.reps} {set.rpe ? `@RPE${set.rpe}` : ""}
                                </span>
                              ))}
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      )}

      {/* --- CREAR PLANTILLA DE RUTINA --- */}
      {view === "create_routine" && (
        <div className="glass-card" style={{ maxWidth: "700px", margin: "0 auto" }}>
          <h2 style={{ fontSize: "1.4rem", fontWeight: 700, marginBottom: "1.5rem" }}>Nueva Plantilla de Rutina</h2>
          
          <div className="form-group">
            <label className="form-label">Nombre de la Rutina</label>
            <input
              type="text"
              className="form-input"
              value={newRoutineName}
              onChange={(e) => setNewRoutineName(e.target.value)}
              placeholder="ej. Rutina de Empuje (Push A)"
            />
          </div>

          <div className="form-group">
            <label className="form-label">Descripción / Objetivo</label>
            <textarea
              className="form-textarea"
              rows={2}
              value={newRoutineDesc}
              onChange={(e) => setNewRoutineDesc(e.target.value)}
              placeholder="ej. Enfoque en pecho superior y deltoides lateral."
            />
          </div>

          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1.5rem", margin: "1.5rem 0" }}>
            {/* Lista de Ejercicios Disponibles */}
            <div>
              <h3 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "0.8rem" }}>1. Selecciona Ejercicios</h3>
              <div style={{ maxHeight: "300px", overflowY: "auto", border: "1px solid var(--border-color)", borderRadius: "var(--radius-sm)", padding: "0.5rem" }}>
                {exercises.map((ex) => (
                  <div key={ex.id} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", padding: "0.4rem 0.6rem", borderBottom: "1px solid rgba(255,255,255,0.03)" }}>
                    <div>
                      <div style={{ fontSize: "0.85rem", fontWeight: 600 }}>{ex.name}</div>
                      <span style={{ fontSize: "0.7rem", color: "var(--text-muted)" }}>{ex.muscle_group} | {ex.equipment_type}</span>
                    </div>
                    <button className="btn btn-outline" style={{ padding: "0.2rem 0.5rem", fontSize: "0.75rem" }} onClick={() => addExerciseToTemplate(ex.id)}>
                      Añadir
                    </button>
                  </div>
                ))}
              </div>
            </div>

            {/* Ejercicios Agregados a la Rutina */}
            <div>
              <h3 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "0.8rem" }}>2. Configura las Series</h3>
              {selectedExs.length === 0 ? (
                <div style={{ height: "200px", display: "flex", alignItems: "center", justifyContent: "center", border: "1px dashed var(--border-color)", borderRadius: "var(--radius-sm)", color: "var(--text-muted)", fontSize: "0.85rem", textAlign: "center" }}>
                  Añade ejercicios de la lista de la izquierda
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.8rem", maxHeight: "300px", overflowY: "auto" }}>
                  {selectedExs.map((se, idx) => {
                    const ex = exercises.find((e) => e.id === se.exercise_id);
                    if (!ex) return null;
                    return (
                      <div key={idx} style={{ background: "rgba(255,255,255,0.02)", padding: "0.6rem", borderRadius: "var(--radius-sm)", border: "1px solid var(--border-color)" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.4rem" }}>
                          <span style={{ fontSize: "0.85rem", fontWeight: 600 }}>{ex.name}</span>
                          <button onClick={() => removeExerciseFromTemplate(idx)} style={{ background: "none", border: "none", color: "var(--color-accent)", cursor: "pointer", fontSize: "0.75rem" }}>
                            Quitar
                          </button>
                        </div>
                        <div style={{ display: "flex", gap: "0.5rem" }}>
                          <div style={{ flex: 1 }}>
                            <label style={{ fontSize: "0.7rem", color: "var(--text-secondary)" }}>Series</label>
                            <input
                              type="number"
                              className="form-input"
                              style={{ padding: "0.3rem 0.5rem" }}
                              value={se.target_sets}
                              onChange={(e) => {
                                const copy = [...selectedExs];
                                copy[idx].target_sets = parseInt(e.target.value) || 1;
                                setSelectedExs(copy);
                              }}
                            />
                          </div>
                          <div style={{ flex: 1 }}>
                            <label style={{ fontSize: "0.7rem", color: "var(--text-secondary)" }}>Reps</label>
                            <input
                              type="number"
                              className="form-input"
                              style={{ padding: "0.3rem 0.5rem" }}
                              value={se.target_reps}
                              onChange={(e) => {
                                const copy = [...selectedExs];
                                copy[idx].target_reps = parseInt(e.target.value) || 1;
                                setSelectedExs(copy);
                              }}
                            />
                          </div>
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.8rem", marginTop: "1.5rem" }}>
            <button className="btn btn-outline" onClick={() => setView("list")}>Cancelar</button>
            <button className="btn btn-primary" onClick={handleSaveRoutine}>Guardar Plantilla</button>
          </div>
        </div>
      )}

      {/* --- ENTRENAMIENTO ACTIVO (REGISTRAR SESIÓN REAL) --- */}
      {view === "active_workout" && (
        <div className="glass-card" style={{ maxWidth: "800px", margin: "0 auto" }}>
          <h2 style={{ fontSize: "1.4rem", fontWeight: 700, marginBottom: "0.5rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
            <CheckCircle2 color="var(--color-success)" />
            Entrenamiento en Curso
          </h2>
          
          <div style={{ display: "grid", gridTemplateColumns: "2fr 1fr", gap: "1rem", marginBottom: "1.5rem" }}>
            <div className="form-group">
              <label className="form-label">Nombre del Entrenamiento</label>
              <input
                type="text"
                className="form-input"
                value={activeName}
                onChange={(e) => setActiveName(e.target.value)}
              />
            </div>
            <div className="form-group">
              <label className="form-label">Notas rápidas</label>
              <input
                type="text"
                className="form-input"
                value={activeNotes}
                onChange={(e) => setActiveNotes(e.target.value)}
                placeholder="ej. Muy congestionado, buen entreno"
              />
            </div>
          </div>

          {/* Selector para agregar ejercicios al entreno */}
          <div style={{ marginBottom: "1.5rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "1rem" }}>
            <label className="form-label" style={{ marginBottom: "0.5rem", display: "block" }}>Añadir Ejercicio al Entrenamiento</label>
            <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", maxHeight: "100px", overflowY: "auto", padding: "0.2rem" }}>
              {exercises.map((ex) => (
                <button
                  key={ex.id}
                  className="btn btn-outline"
                  style={{ padding: "0.3rem 0.6rem", fontSize: "0.8rem", borderRadius: "20px" }}
                  onClick={() => addActiveSet(ex)}
                >
                  + {ex.name}
                </button>
              ))}
            </div>
          </div>

          {/* Listado de series activas agrupadas por ejercicio */}
          {activeSets.length === 0 ? (
            <div style={{ textAlign: "center", padding: "3rem", border: "1px dashed var(--border-color)", borderRadius: "var(--radius-sm)", color: "var(--text-secondary)", marginBottom: "2rem" }}>
              Añade ejercicios arriba para empezar a registrar tus series y pesos levantados.
            </div>
          ) : (
            <div style={{ display: "flex", flexDirection: "column", gap: "1.5rem", marginBottom: "2rem" }}>
              {/* Agrupamos activeSets por ejercicio para visualizarlas limpiamente */}
              {Array.from(new Set(activeSets.map(s => s.exercise_id))).map((exId) => {
                const exName = activeSets.find(s => s.exercise_id === exId)?.exercise_name;
                const exDetails = exercises.find(e => e.id === exId);

                return (
                  <div key={exId} className="glass-card" style={{ padding: "1rem", background: "rgba(255,255,255,0.01)" }}>
                    <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "0.8rem", flexWrap: "wrap" }}>
                      <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
                        <h3 style={{ fontSize: "1rem", fontWeight: 700 }}>{exName}</h3>
                        {exDetails && (
                          <span className="badge badge-primary" style={{ fontSize: "0.6rem", padding: "0.1rem 0.3rem" }}>
                            {exDetails.equipment_type}
                          </span>
                        )}
                      </div>
                      <button
                        className="btn btn-outline"
                        style={{ padding: "0.2rem 0.5rem", fontSize: "0.75rem" }}
                        onClick={() => {
                          const existingCount = activeSets.filter(s => s.exercise_id === exId).length;
                          setActiveSets([
                            ...activeSets,
                            {
                              exercise_id: exId,
                              exercise_name: exName || "",
                              set_number: existingCount + 1,
                              weight: "",
                              reps: "10",
                              rpe: ""
                            }
                          ]);
                        }}
                      >
                        + Serie
                      </button>
                    </div>

                    <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.85rem" }}>
                      <thead>
                        <tr style={{ borderBottom: "1px solid var(--border-color)", textAlign: "left" }}>
                          <th style={{ padding: "0.4rem", width: "15%" }}>Serie</th>
                          <th style={{ padding: "0.4rem", width: "30%" }}>Peso (kg)</th>
                          <th style={{ padding: "0.4rem", width: "30%" }}>Reps</th>
                          <th style={{ padding: "0.4rem", width: "20%" }}>RPE (1-10)</th>
                          <th style={{ padding: "0.4rem", width: "5%" }}></th>
                        </tr>
                      </thead>
                      <tbody>
                        {activeSets.map((s, idx) => {
                          if (s.exercise_id !== exId) return null;
                          return (
                            <tr key={idx} style={{ borderBottom: "1px solid rgba(255,255,255,0.02)" }}>
                              <td style={{ padding: "0.4rem", fontWeight: 600 }}>Serie {s.set_number}</td>
                              <td style={{ padding: "0.4rem" }}>
                                <input
                                  type="number"
                                  className="form-input"
                                  style={{ padding: "0.3rem", width: "90%" }}
                                  placeholder="0.0"
                                  value={s.weight}
                                  onChange={(e) => updateActiveSet(idx, "weight", e.target.value)}
                                />
                              </td>
                              <td style={{ padding: "0.4rem" }}>
                                <input
                                  type="number"
                                  className="form-input"
                                  style={{ padding: "0.3rem", width: "90%" }}
                                  placeholder="10"
                                  value={s.reps}
                                  onChange={(e) => updateActiveSet(idx, "reps", e.target.value)}
                                />
                              </td>
                              <td style={{ padding: "0.4rem" }}>
                                <input
                                  type="number"
                                  className="form-input"
                                  style={{ padding: "0.3rem", width: "90%" }}
                                  placeholder="8"
                                  min={1}
                                  max={10}
                                  value={s.rpe}
                                  onChange={(e) => updateActiveSet(idx, "rpe", e.target.value)}
                                />
                              </td>
                              <td style={{ padding: "0.4rem" }}>
                                <button
                                  onClick={() => removeActiveSet(idx)}
                                  style={{ background: "none", border: "none", color: "var(--color-accent)", cursor: "pointer" }}
                                >
                                  ×
                                </button>
                              </td>
                            </tr>
                          );
                        })}
                      </tbody>
                    </table>
                  </div>
                );
              })}
            </div>
          )}

          <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.8rem" }}>
            <button className="btn btn-outline" onClick={() => setView("list")}>Descartar</button>
            <button className="btn btn-primary" onClick={handleSaveWorkoutSession}>
              Finalizar y Guardar
            </button>
          </div>
        </div>
      )}

      {/* --- GESTIÓN DE EJERCICIOS --- */}
      {view === "exercises" && (
        <div className="glass-card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1.5rem" }}>
            <h2 style={{ fontSize: "1.4rem", fontWeight: 700 }}>Base de Datos de Ejercicios</h2>
            <div style={{ display: "flex", gap: "0.5rem" }}>
              <button className="btn btn-outline" onClick={() => setView("list")}>Volver</button>
              <button className="btn btn-primary" onClick={() => setShowExModal(true)}>+ Crear Ejercicio</button>
            </div>
          </div>

          <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.9rem" }}>
            <thead>
              <tr style={{ borderBottom: "2px solid var(--border-color)", textAlign: "left" }}>
                <th style={{ padding: "0.6rem" }}>Nombre</th>
                <th style={{ padding: "0.6rem" }}>Grupo Muscular</th>
                <th style={{ padding: "0.6rem" }}>Equipamiento</th>
                <th style={{ padding: "0.6rem" }}>Descripción</th>
              </tr>
            </thead>
            <tbody>
              {exercises.map((ex) => (
                <tr key={ex.id} style={{ borderBottom: "1px solid var(--border-color)" }}>
                  <td style={{ padding: "0.6rem", fontWeight: 600 }}>{ex.name}</td>
                  <td style={{ padding: "0.6rem" }}>
                    <span className="badge badge-primary">{ex.muscle_group}</span>
                  </td>
                  <td style={{ padding: "0.6rem" }}>
                    <span className={`badge ${ex.equipment_type === 'Poleas' ? 'badge-secondary' : 'badge-success'}`}>
                      {ex.equipment_type}
                    </span>
                  </td>
                  <td style={{ padding: "0.6rem", color: "var(--text-secondary)", fontSize: "0.8rem" }}>
                    {ex.description || "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* MODAL PARA CREAR NUEVO EJERCICIO */}
      {showExModal && (
        <div className="modal-overlay">
          <div className="modal-content">
            <div className="modal-header">
              <h3 className="modal-title">Nuevo Ejercicio</h3>
              <button className="close-btn" onClick={() => setShowExModal(false)}>×</button>
            </div>
            
            <form onSubmit={handleCreateExercise}>
              <div className="form-group">
                <label className="form-label">Nombre</label>
                <input
                  type="text"
                  className="form-input"
                  value={exName}
                  onChange={(e) => setExName(e.target.value)}
                  placeholder="ej. Press de Banca Plano"
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label">Grupo Muscular</label>
                <select className="form-select" value={exMuscle} onChange={(e) => setExMuscle(e.target.value)}>
                  <option value="Pecho">Pecho</option>
                  <option value="Espalda">Espalda</option>
                  <option value="Piernas">Piernas</option>
                  <option value="Hombros">Hombros</option>
                  <option value="Bíceps">Bíceps</option>
                  <option value="Tríceps">Tríceps</option>
                  <option value="Core">Core / Abdomen</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Tipo de Equipamiento</label>
                <select className="form-select" value={exEquip} onChange={(e) => setExEquip(e.target.value)}>
                  <option value="Barra">Barra</option>
                  <option value="Mancuernas">Mancuernas</option>
                  <option value="Poleas">Poleas (cables)</option>
                  <option value="Máquina">Máquina guiada</option>
                  <option value="Peso corporal">Peso corporal / calistenia</option>
                </select>
              </div>

              <div className="form-group">
                <label className="form-label">Descripción corta</label>
                <textarea
                  className="form-textarea"
                  value={exDesc}
                  onChange={(e) => setExDesc(e.target.value)}
                  placeholder="Instrucciones breves de ejecución..."
                  rows={2}
                />
              </div>

              <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.8rem", marginTop: "1.5rem" }}>
                <button type="button" className="btn btn-outline" onClick={() => setShowExModal(false)}>Cancelar</button>
                <button type="submit" className="btn btn-primary">Crear</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
