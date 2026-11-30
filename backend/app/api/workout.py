from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from app.core.database import get_db
from app.models.models import User, Exercise, Routine, RoutineExercise, WorkoutSession, WorkoutSet, WorkoutExerciseNote
from app.schemas.workout import (
    ExerciseResponse, ExerciseCreate,
    RoutineResponse, RoutineCreate,
    WorkoutSessionResponse, WorkoutSessionCreate,
    RoutineProgression, ImportRequest, ImportResult,
)
from app.api.deps import get_current_user
from app.services.catalog import visible_exercises
from app.services.marks_import import import_marks
from app.services.progression import progression_for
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

    db_routine = Routine(
        user_id=current_user.id,
        name=routine_in.name,
        description=routine_in.description
    )
    db.add(db_routine)
    db.flush()
    _add_routine_exercises(db, db_routine, routine_in)
    db.commit()
    db.refresh(db_routine)
    return db_routine


def _add_routine_exercises(db: Session, routine: Routine, routine_in: RoutineCreate) -> None:
    for idx, re in enumerate(routine_in.routine_exercises):
        db.add(RoutineExercise(
            routine_id=routine.id,
            exercise_id=re.exercise_id,
            order_index=re.order_index if re.order_index is not None else idx,
            target_sets=re.target_sets,
            target_reps_min=re.target_reps_min,
            target_reps_max=re.target_reps_max,
            weight_increment=re.weight_increment,
            notes=re.notes,
        ))


def _get_own_routine(db: Session, routine_id: str, user_id: str) -> Routine:
    routine = db.query(Routine).filter(Routine.id == routine_id, Routine.user_id == user_id).first()
    if not routine:
        raise HTTPException(status_code=404, detail="Rutina no encontrada")
    return routine


@router.put("/routines/{routine_id}", response_model=RoutineResponse)
def update_routine(routine_id: str, routine_in: RoutineCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Sustituye nombre, descripción y ejercicios. Las sesiones ya registradas no cambian."""
    db_routine = _get_own_routine(db, routine_id, current_user.id)
    _check_exercises_visible(db, current_user.id, [re.exercise_id for re in routine_in.routine_exercises])
    db_routine.name = routine_in.name
    db_routine.description = routine_in.description
    db_routine.routine_exercises.clear()
    db.flush()
    _add_routine_exercises(db, db_routine, routine_in)
    db.commit()
    db.refresh(db_routine)
    return db_routine


@router.get("/routines/{routine_id}/next", response_model=RoutineProgression)
def get_routine_progression(routine_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Para cada ejercicio: lo que hiciste la vez pasada y qué toca hoy (doble progresión)."""
    routine = _get_own_routine(db, routine_id, current_user.id)
    return {
        "routine_id": routine.id,
        "routine_name": routine.name,
        "exercises": [progression_for(db, current_user.id, rex) for rex in routine.routine_exercises],
    }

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
    _check_exercises_visible(
        db, current_user.id,
        [ws.exercise_id for ws in session_in.workout_sets] + [n.exercise_id for n in session_in.exercise_notes],
    )

    db_session = WorkoutSession(
        user_id=current_user.id,
        routine_id=session_in.routine_id,
        name=session_in.name,
        date=session_in.date,
        date_is_estimated=session_in.date_is_estimated,
        notes=session_in.notes
    )
    db.add(db_session)
    db.flush()

    # Series (y bajadas de dropsets) en el orden en que se registraron
    for position, ws in enumerate(session_in.workout_sets):
        db.add(WorkoutSet(
            workout_session_id=db_session.id,
            position=position,
            **ws.model_dump(),
        ))
    for n in session_in.exercise_notes:
        db.add(WorkoutExerciseNote(workout_session_id=db_session.id, exercise_id=n.exercise_id, note=n.note.strip()))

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


# --- IMPORTAR MARCAS ---

@router.post("/import-marks", response_model=ImportResult)
def import_marks_endpoint(body: ImportRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    """Importa una hoja de marcas en Markdown (formato `peso×reps`) a las rutinas y el
    historial del usuario. No duplica sesiones ya importadas."""
    report = import_marks(db, current_user.id, body.text)
    return report.__dict__
