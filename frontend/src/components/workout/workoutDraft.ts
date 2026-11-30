import { api } from "../../services/api";
import type { ExerciseProgression, Routine, RoutineProgression } from "../../types/workout";
import { formatNum } from "../../utils/sets";

// --- Borrador del entreno (se guarda en el navegador para no perderlo al recargar) ---

export interface DraftDrop {
  weight: string;
  reps: string;
}

export interface DraftSet {
  weight: string;
  per_side: boolean;
  reps: string;
  rpe: string;
  to_failure: boolean;
  target?: number; // reps sugeridas (placeholder)
  drops: DraftDrop[];
}

export interface DraftExercise {
  exercise_id: string;
  exercise_name: string;
  equipment_type?: string;
  note: string;
  progression?: ExerciseProgression;
  sets: DraftSet[];
}

export interface WorkoutDraft {
  name: string;
  routine_id?: string;
  notes: string;
  started_at: string;
  exercises: DraftExercise[];
}

const DRAFT_KEY = "fittrack_active_workout";

export const loadDraft = (): WorkoutDraft | null => {
  try {
    const raw = localStorage.getItem(DRAFT_KEY);
    return raw ? (JSON.parse(raw) as WorkoutDraft) : null;
  } catch {
    return null;
  }
};

export const saveDraft = (d: WorkoutDraft | null) => {
  try {
    if (d) localStorage.setItem(DRAFT_KEY, JSON.stringify(d));
    else localStorage.removeItem(DRAFT_KEY);
  } catch {
    /* sin almacenamiento: el entreno sigue en memoria */
  }
};

export const emptySet = (per_side = false, weight = "", target?: number): DraftSet => ({
  weight, per_side, reps: "", rpe: "", to_failure: false, target, drops: [],
});

const setsFromProgression = (p: ExerciseProgression): DraftSet[] => {
  if (p.suggested_sets.length) {
    return p.suggested_sets.map((s) => emptySet(s.per_side, formatNum(s.weight), s.target_reps));
  }
  const perSide = p.last_sets.some((s) => s.per_side);
  return Array.from({ length: p.target_sets }, () => emptySet(perSide));
};

export const draftFromRoutine = async (routine: Routine): Promise<WorkoutDraft> => {
  const prog = await api.get<RoutineProgression>(`/workouts/routines/${routine.id}/next`);
  return {
    name: routine.name,
    routine_id: routine.id,
    notes: "",
    started_at: new Date().toISOString(),
    exercises: prog.exercises.map((p) => ({
      exercise_id: p.exercise_id,
      exercise_name: p.exercise_name,
      equipment_type: routine.routine_exercises.find((re) => re.exercise.id === p.exercise_id)?.exercise.equipment_type,
      note: "",
      progression: p,
      sets: setsFromProgression(p),
    })),
  };
};

export const freeDraft = (): WorkoutDraft => ({
  name: "Entreno libre",
  notes: "",
  started_at: new Date().toISOString(),
  exercises: [],
});

