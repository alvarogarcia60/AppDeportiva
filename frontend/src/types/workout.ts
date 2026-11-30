export interface Exercise {
  id: string;
  name: string;
  muscle_group: string;
  equipment_type: string;
  description?: string;
  owner_id?: string | null;
}

export interface RoutineExercise {
  id: string;
  exercise: Exercise;
  exercise_id: string;
  order_index: number;
  target_sets: number;
  target_reps_min: number;
  target_reps_max: number;
  weight_increment?: number | null;
  notes?: string | null;
}

export interface Routine {
  id: string;
  name: string;
  description?: string | null;
  created_at: string;
  routine_exercises: RoutineExercise[];
}

export interface WorkoutSet {
  id: string;
  exercise_id: string;
  set_number: number;
  drop_index: number;
  weight: number;
  per_side: boolean;
  reps: number | null;
  rpe?: number | null;
  to_failure: boolean;
  is_completed: boolean;
  exercise: Exercise;
}

export interface ExerciseNote {
  id: string;
  exercise_id: string;
  note: string;
}

export interface WorkoutSession {
  id: string;
  routine_id?: string | null;
  name: string;
  date: string;
  date_is_estimated: boolean;
  notes?: string | null;
  source?: string | null;
  workout_sets: WorkoutSet[];
  exercise_notes: ExerciseNote[];
}

export interface SetSuggestion {
  set_number: number;
  weight: number;
  per_side: boolean;
  target_reps: number;
  last_weight?: number | null;
  last_reps?: number | null;
}

export type ProgressionAction = "subir_peso" | "subir_reps" | "sin_historial" | "sin_datos";

export interface ExerciseProgression {
  exercise_id: string;
  exercise_name: string;
  target_sets: number;
  target_reps_min: number;
  target_reps_max: number;
  notes?: string | null;
  action: ProgressionAction;
  message: string;
  last_session_id?: string | null;
  last_session_date?: string | null;
  last_session_date_is_estimated: boolean;
  last_sets: WorkoutSet[];
  suggested_sets: SetSuggestion[];
}

export interface RoutineProgression {
  routine_id: string;
  routine_name: string;
  exercises: ExerciseProgression[];
}

export interface ImportResult {
  routines_created: number;
  exercises_created: number;
  sessions_created: number;
  sessions_skipped: number;
  warnings: string[];
}
