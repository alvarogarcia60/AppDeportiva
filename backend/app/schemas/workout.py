from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

# Ejercicios
class ExerciseBase(BaseModel):
    name: str
    muscle_group: str
    equipment_type: str
    description: Optional[str] = None

class ExerciseCreate(ExerciseBase):
    pass

class ExerciseResponse(ExerciseBase):
    id: str

    class Config:
        from_attributes = True

# Ejercicio dentro de una Rutina (Template)
class RoutineExerciseBase(BaseModel):
    exercise_id: str
    order_index: int
    target_sets: int
    target_reps: int

class RoutineExerciseCreate(RoutineExerciseBase):
    pass

class RoutineExerciseResponse(RoutineExerciseBase):
    id: str
    exercise: ExerciseResponse

    class Config:
        from_attributes = True

# Rutina (Template completo)
class RoutineBase(BaseModel):
    name: str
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
    set_number: int
    weight: float
    reps: int
    rpe: Optional[int] = None
    is_completed: bool = True

class WorkoutSetCreate(WorkoutSetBase):
    pass

class WorkoutSetResponse(WorkoutSetBase):
    id: str
    exercise: ExerciseResponse

    class Config:
        from_attributes = True

# Sesión de Entrenamiento (Log real completo)
class WorkoutSessionBase(BaseModel):
    routine_id: Optional[str] = None
    name: str
    date: datetime
    notes: Optional[str] = None

class WorkoutSessionCreate(WorkoutSessionBase):
    workout_sets: List[WorkoutSetCreate]

class WorkoutSessionResponse(WorkoutSessionBase):
    id: str
    workout_sets: List[WorkoutSetResponse]

    class Config:
        from_attributes = True
