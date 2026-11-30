from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict
from datetime import date
from app.core.database import get_db
from app.models.models import User, BodyStat, WorkoutSession, WorkoutSet, Exercise
from app.schemas.stats import BodyStatResponse, BodyStatCreate, DashboardData, ExerciseProgressHistory, ExerciseProgressPoint
from app.api.deps import get_current_user

router = APIRouter(prefix="/stats", tags=["stats"])

@router.get("/body", response_model=List[BodyStatResponse])
def get_body_stats(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(BodyStat).filter(BodyStat.user_id == current_user.id).order_by(BodyStat.recorded_at.asc()).all()

@router.post("/body", response_model=BodyStatResponse, status_code=status.HTTP_201_CREATED)
def log_body_stat(stat_in: BodyStatCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Si ya existe un registro para esa fecha, lo actualizamos
    existing = db.query(BodyStat).filter(
        BodyStat.user_id == current_user.id,
        BodyStat.recorded_at == stat_in.recorded_at
    ).first()
    
    if existing:
        existing.weight = stat_in.weight
        existing.body_fat_percentage = stat_in.body_fat_percentage
        db.commit()
        db.refresh(existing)
        return existing
    
    db_stat = BodyStat(
        user_id=current_user.id,
        **stat_in.model_dump()
    )
    db.add(db_stat)
    db.commit()
    db.refresh(db_stat)
    return db_stat

@router.delete("/body/{stat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_body_stat(stat_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db_stat = db.query(BodyStat).filter(BodyStat.id == stat_id, BodyStat.user_id == current_user.id).first()
    if not db_stat:
        raise HTTPException(status_code=404, detail="Registro corporal no encontrado")
    db.delete(db_stat)
    db.commit()
    return None

@router.get("/dashboard", response_model=DashboardData)
def get_dashboard_data(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # 1. Obtener historial de peso corporal
    weight_history = db.query(BodyStat).filter(BodyStat.user_id == current_user.id).order_by(BodyStat.recorded_at.asc()).all()
    
    # 2. Obtener sesiones de entrenamiento del usuario para extraer las cargas por ejercicio
    sessions = db.query(WorkoutSession).filter(WorkoutSession.user_id == current_user.id).all()
    session_ids = [s.id for s in sessions]
    
    exercise_progress: List[ExerciseProgressHistory] = []
    
    if session_ids:
        # Obtener todos los sets del usuario
        sets = db.query(WorkoutSet).filter(WorkoutSet.workout_session_id.in_(session_ids)).all()
        
        # Agrupar por ejercicio y luego por fecha
        # Estructura: { exercise_id: { date_str: (max_weight, max_estimated_1rm) } }
        grouped_data: Dict[str, Dict[str, tuple]] = {}
        exercise_meta: Dict[str, Exercise] = {}
        
        for s in sets:
            # Solo series principales con reps anotadas (las bajadas de dropset no cuentan)
            if s.drop_index or s.reps is None:
                continue
            session_date = s.workout_session.date.strftime("%Y-%m-%d")
            ex_id = s.exercise_id
            
            if ex_id not in exercise_meta:
                exercise_meta[ex_id] = s.exercise
            
            # Estimación 1RM clásico de Epley: peso * (1 + reps/30) si reps > 1, sino peso
            est_1rm = s.weight * (1 + s.reps / 30.0) if s.reps > 1 else s.weight
            
            if ex_id not in grouped_data:
                grouped_data[ex_id] = {}
                
            if session_date not in grouped_data[ex_id]:
                grouped_data[ex_id][session_date] = (s.weight, est_1rm)
            else:
                curr_max, curr_1rm = grouped_data[ex_id][session_date]
                grouped_data[ex_id][session_date] = (
                    max(curr_max, s.weight),
                    max(curr_1rm, est_1rm)
                )
        
        # Construir el listado de progresos de cada ejercicio
        for ex_id, history_dict in grouped_data.items():
            ex = exercise_meta[ex_id]
            points: List[ExerciseProgressPoint] = []
            
            # Convertir a lista y ordenar por fecha
            for date_str, (max_w, max_1rm) in sorted(history_dict.items()):
                points.append(ExerciseProgressPoint(
                    date=date_str,
                    max_weight=round(max_w, 1),
                    estimated_1rm=round(max_1rm, 1)
                ))
            
            exercise_progress.append(ExerciseProgressHistory(
                exercise_id=ex_id,
                exercise_name=ex.name,
                muscle_group=ex.muscle_group,
                history=points
            ))
            
    return DashboardData(
        weight_history=weight_history,
        exercise_progress=exercise_progress
    )
