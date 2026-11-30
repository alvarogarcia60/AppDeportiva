from pydantic import BaseModel, Field, field_validator, model_validator
from typing import List, Optional
from datetime import datetime

# Ejercicios
class ExerciseBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    muscle_group: str = Field(min_length=1, max_length=100)
    equipment_type: str = Field(min_length=1, max_length=100)
    description: Optional[str] = None

class ExerciseCreate(ExerciseBase):
    pass

class ExerciseResponse(ExerciseBase):
    id: str
    owner_id: Optional[str] = None  # None = catálogo común

    class Config:
        from_attributes = True

# Ejercicio dentro de una Rutina (Template)
class RoutineExerciseBase(BaseModel):
    exercise_id: str
    order_index: int = Field(ge=0)
    target_sets: int = Field(ge=1, le=20)
    # Rango de reps objetivo (doble progresión). Si min == max son reps fijas.
    target_reps_min: int = Field(ge=1, le=100)
    target_reps_max: int = Field(ge=1, le=100)
    weight_increment: Optional[float] = Field(default=None, gt=0, le=50)
    notes: Optional[str] = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def _check_range(self):
        if self.target_reps_min > self.target_reps_max:
            raise ValueError("El mínimo del rango de reps no puede ser mayor que el máximo")
        return self

class RoutineExerciseCreate(RoutineExerciseBase):
    @model_validator(mode="before")
    @classmethod
    def _legacy_target_reps(cls, data):
        # Compatibilidad: `target_reps` (un solo número) = rango fijo
        if isinstance(data, dict) and "target_reps" in data:
            data = dict(data)
            reps = data.pop("target_reps")
            data.setdefault("target_reps_min", reps)
            data.setdefault("target_reps_max", reps)
        return data

class RoutineExerciseResponse(RoutineExerciseBase):
    id: str
    exercise: ExerciseResponse

    class Config:
        from_attributes = True

# Rutina (Template completo)
class RoutineBase(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: Optional[str] = None

class RoutineCreate(RoutineBase):
    routine_exercises: List[RoutineExerciseCreate] = []

class RoutineResponse(RoutineBase):
    id: str
    created_at: datetime
    routine_exercises: List[RoutineExerciseResponse]

    class Config:
        from_attributes = True

# Sets de Entrenamiento (Log real)
class WorkoutSetBase(BaseModel):
    exercise_id: str
    set_number: int = Field(ge=1)
    # 0 = serie principal; 1, 2... = bajadas del dropset de esa serie
    drop_index: int = Field(default=0, ge=0, le=10)
    weight: float = Field(ge=0, le=1000)  # kg (por lado si per_side)
    per_side: bool = False
    # Admite medias repes (7.5). None = no se anotó.
    reps: Optional[float] = Field(default=None, ge=0, le=200)
    rpe: Optional[float] = Field(default=None, ge=1, le=10)
    to_failure: bool = False
    is_completed: bool = True

    @field_validator("reps")
    @classmethod
    def _half_reps(cls, v):
        if v is not None and (v * 2) != int(v * 2):
            raise ValueError("Las repeticiones van de media en media (p. ej. 7 o 7,5)")
        return v

class WorkoutSetCreate(WorkoutSetBase):
    pass

class WorkoutSetResponse(WorkoutSetBase):
    id: str
    exercise: ExerciseResponse

    class Config:
        from_attributes = True

class ExerciseNoteBase(BaseModel):
    exercise_id: str
    note: str = Field(min_length=1, max_length=1000)

class ExerciseNoteResponse(ExerciseNoteBase):
    id: str

    class Config:
        from_attributes = True

# Sesión de Entrenamiento (Log real completo)
class WorkoutSessionBase(BaseModel):
    routine_id: Optional[str] = None
    name: str = Field(min_length=1, max_length=255)
    date: datetime
    date_is_estimated: bool = False
    notes: Optional[str] = Field(default=None, max_length=2000)

class WorkoutSessionCreate(WorkoutSessionBase):
    workout_sets: List[WorkoutSetCreate]
    exercise_notes: List[ExerciseNoteBase] = []

    @model_validator(mode="after")
    def _drops_have_main_set(self):
        mains = {(s.exercise_id, s.set_number) for s in self.workout_sets if s.drop_index == 0}
        for s in self.workout_sets:
            if s.drop_index > 0 and (s.exercise_id, s.set_number) not in mains:
                raise ValueError(f"La bajada del dropset de la serie {s.set_number} no tiene serie principal")
        return self

class WorkoutSessionResponse(WorkoutSessionBase):
    id: str
    source: Optional[str] = None
    workout_sets: List[WorkoutSetResponse]
    exercise_notes: List[ExerciseNoteResponse] = []

    class Config:
        from_attributes = True

# Sugerencia de progresión para el próximo entreno
class SetSuggestion(BaseModel):
    set_number: int
    weight: float
    per_side: bool
    target_reps: float           # reps a buscar (igualar o superar)
    last_weight: Optional[float] = None
    last_reps: Optional[float] = None

class ExerciseProgression(BaseModel):
    exercise_id: str
    exercise_name: str
    target_sets: int
    target_reps_min: int
    target_reps_max: int
    notes: Optional[str] = None
    # "subir_peso" | "subir_reps" | "sin_historial" | "sin_datos"
    action: str
    message: str
    last_session_id: Optional[str] = None
    last_session_date: Optional[datetime] = None
    last_session_date_is_estimated: bool = False
    last_sets: List[WorkoutSetResponse] = []
    suggested_sets: List[SetSuggestion] = []

class RoutineProgression(BaseModel):
    routine_id: str
    routine_name: str
    exercises: List[ExerciseProgression]

class ImportRequest(BaseModel):
    text: str = Field(min_length=1, max_length=500_000)

class ImportResult(BaseModel):
    routines_created: int
    exercises_created: int
    sessions_created: int
    sessions_skipped: int
    warnings: List[str]
