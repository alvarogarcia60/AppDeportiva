"""Doble progresión: sugerencia de peso y reps para el próximo entreno.

Regla (por ejercicio, con un rango objetivo min-max de reps):
- Si en la última sesión llegaste al **techo del rango en todas las series** objetivo,
  sube el peso (incremento del ejercicio o, si no hay, según el equipamiento) y busca
  de nuevo el mínimo del rango.
- Si no, **mismo peso** y busca igualar o superar las reps de la vez pasada (una más
  en cada serie, sin pasar del techo).

Solo cuentan las series principales (las bajadas de los dropsets no) y las series con
reps anotadas. La última sesión se busca primero dentro de la misma rutina, porque el
mismo ejercicio puede tener rangos distintos en días distintos (pec-dec en PUSH y UPPER).
"""
from dataclasses import dataclass, field
from typing import Optional

from sqlalchemy.orm import Session

from app.models.models import Exercise, RoutineExercise, WorkoutSession, WorkoutSet

DEFAULT_INCREMENTS = {
    "Poleas": 1.25,
    "Mancuernas": 2.0,
    "Barra": 2.5,
    "Máquina": 2.5,
}
FALLBACK_INCREMENT = 2.5


@dataclass
class LastSet:
    set_number: int
    weight: float
    per_side: bool
    reps: Optional[float]


@dataclass
class Suggestion:
    action: str  # subir_peso | subir_reps | sin_historial | sin_datos
    message: str
    sets: list = field(default_factory=list)  # dicts compatibles con SetSuggestion


def increment_for(exercise: Exercise, weight_increment: Optional[float]) -> float:
    if weight_increment:
        return weight_increment
    return DEFAULT_INCREMENTS.get(exercise.equipment_type, FALLBACK_INCREMENT)


def _fmt(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def suggest(last_main_sets: list[LastSet], target_sets: int, reps_min: int, reps_max: int,
            increment: float) -> Suggestion:
    """Lógica pura (sin BD) para poder probarla de forma aislada."""
    if not last_main_sets:
        return Suggestion(
            "sin_historial",
            f"Primera vez: elige un peso con el que llegues a {reps_min}-{reps_max} reps.",
        )
    main = sorted(last_main_sets, key=lambda s: s.set_number)
    known = [s for s in main if s.reps is not None]
    if not known:
        return Suggestion("sin_datos", "La vez pasada no se anotaron las reps: repite el peso y apúntalas.")

    # Series a planificar: las objetivo (o las que hiciste, si fueron más)
    planned = main[:max(target_sets, 1)]
    while len(planned) < target_sets:  # hiciste menos series de las previstas
        prev = planned[-1]
        planned.append(LastSet(prev.set_number + 1, prev.weight, prev.per_side, None))

    at_top = len(known) >= target_sets and all(s.reps >= reps_max for s in known[:target_sets])

    sets = []
    if at_top:
        for s in planned:
            sets.append({
                "set_number": s.set_number, "weight": round(s.weight + increment, 2),
                "per_side": s.per_side, "target_reps": reps_min,
                "last_weight": s.weight, "last_reps": s.reps,
            })
        top = sets[0]
        lado = " por lado" if top["per_side"] else ""
        return Suggestion(
            "subir_peso",
            f"Llegaste a {reps_max} reps en todas las series: sube a {_fmt(top['weight'])} kg{lado} "
            f"(+{_fmt(increment)}) y busca al menos {reps_min} reps.",
            sets,
        )

    for s in planned:
        if s.reps is None:
            target = reps_min
        elif s.reps >= reps_max:
            target = s.reps  # esa serie ya está en el techo: mantenla
        else:
            target = min(int(s.reps) + 1, reps_max)
        sets.append({
            "set_number": s.set_number, "weight": s.weight, "per_side": s.per_side,
            "target_reps": target, "last_weight": s.weight, "last_reps": s.reps,
        })
    pending = [s for s in planned if s.reps is None or s.reps < reps_max]
    return Suggestion(
        "subir_reps",
        f"Mismo peso: iguala o supera las reps de la vez pasada. Cuando llegues a {reps_max} "
        f"en todas las series ({len(pending)} pendiente{'s' if len(pending) != 1 else ''}), toca subir.",
        sets,
    )


def last_session_with_exercise(db: Session, user_id: str, exercise_id: str,
                               routine_id: Optional[str] = None) -> Optional[WorkoutSession]:
    base = (
        db.query(WorkoutSession)
        .join(WorkoutSet, WorkoutSet.workout_session_id == WorkoutSession.id)
        .filter(WorkoutSession.user_id == user_id, WorkoutSet.exercise_id == exercise_id)
        .order_by(WorkoutSession.date.desc())
    )
    if routine_id:
        same = base.filter(WorkoutSession.routine_id == routine_id).first()
        if same:
            return same
    return base.first()


def progression_for(db: Session, user_id: str, rex: RoutineExercise) -> dict:
    session = last_session_with_exercise(db, user_id, rex.exercise_id, rex.routine_id)
    last_sets = []
    main = []
    if session:
        last_sets = [s for s in session.workout_sets if s.exercise_id == rex.exercise_id]
        main = [LastSet(s.set_number, s.weight, s.per_side, s.reps) for s in last_sets if s.drop_index == 0]
    inc = increment_for(rex.exercise, rex.weight_increment)
    sug = suggest(main, rex.target_sets, rex.target_reps_min, rex.target_reps_max, inc)
    return {
        "exercise_id": rex.exercise_id,
        "exercise_name": rex.exercise.name,
        "target_sets": rex.target_sets,
        "target_reps_min": rex.target_reps_min,
        "target_reps_max": rex.target_reps_max,
        "notes": rex.notes,
        "action": sug.action,
        "message": sug.message,
        "last_session_id": session.id if session else None,
        "last_session_date": session.date if session else None,
        "last_session_date_is_estimated": bool(session and session.date_is_estimated),
        "last_sets": last_sets,
        "suggested_sets": sug.sets,
    }
