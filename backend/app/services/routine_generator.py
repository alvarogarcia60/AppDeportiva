import random
from sqlalchemy.orm import Session
from app.models.models import UserProfile, Exercise, Routine, RoutineExercise

# Nombres que usa el generador, para poder sustituir sus rutinas sin tocar las creadas a mano
GENERATED_NAMES = (
    {f"Full Body - Día {i}" for i in range(1, 4)}
    | {"Torso A", "Torso B", "Pierna A", "Pierna B", "Piernas A", "Piernas B"}
    | {"Empuje (Push)", "Tracción (Pull)", "Pierna (Legs)", "Torso (Upper)", "Pierna (Lower)"}
    | {f"{n} {l}" for n in ("Empuje (Push)", "Tracción (Pull)", "Pierna (Legs)", "Piernas (Legs)") for l in "AB"}
)


class RoutineGenerator:
    def __init__(self, session: Session, user_id: str):
        self.session = session
        self.user_id = user_id

    def generate_plan(self):
        profile = self.session.query(UserProfile).filter_by(user_id=self.user_id).first()
        if not profile:
            raise ValueError("Guarda primero tu perfil para generar rutinas.")

        days = profile.training_days or 3
        goal = profile.goal or "mantenimiento"
        
        # Determine sets and reps based on goal
        if goal == "ganar_musculo":
            target_sets, reps_range = 4, (8, 12)
        elif goal == "perder_grasa":
            target_sets, reps_range = 3, (10, 15)
        else:
            target_sets, reps_range = 3, (8, 12)

        # Ejercicios visibles para el usuario (catálogo común + propios), por grupo
        from app.services.catalog import visible_exercises
        by_group: dict[str, list] = {}
        for ex in visible_exercises(self.session, self.user_id).all():
            by_group.setdefault(ex.muscle_group, []).append(ex)

        pecho = by_group.get("Pecho", [])
        espalda = by_group.get("Espalda", [])
        piernas = by_group.get("Piernas", [])
        hombros = by_group.get("Hombros", [])
        brazos = by_group.get("Bíceps", []) + by_group.get("Tríceps", []) + by_group.get("Brazos", [])
        core = by_group.get("Core", [])

        if not (pecho and espalda and piernas):
            raise ValueError("No hay ejercicios suficientes en el catálogo para generar rutinas.")

        def pick(*groups):
            """Un ejercicio aleatorio de cada grupo, sin repetir y saltando grupos vacíos."""
            chosen = []
            for group in groups:
                options = [e for e in group if e not in chosen]
                if options:
                    chosen.append(random.choice(options))
            return chosen

        full_body = lambda: pick(piernas, pecho, espalda, hombros, brazos, core)
        upper = lambda: pick(pecho, espalda, hombros, brazos, pecho, espalda)
        lower = lambda: pick(piernas, piernas, piernas, core)
        push = lambda: pick(pecho, pecho, hombros, brazos)
        pull = lambda: pick(espalda, espalda, brazos, core)
        legs = lambda: pick(piernas, piernas, piernas, core)

        days = max(1, min(int(days), 6))
        if days <= 3:
            routines_to_create = [{"name": f"Full Body - Día {i}", "exercises": full_body()} for i in range(1, days + 1)]
        elif days == 4:
            routines_to_create = [
                {"name": "Torso A", "exercises": upper()},
                {"name": "Pierna A", "exercises": lower()},
                {"name": "Torso B", "exercises": upper()},
                {"name": "Pierna B", "exercises": lower()},
            ]
        elif days == 5:
            routines_to_create = [
                {"name": "Empuje (Push)", "exercises": push()},
                {"name": "Tracción (Pull)", "exercises": pull()},
                {"name": "Pierna (Legs)", "exercises": legs()},
                {"name": "Torso (Upper)", "exercises": upper()},
                {"name": "Pierna (Lower)", "exercises": lower()},
            ]
        else:
            routines_to_create = []
            for letter in ("A", "B"):
                routines_to_create += [
                    {"name": f"Empuje (Push) {letter}", "exercises": push()},
                    {"name": f"Tracción (Pull) {letter}", "exercises": pull()},
                    {"name": f"Pierna (Legs) {letter}", "exercises": legs()},
                ]

        # Sustituir solo las rutinas generadas antes; las creadas a mano se conservan
        generated_names = {r["name"] for r in routines_to_create} | GENERATED_NAMES
        old_routines = self.session.query(Routine).filter_by(user_id=self.user_id).all()
        for r in old_routines:
            if r.name in generated_names:
                self.session.delete(r)
        self.session.flush()

        # Create routines and routine_exercises
        for r_data in routines_to_create:
            routine = Routine(user_id=self.user_id, name=r_data["name"])
            self.session.add(routine)
            self.session.flush()

            for idx, ex in enumerate(r_data["exercises"]):
                re = RoutineExercise(
                    routine_id=routine.id,
                    exercise_id=ex.id,
                    order_index=idx,
                    target_sets=target_sets,
                    target_reps_min=reps_range[0],
                    target_reps_max=reps_range[1],
                )
                self.session.add(re)

        self.session.commit()
        return {"status": "success", "message": f"Se han generado {len(routines_to_create)} rutinas según tu perfil."}
