from pydantic import BaseModel
from typing import List, Optional, Dict
from datetime import date

# Registro de Peso/Grasa
class BodyStatBase(BaseModel):
    weight: float
    body_fat_percentage: Optional[float] = None
    recorded_at: date

class BodyStatCreate(BodyStatBase):
    pass

class BodyStatResponse(BodyStatBase):
    id: str

    class Config:
        from_attributes = True

# Progreso de levantamientos por ejercicio
class ExerciseProgressPoint(BaseModel):
    date: str
    max_weight: float
    estimated_1rm: float

class ExerciseProgressHistory(BaseModel):
    exercise_id: str
    exercise_name: str
    muscle_group: str
    history: List[ExerciseProgressPoint]

# Estructura del Dashboard unificado
class DashboardData(BaseModel):
    weight_history: List[BodyStatResponse]
    exercise_progress: List[ExerciseProgressHistory]
