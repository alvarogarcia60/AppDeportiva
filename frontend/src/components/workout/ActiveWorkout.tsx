import React, { useEffect, useState } from "react";
import { CheckCircle2, Plus, Trash2, TrendingUp, ArrowUpRight, ChevronDown } from "lucide-react";
import { api } from "../../services/api";
import type { Exercise } from "../../types/workout";
import { formatNum, formatRange, formatSets, parseNum } from "../../utils/sets";
import { emptySet, saveDraft, type WorkoutDraft } from "./workoutDraft";

// --- Componente ------------------------------------------------------------------------

const ACTION_STYLE: Record<string, { color: string; label: string }> = {
  subir_peso: { color: "var(--color-success)", label: "Toca subir peso" },
  subir_reps: { color: "var(--color-primary)", label: "Iguala o supera" },
  sin_historial: { color: "var(--text-secondary)", label: "Primera vez" },
  sin_datos: { color: "var(--color-warning, #f5a524)", label: "Sin datos" },
};

const smallInput: React.CSSProperties = { padding: "0.35rem 0.4rem", width: "100%", minWidth: 0 };

interface Props {
  initial: WorkoutDraft;
  exercises: Exercise[];
  onSaved: () => void;
  onDiscard: () => void;
}

export const ActiveWorkout: React.FC<Props> = ({ initial, exercises, onSaved, onDiscard }) => {
  const [draft, setDraft] = useState<WorkoutDraft>(initial);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [pick, setPick] = useState("");

  useEffect(() => saveDraft(draft), [draft]);

  const update = (fn: (d: WorkoutDraft) => void) => {
    setDraft((prev) => {
      const copy: WorkoutDraft = structuredClone(prev);
      fn(copy);
      return copy;
    });
  };

  const addExercise = () => {
    const ex = exercises.find((e) => e.id === pick);
    if (!ex) return;
    update((d) => {
      d.exercises.push({
        exercise_id: ex.id, exercise_name: ex.name, equipment_type: ex.equipment_type, note: "", sets: [emptySet()],
      });
    });
    setPick("");
  };

  const buildPayload = () => {
    const workout_sets: object[] = [];
    const exercise_notes: object[] = [];
    for (const ex of draft.exercises) {
      let setNumber = 0;
      for (const s of ex.sets) {
        const reps = parseNum(s.reps);
        if (reps === null) continue; // serie no hecha
        const weight = parseNum(s.weight);
        if (weight === null) throw new Error(`${ex.exercise_name}: falta el peso de una serie`);
        if (reps * 2 !== Math.round(reps * 2)) throw new Error(`${ex.exercise_name}: las reps van de media en media (7 o 7,5)`);
        setNumber += 1;
        const rpe = parseNum(s.rpe);
        workout_sets.push({
          exercise_id: ex.exercise_id, set_number: setNumber, drop_index: 0, weight, per_side: s.per_side,
          reps, rpe, to_failure: s.to_failure,
        });
        let dropIndex = 0;
        for (const dr of s.drops) {
          const dReps = parseNum(dr.reps);
          const dWeight = parseNum(dr.weight);
          if (dReps === null || dWeight === null) continue;
          dropIndex += 1;
          workout_sets.push({
            exercise_id: ex.exercise_id, set_number: setNumber, drop_index: dropIndex, weight: dWeight,
            per_side: s.per_side, reps: dReps,
          });
        }
      }
      if (ex.note.trim()) exercise_notes.push({ exercise_id: ex.exercise_id, note: ex.note.trim() });
    }
    if (!workout_sets.length) throw new Error("Apunta las reps de al menos una serie");
    return {
      routine_id: draft.routine_id, name: draft.name.trim() || "Entreno", date: new Date().toISOString(),
      notes: draft.notes.trim() || null, workout_sets, exercise_notes,
    };
  };

  const save = async () => {
    setError(null);
    let payload;
    try {
      payload = buildPayload();
    } catch (e) {
      setError((e as Error).message);
      return;
    }
    setSaving(true);
    try {
      await api.post("/workouts/sessions", payload);
      saveDraft(null);
      onSaved();
    } catch (e) {
      setError((e as Error).message || "No se pudo guardar el entreno");
    } finally {
      setSaving(false);
    }
  };

  const discard = () => {
    if (!confirm("¿Descartar este entreno? Se perderá lo apuntado.")) return;
    saveDraft(null);
    onDiscard();
  };

  return (
    <div className="glass-card workout-live">
      <h2 style={{ fontSize: "1.3rem", fontWeight: 700, marginBottom: "1rem", display: "flex", alignItems: "center", gap: "0.5rem" }}>
        <CheckCircle2 color="var(--color-success)" /> Entreno en curso
      </h2>

      <div className="form-group">
        <label className="form-label">Nombre</label>
        <input className="form-input" value={draft.name} onChange={(e) => update((d) => { d.name = e.target.value; })} />
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: "1rem", margin: "1rem 0" }}>
        {draft.exercises.map((ex, exIdx) => {
          const p = ex.progression;
          const style = p ? ACTION_STYLE[p.action] : undefined;
          return (
            <div key={exIdx} className="workout-exercise">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "0.5rem" }}>
                <div>
                  <h3 style={{ fontSize: "1.05rem", fontWeight: 700 }}>{ex.exercise_name}</h3>
                  {p && (
                    <span style={{ fontSize: "0.8rem", color: "var(--text-secondary)" }}>
                      {p.target_sets} series × {formatRange(p.target_reps_min, p.target_reps_max)} reps
                    </span>
                  )}
                </div>
                <button className="icon-btn" title="Quitar ejercicio" onClick={() => update((d) => { d.exercises.splice(exIdx, 1); })}>
                  <Trash2 size={16} />
                </button>
              </div>

              {p && (
                <div className="progression-box" style={{ borderColor: style?.color }}>
                  {p.last_sets.length > 0 && (
                    <div style={{ fontSize: "0.82rem", color: "var(--text-secondary)" }}>
                      La vez pasada{p.last_session_date ? ` (${p.last_session_date_is_estimated ? "fecha aprox. " : ""}${new Date(p.last_session_date).toLocaleDateString("es-ES", { day: "numeric", month: "short" })})` : ""}:{" "}
                      <strong style={{ color: "var(--text-primary)" }}>{formatSets(p.last_sets)}</strong>
                    </div>
                  )}
                  <div style={{ fontSize: "0.85rem", display: "flex", gap: "0.4rem", alignItems: "flex-start", marginTop: "0.25rem" }}>
                    {p.action === "subir_peso" ? <ArrowUpRight size={16} color={style?.color} /> : <TrendingUp size={16} color={style?.color} />}
                    <span><strong style={{ color: style?.color }}>{style?.label}.</strong> {p.message}</span>
                  </div>
                  {p.notes && <div style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginTop: "0.25rem" }}>{p.notes}</div>}
                </div>
              )}

              <div className="set-grid set-grid-head">
                <span>Serie</span><span>Peso (kg)</span><span>Reps</span><span>RPE</span><span></span>
              </div>
              {ex.sets.map((s, sIdx) => (
                <div key={sIdx}>
                  <div className="set-grid">
                    <span style={{ fontWeight: 600 }}>{sIdx + 1}</span>
                    <div style={{ display: "flex", flexDirection: "column", gap: "0.2rem" }}>
                      <input className="form-input" style={smallInput} inputMode="decimal" placeholder="kg"
                        value={s.weight} onChange={(e) => update((d) => { d.exercises[exIdx].sets[sIdx].weight = e.target.value; })} />
                      <label className="tiny-check">
                        <input type="checkbox" checked={s.per_side}
                          onChange={(e) => update((d) => { d.exercises[exIdx].sets[sIdx].per_side = e.target.checked; })} />
                        por lado
                      </label>
                    </div>
                    <div style={{ display: "flex", flexDirection: "column", gap: "0.2rem" }}>
                      <input className="form-input" style={smallInput} inputMode="decimal"
                        placeholder={s.target != null ? `obj. ${formatNum(s.target)}` : "reps"}
                        value={s.reps} onChange={(e) => update((d) => { d.exercises[exIdx].sets[sIdx].reps = e.target.value; })} />
                      <label className="tiny-check">
                        <input type="checkbox" checked={s.to_failure}
                          onChange={(e) => update((d) => { d.exercises[exIdx].sets[sIdx].to_failure = e.target.checked; })} />
                        fallo
                      </label>
                    </div>
                    <input className="form-input" style={smallInput} inputMode="decimal" placeholder="—"
                      value={s.rpe} onChange={(e) => update((d) => { d.exercises[exIdx].sets[sIdx].rpe = e.target.value; })} />
                    <button className="icon-btn" title="Quitar serie" onClick={() => update((d) => { d.exercises[exIdx].sets.splice(sIdx, 1); })}>×</button>
                  </div>
                  {s.drops.map((dr, dIdx) => (
                    <div key={dIdx} className="set-grid drop-row">
                      <span style={{ fontSize: "0.75rem", color: "var(--text-muted)" }}>↳ drop</span>
                      <input className="form-input" style={smallInput} inputMode="decimal" placeholder="kg"
                        value={dr.weight} onChange={(e) => update((d) => { d.exercises[exIdx].sets[sIdx].drops[dIdx].weight = e.target.value; })} />
                      <input className="form-input" style={smallInput} inputMode="decimal" placeholder="reps"
                        value={dr.reps} onChange={(e) => update((d) => { d.exercises[exIdx].sets[sIdx].drops[dIdx].reps = e.target.value; })} />
                      <span></span>
                      <button className="icon-btn" title="Quitar bajada" onClick={() => update((d) => { d.exercises[exIdx].sets[sIdx].drops.splice(dIdx, 1); })}>×</button>
                    </div>
                  ))}
                  <button className="link-btn" onClick={() => update((d) => { d.exercises[exIdx].sets[sIdx].drops.push({ weight: "", reps: "" }); })}>
                    <ChevronDown size={12} /> Añadir dropset
                  </button>
                </div>
              ))}

              <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", marginTop: "0.5rem" }}>
                <button className="btn btn-outline" style={{ padding: "0.25rem 0.6rem", fontSize: "0.8rem" }}
                  onClick={() => update((d) => {
                    const last = d.exercises[exIdx].sets.at(-1);
                    d.exercises[exIdx].sets.push(emptySet(last?.per_side, last?.weight ?? ""));
                  })}>
                  <Plus size={14} /> Serie
                </button>
              </div>
              <input className="form-input" style={{ marginTop: "0.6rem", fontSize: "0.85rem" }} placeholder="Nota del ejercicio (p. ej. «última muy dura»)"
                value={ex.note} onChange={(e) => update((d) => { d.exercises[exIdx].note = e.target.value; })} />
            </div>
          );
        })}
      </div>

      <div className="form-group" style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
        <select className="form-select" value={pick} onChange={(e) => setPick(e.target.value)} style={{ flex: 1 }}>
          <option value="">Añadir ejercicio…</option>
          {exercises.map((e) => <option key={e.id} value={e.id}>{e.name} · {e.muscle_group}</option>)}
        </select>
        <button className="btn btn-outline" onClick={addExercise} disabled={!pick}><Plus size={14} /> Añadir</button>
      </div>

      <div className="form-group">
        <label className="form-label">Notas de la sesión</label>
        <textarea className="form-textarea" rows={2} value={draft.notes} placeholder="Cómo te has sentido, sueño, energía…"
          onChange={(e) => update((d) => { d.notes = e.target.value; })} />
      </div>

      <p style={{ fontSize: "0.78rem", color: "var(--text-muted)", marginBottom: "0.8rem" }}>
        Las series sin reps no se guardan. Las reps admiten medias (7,5). Lo apuntado se conserva si recargas la página.
      </p>
      {error && <p style={{ color: "var(--color-accent)", marginBottom: "0.8rem", fontSize: "0.9rem" }}>{error}</p>}

      <div style={{ display: "flex", justifyContent: "flex-end", gap: "0.8rem", flexWrap: "wrap" }}>
        <button className="btn btn-outline" onClick={discard}>Descartar</button>
        <button className="btn btn-primary" onClick={save} disabled={saving}>{saving ? "Guardando…" : "Finalizar y guardar"}</button>
      </div>
    </div>
  );
};
