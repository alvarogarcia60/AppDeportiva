import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.database import SessionLocal
from app.models.models import Exercise

def seed_exercises():
    db = SessionLocal()
    try:
        # Check if we already have exercises
        if db.query(Exercise).count() > 0:
            print("Exercises already seeded.")
            return

        exercises = [
            # Pecho
            {"name": "Press de Banca Plano", "muscle_group": "Pecho", "equipment_type": "Barra"},
            {"name": "Press de Banca Inclinado", "muscle_group": "Pecho", "equipment_type": "Mancuernas"},
            {"name": "Aperturas con Mancuernas", "muscle_group": "Pecho", "equipment_type": "Mancuernas"},
            {"name": "Cruce de Poleas", "muscle_group": "Pecho", "equipment_type": "Poleas"},
            {"name": "Fondos en Paralelas", "muscle_group": "Pecho", "equipment_type": "Peso Corporal"},
            
            # Espalda
            {"name": "Dominadas", "muscle_group": "Espalda", "equipment_type": "Peso Corporal"},
            {"name": "Jalón al Pecho", "muscle_group": "Espalda", "equipment_type": "Poleas"},
            {"name": "Remo con Barra", "muscle_group": "Espalda", "equipment_type": "Barra"},
            {"name": "Remo en Polea Baja", "muscle_group": "Espalda", "equipment_type": "Poleas"},
            {"name": "Pullover en Polea", "muscle_group": "Espalda", "equipment_type": "Poleas"},
            
            # Piernas
            {"name": "Sentadilla Libre", "muscle_group": "Piernas", "equipment_type": "Barra"},
            {"name": "Prensa de Piernas", "muscle_group": "Piernas", "equipment_type": "Máquina"},
            {"name": "Extensiones de Cuádriceps", "muscle_group": "Piernas", "equipment_type": "Máquina"},
            {"name": "Peso Muerto Rumano", "muscle_group": "Piernas", "equipment_type": "Barra"},
            {"name": "Curl Femoral Tumbado", "muscle_group": "Piernas", "equipment_type": "Máquina"},
            {"name": "Elevación de Talones (Gemelos)", "muscle_group": "Piernas", "equipment_type": "Máquina"},
            
            # Hombros
            {"name": "Press Militar", "muscle_group": "Hombros", "equipment_type": "Barra"},
            {"name": "Elevaciones Laterales", "muscle_group": "Hombros", "equipment_type": "Mancuernas"},
            {"name": "Pájaros (Deltoides Posterior)", "muscle_group": "Hombros", "equipment_type": "Mancuernas"},
            {"name": "Face Pull", "muscle_group": "Hombros", "equipment_type": "Poleas"},
            
            # Brazos (Bíceps y Tríceps)
            {"name": "Curl de Bíceps con Barra", "muscle_group": "Brazos", "equipment_type": "Barra"},
            {"name": "Curl Martillo", "muscle_group": "Brazos", "equipment_type": "Mancuernas"},
            {"name": "Extensión de Tríceps en Polea", "muscle_group": "Brazos", "equipment_type": "Poleas"},
            {"name": "Press Francés", "muscle_group": "Brazos", "equipment_type": "Barra"},
            
            # Core
            {"name": "Crunch Abdominal", "muscle_group": "Core", "equipment_type": "Peso Corporal"},
            {"name": "Plancha (Plank)", "muscle_group": "Core", "equipment_type": "Peso Corporal"},
            {"name": "Elevación de Piernas Colgado", "muscle_group": "Core", "equipment_type": "Peso Corporal"}
        ]

        for ex in exercises:
            db_ex = Exercise(**ex)
            db.add(db_ex)

        db.commit()
        print(f"Successfully seeded {len(exercises)} exercises.")

    except Exception as e:
        print(f"Error seeding exercises: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_exercises()
