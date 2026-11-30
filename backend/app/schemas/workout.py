from pydantic import BaseModel, Field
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
    target_reps: int = Field(ge=1, le=100)

class RoutineExerciseCreate(RoutineExerciseBase):
    pass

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
    weight: float = Field(ge=0, le=1000)  # kg
    reps: int = Field(ge=0, le=200)
    rpe: Optional[int] = Field(default=None, ge=1, le=10)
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
