"""Importar marcas de entrenos escritas a mano en Markdown.

Formato esperado (el de las hojas de marcas mensuales):

    # Marcas de entrenos — Noviembre 2026
    ## PUSH
    > Nota de la rutina (opcional)
    ### Press inclinado (2×6-10)
    - Referencia/objetivos: 20×10 / 20×8 | ...
    - Nota: "comentario"
    - 1º: 20/lado×10, 20/lado×8
    - 3º: 22,5/lado×7,5 ("jajaja", con media repe), 20/lado×10
    - 4º (con barra Z): 15×12, 15×11 + 10×6. "Comentario"
    - 5º: pendiente

- `peso×reps`, decimales con coma, `/lado` = peso por lado, `+ peso×reps` = bajada de dropset.
- `×?` = reps sin anotar (se guarda vacío y se avisa). `pendiente` / `no realizado` se omiten.
- Las fechas reales no se conocen: cada sesión recibe una fecha **aproximada** dentro del
  mes (solo para ordenar) y se marca `date_is_estimated`.

El parser (`parse_marks`) no toca la BD; `import_marks` crea rutinas, ejercicios propios
que falten y sesiones para un usuario. Es idempotente: no duplica sesiones ya importadas.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.models import (
    Exercise, Routine, RoutineExercise, WorkoutExerciseNote, WorkoutSession, WorkoutSet,
)
from app.services.catalog import visible_exercises

SOURCE = "import:marcas"

MONTHS = {
    "enero": 1, "febrero": 2, "marzo": 3, "abril": 4, "mayo": 5, "junio": 6, "julio": 7,
    "agosto": 8, "septiembre": 9, "setiembre": 9, "octubre": 10, "noviembre": 11, "diciembre": 12,
}

# Nombre en la hoja -> ejercicio del catálogo. `variants` elige otro ejercicio según lo que
# va entre paréntesis en la sesión ("2º (sentado)"); `default` se usa cuando no coincide
# ninguna variante. `per_side`: el peso de la hoja es por lado aunque no ponga "/lado".
EXERCISE_MAP: dict[str, dict] = {
    "pec-dec": {"name": "Pec-deck (contractora)"},
    "pec-dec inverso": {"name": "Pec-deck inverso"},
    "press inclinado": {"name": "Press inclinado en máquina", "per_side": True},
    "press militar": {"name": "Press militar"},
    "press horizontal": {"name": "Press horizontal en máquina"},
    "elevaciones laterales en polea": {"name": "Elevaciones laterales en polea"},
    "extension de triceps en polea": {"name": "Extensión de tríceps en polea"},
    "extension de triceps unilateral": {"name": "Extensión de tríceps unilateral en polea"},
    "press frances unilateral": {"name": "Press francés unilateral"},
    "jalon supino": {"name": "Jalón supino"},
    "jalon en polea": {"name": "Jalón al pecho"},
    "remo en maquina": {"name": "Remo en máquina"},
    "remo para espalda alta": {"name": "Remo para espalda alta"},
    "pull-over en polea": {"name": "Pull-over en polea"},
    "curl predicador": {"name": "Curl predicador"},
    "curl en banco inclinado con mancuernas": {"name": "Curl inclinado con mancuernas"},
    "sentadilla hack": {"name": "Sentadilla hack", "per_side": True},
    "curl femoral": {
        "name": "Curl femoral sentado",
        "variants": {"sentado": "Curl femoral sentado"},
        # La 1ª sesión de noviembre no fue en la máquina sentado: no se mezcla con ella
        "default": "Curl femoral (otra máquina)",
        "group": "Piernas",
    },
    "aductores / abductores": {
        "name": "Aductores en máquina",
        "variants": {"abductores": "Abductores en máquina", "aductores": "Aductores en máquina"},
    },
    "elevaciones de gemelos": {"name": "Elevación de talones"},
    "extension de cuadriceps": {"name": "Extensión de cuádriceps"},
}

# Orden aproximado de la rotación para repartir fechas estimadas
ROTATION = ["PUSH", "PULL", "LEGS", "UPPER"]

_HEADER_RE = re.compile(r"^###\s+(.+?)\s*\((\d+)\s*[×x]\s*(\d+)(?:\s*-\s*(\d+))?\)\s*$")
_SESSION_RE = re.compile(r"^-\s*(\d+)\s*º\s*(?:\(([^)]*)\))?\s*:\s*(.*)$")
_SET_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(/\s*lado)?\s*[×x]\s*(\d+(?:[.,]\d+)?|\?)")
_SKIP_RE = re.compile(r"^(pendiente|no realizado)\b", re.IGNORECASE)


def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return "".join(c for c in text if not unicodedata.combining(c)).strip()


def _num(text: str) -> float:
    return float(text.replace(",", "."))


@dataclass
class ParsedSet:
    set_number: int
    drop_index: int
    weight: float
    per_side: bool
    reps: Optional[float]


@dataclass
class ParsedSession:
    index: int
    variant: Optional[str]
    sets: list[ParsedSet]
    notes: list[str]
    incomplete: bool


@dataclass
class ParsedExercise:
    name: str
    target_sets: int
    reps_min: int
    reps_max: int
    reference: Optional[str] = None
    notes: list[str] = field(default_factory=list)
    sessions: list[ParsedSession] = field(default_factory=list)


@dataclass
class ParsedRoutine:
    name: str
    notes: list[str] = field(default_factory=list)
    exercises: list[ParsedExercise] = field(default_factory=list)


@dataclass
class ParsedMarks:
    year: Optional[int]
    month: Optional[int]
    routines: list[ParsedRoutine]


def _clean_note(text: str) -> str:
    return text.replace('"', "").replace("“", "").replace("”", "").strip(" .,;")


def parse_sets(content: str) -> tuple[list[ParsedSet], list[str], bool]:
    """Series de una línea de sesión + notas + si hay datos incompletos."""
    incomplete = "⚠" in content
    notes = []
    # 1. Comentarios entre paréntesis (pueden llevar comillas dentro)
    for m in re.finditer(r"\(([^()]*)\)", content):
        notes.append(_clean_note(m.group(1)))
    content = re.sub(r"\([^()]*\)", " ", content)
    # 2. Comentarios entre comillas
    for m in re.finditer(r"[\"“]([^\"”]*)[\"”]", content):
        notes.append(_clean_note(m.group(1)))
    content = re.sub(r"[\"“][^\"”]*[\"”]", " ", content)
    content = content.replace("⚠️", " ").replace("⚠", " ")

    sets: list[ParsedSet] = []
    prev_end = 0
    set_number = 0
    for m in _SET_RE.finditer(content):
        between = content[prev_end:m.start()]
        is_drop = "+" in between and sets
        reps = None if m.group(3) == "?" else _num(m.group(3))
        if reps is None:
            incomplete = True
        if is_drop:
            drop_index = sets[-1].drop_index + 1
        else:
            set_number += 1
            drop_index = 0
        sets.append(ParsedSet(set_number, drop_index, _num(m.group(1)), bool(m.group(2)), reps))
        prev_end = m.end()
    return sets, [n for n in notes if n], incomplete


def parse_marks(text: str) -> ParsedMarks:
    year = month = None
    routines: list[ParsedRoutine] = []
    routine: Optional[ParsedRoutine] = None
    exercise: Optional[ParsedExercise] = None

    for raw in text.splitlines():
        line = raw.strip()
        if line.startswith("# ") and year is None:
            m = re.search(r"([A-Za-zÁÉÍÓÚáéíóú]+)\s+(\d{4})", line)
            if m and _norm(m.group(1)) in MONTHS:
                month, year = MONTHS[_norm(m.group(1))], int(m.group(2))
            continue
        if line.startswith("## "):
            routine = ParsedRoutine(name=line[3:].strip())
            routines.append(routine)
            exercise = None
            continue
        if routine is None:
            continue
        if line.startswith("### "):
            m = _HEADER_RE.match(line)
            if not m:
                exercise = None
                continue
            lo = int(m.group(3))
            hi = int(m.group(4)) if m.group(4) else lo
            exercise = ParsedExercise(m.group(1).strip(), int(m.group(2)), min(lo, hi), max(lo, hi))
            routine.exercises.append(exercise)
            continue
        if line.startswith(">"):
            note = line.lstrip("> ").strip()
            if note and exercise is None:
                routine.notes.append(note)
            continue
        if exercise is None or not line.startswith("-"):
            continue

        m = _SESSION_RE.match(line)
        if m:
            content = m.group(3).strip()
            if _SKIP_RE.match(content):
                continue
            sets, notes, incomplete = parse_sets(content)
            if not sets:
                continue
            variant = _clean_note(m.group(2)) if m.group(2) else None
            exercise.sessions.append(ParsedSession(int(m.group(1)), variant, sets, notes, incomplete))
            continue

        body = line.lstrip("- ").strip()
        key, _, value = body.partition(":")
        if _norm(key).startswith("referencia"):
            exercise.reference = value.strip()
        elif value:
            exercise.notes.append(f"{key.strip()}: {_clean_note(value)}")

    # Solo secciones que de verdad son rutinas (con ejercicios y sesiones)
    routines = [r for r in routines if any(e.sessions for e in r.exercises)]
    return ParsedMarks(year, month, routines)


# --- Importación a la BD -----------------------------------------------------------

@dataclass
class ImportReport:
    routines_created: int = 0
    exercises_created: int = 0
    sessions_created: int = 0
    sessions_skipped: int = 0
    warnings: list[str] = field(default_factory=list)


def _resolve_name(sheet_name: str, variant: Optional[str], in_session: bool = True) -> tuple[str, bool]:
    """Ejercicio de la app para un nombre de la hoja (y la variante de esa sesión)."""
    entry = EXERCISE_MAP.get(_norm(sheet_name))
    if entry is None:
        return sheet_name, False
    if in_session:
        v = _norm(variant or "")
        for key, name in entry.get("variants", {}).items():
            if key in v:
                return name, entry.get("per_side", False)
        if "default" in entry:
            return entry["default"], entry.get("per_side", False)
    return entry["name"], entry.get("per_side", False)


def _is_mapped_variant(sheet_name: str, variant: Optional[str]) -> bool:
    """True si la sesión es del ejercicio "normal" (sin variante o con una variante conocida)."""
    if not variant:
        return True
    entry = EXERCISE_MAP.get(_norm(sheet_name), {})
    return any(k in _norm(variant) for k in entry.get("variants", {}))


def _weight_steps(parsed: ParsedMarks) -> dict[str, float]:
    """Incremento de peso por ejercicio: el menor salto entre los pesos usados en la hoja
    (refleja las placas de cada máquina: 6,8 -> 8,05 en poleas, 73 -> 79 en el pec-dec).
    No cuenta sesiones con variantes desconocidas ("con barra Z")."""
    weights: dict[str, set[float]] = {}
    for pr in parsed.routines:
        for pe in pr.exercises:
            for ps in pe.sessions:
                if ps.variant and not _is_mapped_variant(pe.name, ps.variant):
                    continue
                name, _ = _resolve_name(pe.name, ps.variant)
                weights.setdefault(name.lower(), set()).update(s.weight for s in ps.sets if s.drop_index == 0)
    steps = {}
    for name, ws in weights.items():
        step = _smallest_step(ws)
        if step:
            steps[name] = step
    return steps


def _smallest_step(weights: set[float]) -> Optional[float]:
    ordered = sorted(weights)
    steps = [round(b - a, 2) for a, b in zip(ordered, ordered[1:]) if b - a > 0.01]
    return min(steps) if steps else None


def _estimated_date(base: date, routine_name: str, index: int) -> datetime:
    offset = ROTATION.index(routine_name.upper()) if routine_name.upper() in ROTATION else 0
    day = base + timedelta(days=(index - 1) * 7 + offset)
    # No salirse del mes
    while day.month != base.month:
        day -= timedelta(days=1)
    return datetime(day.year, day.month, day.day, 12, 0)


class _ExerciseResolver:
    def __init__(self, db: Session, user_id: str, report: ImportReport):
        self.db, self.user_id, self.report = db, user_id, report
        self.cache: dict[str, Exercise] = {}

    def get(self, name: str, muscle_group: str = "Otros", equipment: str = "Máquina") -> Exercise:
        key = name.lower()
        if key in self.cache:
            return self.cache[key]
        ex = (visible_exercises(self.db, self.user_id)
              .filter(func.lower(Exercise.name) == key)
              .order_by(Exercise.owner_id.is_(None))  # el propio antes que el común
              .first())
        if ex is None:
            ex = Exercise(owner_id=self.user_id, name=name, muscle_group=muscle_group,
                          equipment_type=equipment, description="Creado al importar marcas")
            self.db.add(ex)
            self.db.flush()
            self.report.exercises_created += 1
        self.cache[key] = ex
        return ex


def import_marks(db: Session, user_id: str, text: str, base_date: Optional[date] = None) -> ImportReport:
    parsed = parse_marks(text)
    report = ImportReport()
    if not parsed.routines:
        report.warnings.append("No se ha encontrado ninguna rutina con marcas en el texto.")
        return report

    if base_date is None:
        if parsed.year and parsed.month:
            base_date = date(parsed.year, parsed.month, 1)
        else:
            today = date.today()
            base_date = date(today.year, today.month, 1)
            report.warnings.append("No se encontró el mes en el título: se usan fechas del mes actual.")
    period = f"{base_date.month:02d}/{base_date.year}"
    resolver = _ExerciseResolver(db, user_id, report)
    steps = _weight_steps(parsed)

    for pr in parsed.routines:
        routine = (db.query(Routine)
                   .filter(Routine.user_id == user_id, func.lower(Routine.name) == pr.name.lower())
                   .first())
        if routine is None:
            routine = Routine(user_id=user_id, name=pr.name,
                              description=" ".join(pr.notes)[:500] or None)
            db.add(routine)
            db.flush()
            report.routines_created += 1
            for idx, pe in enumerate(pr.exercises):
                name, _ = _resolve_name(pe.name, None, in_session=False)
                ex = resolver.get(name)
                notes = []
                if pe.reference:
                    notes.append(f"Referencia/objetivos: {pe.reference}")
                notes.extend(pe.notes)
                db.add(RoutineExercise(
                    routine_id=routine.id, exercise_id=ex.id, order_index=idx,
                    target_sets=pe.target_sets, target_reps_min=pe.reps_min, target_reps_max=pe.reps_max,
                    weight_increment=steps.get(name.lower()),
                    notes=" · ".join(notes)[:1000] or None,
                ))

        indices = sorted({ps.index for pe in pr.exercises for ps in pe.sessions})
        for index in indices:
            session_name = f"{pr.name} · {index}º ({period})"
            exists = db.query(WorkoutSession).filter(
                WorkoutSession.user_id == user_id, WorkoutSession.name == session_name,
                WorkoutSession.source == SOURCE,
            ).first()
            if exists:
                report.sessions_skipped += 1
                continue

            notes = [f"Fecha desconocida: sesión {index}º de {pr.name} del {period}, importada de la hoja de marcas."]
            session = WorkoutSession(
                user_id=user_id, routine_id=routine.id, name=session_name,
                date=_estimated_date(base_date, pr.name, index), date_is_estimated=True,
                notes="\n".join(notes)[:2000], source=SOURCE,
            )
            db.add(session)
            db.flush()

            position = 0
            for pe in pr.exercises:
                for ps in (s for s in pe.sessions if s.index == index):
                    name, default_per_side = _resolve_name(pe.name, ps.variant)
                    group = EXERCISE_MAP.get(_norm(pe.name), {}).get("group", "Otros")
                    ex = resolver.get(name, muscle_group=group)
                    for st in ps.sets:
                        db.add(WorkoutSet(
                            workout_session_id=session.id, exercise_id=ex.id,
                            set_number=st.set_number, drop_index=st.drop_index, position=position,
                            weight=st.weight, per_side=st.per_side or default_per_side, reps=st.reps,
                        ))
                        position += 1
                    ex_notes = ([ps.variant] if ps.variant else []) + ps.notes
                    if ps.incomplete:
                        ex_notes.append("⚠️ Datos incompletos en la hoja")
                        report.warnings.append(f"{pr.name} {index}º · {pe.name}: datos incompletos")
                    if ex_notes:
                        db.add(WorkoutExerciseNote(workout_session_id=session.id, exercise_id=ex.id,
                                                   note="; ".join(ex_notes)[:1000]))
            report.sessions_created += 1

    db.commit()
    return report
