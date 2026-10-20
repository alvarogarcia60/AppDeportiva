import random
from sqlalchemy.orm import Session
from app.models.models import UserProfile, Exercise, Routine, RoutineExercise

class RoutineGenerator:
    def __init__(self, session: Session, user_id: str):
        self.session = session
        self.user_id = user_id

    def generate_plan(self):
        profile = self.session.query(UserProfile).filter_by(user_id=self.user_id).first()
        if not profile:
            raise ValueError("UserProfile not found. Cannot generate routine.")

        days = profile.training_days or 3
        goal = profile.goal or "mantenimiento"
        
        # Determine sets and reps based on goal
        if goal == "ganar_musculo":
            target_sets, target_reps = 4, 10
        elif goal == "perder_grasa":
            target_sets, target_reps = 3, 12
        else:
            target_sets, target_reps = 3, 10

        all_exercises = self.session.query(Exercise).all()
        if not all_exercises:
            raise ValueError("No hay ejercicios disponibles en la base de datos para generar la rutina.")

        # Fetch exercises by muscle group (flexible matching)
        def get_ex(muscle_names: list[str]) -> list[Exercise]:
            matched = []
            for name in muscle_names:
                found = self.session.query(Exercise).filter(Exercise.muscle_group.ilike(f"%{name}%")).all()
                matched.extend(found)
            # Quitar duplicados
            seen = set()
            unique = []
            for ex in matched:
                if ex.id not in seen:
                    seen.add(ex.id)
                    unique.append(ex)
            return unique

        pecho = get_ex(["Pecho"]) or all_exercises
        espalda = get_ex(["Espalda"]) or all_exercises
        piernas = get_ex(["Piernas", "Pierna", "Cuádriceps", "Femoral"]) or all_exercises
        hombros = get_ex(["Hombros", "Hombro", "Deltoides"]) or all_exercises
        brazos = get_ex(["Brazos", "Brazo", "Bíceps", "Tríceps", "Biceps", "Triceps"]) or all_exercises
        core = get_ex(["Core", "Abdomen", "Abdominal", "Abdominales", "Plancha"]) or all_exercises

        def pick(lst: list[Exercise]) -> Exercise:
            return random.choice(lst if lst else all_exercises)

        # Clear old routines
        old_routines = self.session.query(Routine).filter_by(user_id=self.user_id).all()
        for r in old_routines:
            self.session.delete(r)
        self.session.flush()

        routines_to_create = []

        if days == 3:
            # Full Body x3
            for i in range(1, 4):
                routines_to_create.append({
                    "name": f"Full Body - Día {i}",
                    "exercises": [
                        pick(piernas),
                        pick(pecho),
                        pick(espalda),
                        pick(hombros),
                        pick(brazos),
                        pick(core)
                    ]
                })
        elif days == 4:
            # Upper / Lower x2
            routines_to_create = [
                {"name": "Torso A", "exercises": [pick(pecho), pick(espalda), pick(hombros), pick(brazos)]},
                {"name": "Piernas A", "exercises": [pick(piernas), pick(piernas), pick(core)]},
                {"name": "Torso B", "exercises": [pick(pecho), pick(espalda), pick(hombros), pick(brazos)]},
                {"name": "Piernas B", "exercises": [pick(piernas), pick(piernas), pick(core)]},
            ]
        else: # 5 or 6 days
            # Push / Pull / Legs
            for i, letter in enumerate(["A", "B"] if days == 6 else ["A", "B"][:days-3]):
                routines_to_create.extend([
                    {"name": f"Empuje (Push) {letter}", "exercises": [pick(pecho), pick(pecho), pick(hombros), pick(brazos)]},
                    {"name": f"Tracción (Pull) {letter}", "exercises": [pick(espalda), pick(espalda), pick(brazos), pick(core)]},
                    {"name": f"Piernas (Legs) {letter}", "exercises": [pick(piernas), pick(piernas), pick(piernas), pick(core)]},
                ])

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
                    target_reps=target_reps
                )
                self.session.add(re)

        self.session.commit()
        return {"status": "success", "message": f"{len(routines_to_create)} routines generated based on profile."}
