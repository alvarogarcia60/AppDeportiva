import React, { useEffect, useRef, useState } from "react";
import { api } from "../services/api";
import { Dumbbell, Plus, Trash2, Calendar, Play, Pencil, Upload } from "lucide-react";
import type { Exercise, ImportResult, Routine, WorkoutSession, WorkoutSet } from "../types/workout";
import { ActiveWorkout } from "../components/workout/ActiveWorkout";
import { draftFromRoutine, freeDraft, loadDraft, type WorkoutDraft } from "../components/workout/workoutDraft";
import { formatRange, formatSets, parseNum } from "../utils/sets";

interface RoutineExerciseForm {
  exercise_id: string;
  target_sets: number;
  target_reps_min: number;
  target_reps_max: number;
  weight_increment: string;
  notes: string;
}

const numInput: React.CSSProperties = { padding: "0.3rem 0.5rem" };

export const Gym: React.FC = () => {
  const [exercises, setExercises] = useState<Exercise[]>([]);
  const [routines, setRoutines] = useState<Routine[]>([]);
  const [history, setHistory] = useState<WorkoutSession[]>([]);

  // Un entreno a medias (guardado en el navegador) se retoma al volver
  const [draft, setDraft] = useState<WorkoutDraft | null>(() => loadDraft());
  const [view, setView] = useState<"list" | "create_routine" | "active_workout" | "exercises">(() => (loadDraft() ? "active_workout" : "list"));

  // Formulario de rutina (crear o editar)
  const [editingRoutineId, setEditingRoutineId] = useState<string | null>(null);
  const [newRoutineName, setNewRoutineName] = useState("");
  const [newRoutineDesc, setNewRoutineDesc] = useState("");
  const [selectedExs, setSelectedExs] = useState<RoutineExerciseForm[]>([]);

  // Crear ejercicio propio
  const [exName, setExName] = useState("");
  const [exMuscle, setExMuscle] = useState("Pecho");
  const [exEquip, setExEquip] = useState("Barra");
  const [exDesc, setExDesc] = useState("");
  const [showExModal, setShowExModal] = useState(false);

  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    loadAll();
  }, []);

  const loadAll = async () => {
    try {
      const [exs, rts, hist] = await Promise.all([
        api.get<Exercise[]>("/workouts/exercises"),
        api.get<Routine[]>("/workouts/routines"),
        api.get<WorkoutSession[]>("/workouts/sessions"),
      ]);
      setExercises(exs);
      setRoutines(rts);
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

  // --- Rutinas ---
  const openRoutineForm = (routine?: Routine) => {
    setEditingRoutineId(routine?.id ?? null);
    setNewRoutineName(routine?.name ?? "");
    setNewRoutineDesc(routine?.description ?? "");
    setSelectedExs(
      (routine?.routine_exercises ?? []).map((re) => ({
        exercise_id: re.exercise.id,
        target_sets: re.target_sets,
        target_reps_min: re.target_reps_min,
        target_reps_max: re.target_reps_max,
        weight_increment: re.weight_increment != null ? String(re.weight_increment).replace(".", ",") : "",
        notes: re.notes ?? "",
      }))
    );
    setView("create_routine");
  };

  const addExerciseToTemplate = (exId: string) => {
    setSelectedExs([...selectedExs, { exercise_id: exId, target_sets: 2, target_reps_min: 8, target_reps_max: 12, weight_increment: "", notes: "" }]);
  };

  const updateTemplateExercise = (idx: number, patch: Partial<RoutineExerciseForm>) => {
    setSelectedExs(selectedExs.map((se, i) => (i === idx ? { ...se, ...patch } : se)));
  };

  const removeExerciseFromTemplate = (idx: number) => {
    setSelectedExs(selectedExs.filter((_, i) => i !== idx));
  };

  const handleSaveRoutine = async () => {
    if (!newRoutineName.trim()) return alert("Asigna un nombre a la rutina");
    if (selectedExs.length === 0) return alert("Añade al menos un ejercicio");
    if (selectedExs.some((se) => se.target_reps_min > se.target_reps_max)) {
      return alert("En el rango de reps, el mínimo no puede ser mayor que el máximo");
    }
    const body = {
      name: newRoutineName,
      description: newRoutineDesc,
      routine_exercises: selectedExs.map((se, idx) => ({
        exercise_id: se.exercise_id,
        order_index: idx,
        target_sets: se.target_sets,
        target_reps_min: se.target_reps_min,
        target_reps_max: se.target_reps_max,
        weight_increment: parseNum(se.weight_increment),
        notes: se.notes.trim() || null,
      })),
    };
    try {
      if (editingRoutineId) await api.request(`/workouts/routines/${editingRoutineId}`, { method: "PUT", body });
      else await api.post("/workouts/routines", body);
      setView("list");
      loadAll();
    } catch (err: any) {
      alert(err.message || "No se pudo guardar la rutina");
    }
  };

  const handleDeleteRoutine = async (id: string) => {
    if (!confirm("¿Seguro que deseas eliminar esta rutina? Las sesiones ya registradas se conservan.")) return;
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

  // --- Entreno en curso ---
  const startWorkout = async (routine?: Routine) => {
    if (draft && !confirm("Tienes un entreno sin guardar. ¿Empezar otro y descartarlo?")) {
      setView("active_workout");
      return;
    }
    try {
      setDraft(routine ? await draftFromRoutine(routine) : freeDraft());
      setView("active_workout");
    } catch (err: any) {
      alert(err.message || "No se pudo preparar el entreno");
    }
  };

  const closeWorkout = (saved: boolean) => {
    setDraft(null);
    setView("list");
    if (saved) loadAll();
  };

  // --- Importar marcas ---
  const handleImportFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    try {
      const text = await file.text();
      const r = await api.post<ImportResult>("/workouts/import-marks", { text });
      const lines = [
        `Sesiones importadas: ${r.sessions_created}` + (r.sessions_skipped ? ` (ya estaban: ${r.sessions_skipped})` : ""),
        `Rutinas nuevas: ${r.routines_created}`,
        ...r.warnings.map((w) => `⚠️ ${w}`),
      ];
      alert(lines.join("\n"));
      loadAll();
    } catch (err: any) {
      alert(err.message || "No se pudo importar el archivo");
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
      {view === "list" && (
        <div className="page-header" style={{ flexWrap: "wrap", gap: "1rem" }}>
          <div>
            <h1 className="page-title">Entrenamientos</h1>
            <p className="page-subtitle">Registra tus series y la app te dice qué toca subir el próximo día.</p>
          </div>
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
            {draft && (
              <button className="btn btn-accent" onClick={() => setView("active_workout")}>
                <Play size={16} /> Seguir entreno
              </button>
            )}
            <button className="btn btn-outline" onClick={() => fileRef.current?.click()} title="Hoja de marcas en Markdown (peso×reps)">
              <Upload size={16} /> Importar marcas
            </button>
            <input ref={fileRef} type="file" accept=".md,.txt,text/markdown,text/plain" hidden onChange={handleImportFile} />
            <button className="btn btn-outline" style={{ borderColor: "var(--color-primary)", color: "var(--color-primary)" }} onClick={handleGenerateAITraining}>
              ✨ Generar rutinas
            </button>
            <button className="btn btn-outline" onClick={() => setView("exercises")}>
              Gestionar Ejercicios
            </button>
            <button className="btn btn-secondary" onClick={() => startWorkout()}>
              <Play size={16} /> Entreno Libre
            </button>
            <button className="btn btn-primary" onClick={() => openRoutineForm()}>
              <Plus size={16} /> Nueva Rutina
            </button>
          </div>
        </div>
      )}

      {view === "list" && (
        <div style={{ display: "flex", flexDirection: "column", gap: "2.5rem" }}>
          {/* Rutinas */}
          <div>
            <h2 style={{ fontSize: "1.4rem", fontWeight: 700, marginBottom: "1.2rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <Dumbbell color="var(--color-primary)" />
              Mis rutinas
            </h2>

            {routines.length === 0 ? (
              <div style={{ textAlign: "center", padding: "2.5rem", border: "1px dashed var(--border-color)", borderRadius: "var(--radius-md)" }}>
                <p style={{ color: "var(--text-secondary)", marginBottom: "1rem" }}>No has creado ninguna rutina aún. Crea una o importa tu hoja de marcas.</p>
                <button className="btn btn-outline" onClick={() => openRoutineForm()}>Crear mi primera rutina</button>
              </div>
            ) : (
              <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: "1.5rem" }}>
                {routines.map((r) => (
                  <div key={r.id} className="glass-card" style={{ display: "flex", flexDirection: "column", justifyContent: "space-between", height: "100%" }}>
                    <div>
                      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: "0.5rem" }}>
                        <h3 style={{ fontSize: "1.15rem", fontWeight: 700 }}>{r.name}</h3>
                        <div style={{ display: "flex" }}>
                          <button className="icon-btn" title="Editar rutina" onClick={() => openRoutineForm(r)}><Pencil size={15} /></button>
                          <button className="icon-btn" title="Eliminar rutina" onClick={() => handleDeleteRoutine(r.id)}><Trash2 size={15} /></button>
                        </div>
                      </div>
                      {r.description && <p style={{ color: "var(--text-secondary)", fontSize: "0.85rem", marginBottom: "1rem" }}>{r.description}</p>}

                      <ul style={{ listStyle: "none", padding: 0, display: "flex", flexDirection: "column", gap: "0.25rem", fontSize: "0.85rem", marginBottom: "1.5rem" }}>
                        {r.routine_exercises.map((re) => (
                          <li key={re.id} style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                            <span>• {re.exercise.name}</span>
                            <span style={{ color: "var(--text-secondary)", fontWeight: 500, whiteSpace: "nowrap" }}>
                              {re.target_sets}×{formatRange(re.target_reps_min, re.target_reps_max)}
                            </span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    <button className="btn btn-primary" style={{ width: "100%" }} onClick={() => startWorkout(r)}>
                      <Play size={14} /> Empezar entreno
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Historial */}
          <div>
            <h2 style={{ fontSize: "1.4rem", fontWeight: 700, marginBottom: "1.2rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <Calendar color="var(--color-secondary)" />
              Historial de sesiones
            </h2>

            {history.length === 0 ? (
              <div style={{ textAlign: "center", padding: "2.5rem", border: "1px dashed var(--border-color)", borderRadius: "var(--radius-md)", color: "var(--text-secondary)" }}>
                Aún no has completado y guardado ningún entrenamiento.
              </div>
            ) : (
              <div style={{ display: "flex", flexDirection: "column", gap: "1rem" }}>
                {history.map((h) => {
                  // Agrupar series por ejercicio, en el orden en que se hicieron
                  const grouped = new Map<string, { exercise: Exercise; sets: WorkoutSet[] }>();
                  h.workout_sets.forEach((set) => {
                    if (!grouped.has(set.exercise.id)) grouped.set(set.exercise.id, { exercise: set.exercise, sets: [] });
                    grouped.get(set.exercise.id)!.sets.push(set);
                  });
                  const notesByEx = new Map(h.exercise_notes.map((n) => [n.exercise_id, n.note]));

                  return (
                    <div key={h.id} className="glass-card">
                      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem", borderBottom: "1px solid var(--border-color)", paddingBottom: "0.8rem", marginBottom: "0.8rem" }}>
                        <div>
                          <h3 style={{ fontSize: "1.1rem", fontWeight: 700 }}>{h.name}</h3>
                          <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                            {h.date_is_estimated ? (
                              <span className="badge badge-warning" title="La fecha real no se conoce; es aproximada">Fecha desconocida</span>
                            ) : (
                              new Date(h.date).toLocaleDateString("es-ES", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" })
                            )}
                          </span>
                        </div>
                        <button onClick={() => handleDeleteSession(h.id)} style={{ background: "none", border: "none", color: "var(--color-accent)", cursor: "pointer", fontSize: "0.85rem", fontWeight: 600 }}>
                          Eliminar
                        </button>
                      </div>

                      {h.notes && <p style={{ fontSize: "0.85rem", color: "var(--text-secondary)", marginBottom: "1rem", fontStyle: "italic", whiteSpace: "pre-line" }}>{h.notes}</p>}

                      <div style={{ display: "flex", flexDirection: "column", gap: "0.8rem" }}>
                        {[...grouped.values()].map(({ exercise, sets }) => (
                          <div key={exercise.id} style={{ display: "flex", flexDirection: "column", gap: "0.3rem" }}>
                            <span style={{ fontWeight: 600 }}>{exercise.name}</span>
                            <span className="set-chip" style={{ fontSize: "0.85rem", alignSelf: "flex-start" }}>{formatSets(sets)}</span>
                            {notesByEx.get(exercise.id) && (
                              <span style={{ fontSize: "0.8rem", color: "var(--text-muted)", fontStyle: "italic" }}>“{notesByEx.get(exercise.id)}”</span>
                            )}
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

      {/* --- CREAR / EDITAR RUTINA --- */}
      {view === "create_routine" && (
        <div className="glass-card" style={{ maxWidth: "760px", margin: "0 auto" }}>
          <h2 style={{ fontSize: "1.4rem", fontWeight: 700, marginBottom: "1.5rem" }}>{editingRoutineId ? "Editar rutina" : "Nueva rutina"}</h2>

          <div className="form-group">
            <label className="form-label">Nombre de la rutina</label>
            <input type="text" className="form-input" value={newRoutineName} onChange={(e) => setNewRoutineName(e.target.value)} placeholder="ej. PUSH" />
          </div>

          <div className="form-group">
            <label className="form-label">Descripción / objetivo</label>
            <textarea className="form-textarea" rows={2} value={newRoutineDesc} onChange={(e) => setNewRoutineDesc(e.target.value)} placeholder="ej. Pecho, hombro y tríceps." />
          </div>

          <div className="routine-form-grid">
            <div>
              <h3 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "0.8rem" }}>1. Elige ejercicios</h3>
              <div style={{ maxHeight: "340px", overflowY: "auto", border: "1px solid var(--border-color)", borderRadius: "var(--radius-sm)", padding: "0.5rem" }}>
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

            <div>
              <h3 style={{ fontSize: "1rem", fontWeight: 700, marginBottom: "0.8rem" }}>2. Series y rango de reps</h3>
              {selectedExs.length === 0 ? (
                <div style={{ height: "200px", display: "flex", alignItems: "center", justifyContent: "center", border: "1px dashed var(--border-color)", borderRadius: "var(--radius-sm)", color: "var(--text-muted)", fontSize: "0.85rem", textAlign: "center" }}>
                  Añade ejercicios de la lista
                </div>
              ) : (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.8rem", maxHeight: "340px", overflowY: "auto" }}>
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
                        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "0.4rem" }}>
                          <label style={{ fontSize: "0.7rem", color: "var(--text-secondary)" }}>Series
                            <input type="number" min={1} className="form-input" style={numInput} value={se.target_sets}
                              onChange={(e) => updateTemplateExercise(idx, { target_sets: parseInt(e.target.value) || 1 })} />
                          </label>
                          <label style={{ fontSize: "0.7rem", color: "var(--text-secondary)" }}>Reps mín.
                            <input type="number" min={1} className="form-input" style={numInput} value={se.target_reps_min}
                              onChange={(e) => updateTemplateExercise(idx, { target_reps_min: parseInt(e.target.value) || 1 })} />
                          </label>
                          <label style={{ fontSize: "0.7rem", color: "var(--text-secondary)" }}>Reps máx.
                            <input type="number" min={1} className="form-input" style={numInput} value={se.target_reps_max}
                              onChange={(e) => updateTemplateExercise(idx, { target_reps_max: parseInt(e.target.value) || 1 })} />
                          </label>
                          <label style={{ fontSize: "0.7rem", color: "var(--text-secondary)" }} title="Cuánto subir al llegar al techo del rango. Vacío = según el equipamiento">Subir (kg)
                            <input inputMode="decimal" className="form-input" style={numInput} placeholder="auto" value={se.weight_increment}
                              onChange={(e) => updateTemplateExercise(idx, { weight_increment: e.target.value })} />
                          </label>
                        </div>
                        <input className="form-input" style={{ ...numInput, marginTop: "0.4rem", fontSize: "0.8rem" }} placeholder="Nota fija (asiento, agarre…)"
                          value={se.notes} onChange={(e) => updateTemplateExercise(idx, { notes: e.target.value })} />
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          </div>

          <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.8rem", marginTop: "1.5rem" }}>
            <button className="btn btn-outline" onClick={() => setView("list")}>Cancelar</button>
            <button className="btn btn-primary" onClick={handleSaveRoutine}>Guardar rutina</button>
          </div>
        </div>
      )}

      {/* --- ENTRENO EN CURSO --- */}
      {view === "active_workout" && draft && (
        <ActiveWorkout
          key={draft.started_at}
          initial={draft}
          exercises={exercises}
          onSaved={() => closeWorkout(true)}
          onDiscard={() => closeWorkout(false)}
        />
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
