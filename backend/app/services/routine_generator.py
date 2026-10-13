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

        # Fetch exercises by muscle group
        def get_ex(muscle: str):
            return self.session.query(Exercise).filter_by(muscle_group=muscle).all()

        pecho = get_ex("Pecho")
        espalda = get_ex("Espalda")
        piernas = get_ex("Piernas")
        hombros = get_ex("Hombros")
        brazos = get_ex("Brazos")
        core = get_ex("Core")

        if not (pecho and espalda and piernas):
            raise ValueError("Not enough exercises in database to generate routine.")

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
                        random.choice(piernas),
                        random.choice(pecho),
                        random.choice(espalda),
                        random.choice(hombros),
                        random.choice(brazos),
                        random.choice(core)
                    ]
                })
        elif days == 4:
            # Upper / Lower x2
            routines_to_create = [
                {"name": "Torso A", "exercises": [random.choice(pecho), random.choice(espalda), random.choice(hombros), random.choice(brazos)]},
                {"name": "Piernas A", "exercises": [random.choice(piernas), random.choice(piernas), random.choice(core)]},
                {"name": "Torso B", "exercises": [random.choice(pecho), random.choice(espalda), random.choice(hombros), random.choice(brazos)]},
                {"name": "Piernas B", "exercises": [random.choice(piernas), random.choice(piernas), random.choice(core)]},
            ]
        else: # 5 or 6 days
            # Push / Pull / Legs
            for i, letter in enumerate(["A", "B"] if days == 6 else ["A", "B"][:days-3]):
                routines_to_create.extend([
                    {"name": f"Empuje (Push) {letter}", "exercises": [random.choice(pecho), random.choice(pecho), random.choice(hombros), random.choice(brazos)]},
                    {"name": f"Tracción (Pull) {letter}", "exercises": [random.choice(espalda), random.choice(espalda), random.choice(brazos), random.choice(core)]},
                    {"name": f"Piernas (Legs) {letter}", "exercises": [random.choice(piernas), random.choice(piernas), random.choice(piernas), random.choice(core)]},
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
