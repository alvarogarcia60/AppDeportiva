from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import User, Exercise, Routine, RoutineExercise, WorkoutSession, WorkoutSet
from app.schemas.workout import (
    ExerciseResponse, ExerciseCreate,
    RoutineResponse, RoutineCreate,
    WorkoutSessionResponse, WorkoutSessionCreate
)
from app.api.deps import get_current_user
from app.services.catalog import visible_exercises
from app.services.routine_generator import RoutineGenerator

router = APIRouter(prefix="/workouts", tags=["workouts"])

# --- EJERCICIOS ---

@router.get("/exercises", response_model=List[ExerciseResponse])
def get_exercises(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return visible_exercises(db, current_user.id).order_by(Exercise.muscle_group, Exercise.name).all()

@router.post("/exercises", response_model=ExerciseResponse, status_code=status.HTTP_201_CREATED)
def create_exercise(exercise_in: ExerciseCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    existing = visible_exercises(db, current_user.id).filter(Exercise.name.ilike(exercise_in.name.strip())).first()
    if existing:
        raise HTTPException(status_code=400, detail="Ya existe un ejercicio con ese nombre")

    # Los ejercicios creados por un usuario son solo suyos
    db_ex = Exercise(**exercise_in.model_dump(), owner_id=current_user.id)
    db.add(db_ex)
    db.commit()
    db.refresh(db_ex)
    return db_ex

# --- VALIDACIONES ---

def _check_exercises_visible(db: Session, user_id: str, exercise_ids) -> None:
    ids = set(exercise_ids)
    if not ids:
        return
    found = {e.id for e in visible_exercises(db, user_id).filter(Exercise.id.in_(ids)).all()}
    missing = ids - found
    if missing:
        raise HTTPException(status_code=400, detail=f"Ejercicio no encontrado: {sorted(missing)[0]}")

# --- RUTINAS (PLANTILLAS) ---

@router.post("/generate-plan", status_code=status.HTTP_200_OK)
def generate_workout_plan(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        generator = RoutineGenerator(db, current_user.id)
        result = generator.generate_plan()
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating plan: {str(e)}")
@router.get("/routines", response_model=List[RoutineResponse])
def get_routines(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Routine).filter(Routine.user_id == current_user.id).all()

@router.post("/routines", response_model=RoutineResponse, status_code=status.HTTP_201_CREATED)
def create_routine(routine_in: RoutineCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    _check_exercises_visible(db, current_user.id, [re.exercise_id for re in routine_in.routine_exercises])

    # Crear rutina
    db_routine = Routine(
        user_id=current_user.id,
        name=routine_in.name,
        description=routine_in.description
    )
    db.add(db_routine)
    db.commit()
    db.refresh(db_routine)
    
    # Añadir ejercicios asociados
    for idx, re in enumerate(routine_in.routine_exercises):
        db_re = RoutineExercise(
            routine_id=db_routine.id,
            exercise_id=re.exercise_id,
            order_index=re.order_index if re.order_index is not None else idx,
            target_sets=re.target_sets,
            target_reps=re.target_reps
        )
        db.add(db_re)
    
    db.commit()
    db.refresh(db_routine)
    return db_routine

@router.delete("/routines/{routine_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_routine(routine_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db_routine = db.query(Routine).filter(Routine.id == routine_id, Routine.user_id == current_user.id).first()
    if not db_routine:
        raise HTTPException(status_code=404, detail="Rutina no encontrada")
    
    db.delete(db_routine)
    db.commit()
    return None

# --- SESIONES DE ENTRENAMIENTO ---

@router.get("/sessions", response_model=List[WorkoutSessionResponse])
def get_workout_sessions(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(WorkoutSession).filter(WorkoutSession.user_id == current_user.id).order_by(WorkoutSession.date.desc()).all()

@router.post("/sessions", response_model=WorkoutSessionResponse, status_code=status.HTTP_201_CREATED)
def create_workout_session(session_in: WorkoutSessionCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if session_in.routine_id is not None:
        owned = db.query(Routine).filter(Routine.id == session_in.routine_id, Routine.user_id == current_user.id).first()
        if not owned:
            raise HTTPException(status_code=404, detail="Rutina no encontrada")
    _check_exercises_visible(db, current_user.id, [ws.exercise_id for ws in session_in.workout_sets])

    db_session = WorkoutSession(
        user_id=current_user.id,
        routine_id=session_in.routine_id,
        name=session_in.name,
        date=session_in.date,
        notes=session_in.notes
    )
    db.add(db_session)
    db.commit()
    db.refresh(db_session)
    
    # Crear los sets asociados
    for ws in session_in.workout_sets:
        db_set = WorkoutSet(
            workout_session_id=db_session.id,
            exercise_id=ws.exercise_id,
            set_number=ws.set_number,
            weight=ws.weight,
            reps=ws.reps,
            rpe=ws.rpe,
            is_completed=ws.is_completed
        )
        db.add(db_set)
    
    db.commit()
    db.refresh(db_session)
    return db_session

@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workout_session(session_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db_session = db.query(WorkoutSession).filter(WorkoutSession.id == session_id, WorkoutSession.user_id == current_user.id).first()
    if not db_session:
        raise HTTPException(status_code=404, detail="Sesión de entrenamiento no encontrada")
    
    db.delete(db_session)
    db.commit()
    return None
