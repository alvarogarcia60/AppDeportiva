import os
import sys

from app.core.database import SessionLocal, engine
from app.models.models import FoodCategory, Food

def seed_data():
    with SessionLocal() as session:
        # Create categories
        categories = {
            "Carbohidratos": "Principal fuente de energía",
            "Proteínas": "Construcción y reparación de tejidos",
            "Grasas": "Energía y hormonas",
            "Verduras": "Micronutrientes y fibra"
        }
        
        category_objs = {}
        for name, desc in categories.items():
            cat = session.query(FoodCategory).filter_by(name=name).first()
            if not cat:
                cat = FoodCategory(name=name, description=desc)
                session.add(cat)
                session.flush()
            category_objs[name] = cat
            
        # Foods data
        foods_data = [
            # Carbohidratos (10+)
            {"name": "Avena", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 389, "protein_per_100g": 16.9, "carbs_per_100g": 66.3, "fat_per_100g": 6.9},
            {"name": "Arroz blanco", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 130, "protein_per_100g": 2.7, "carbs_per_100g": 28.0, "fat_per_100g": 0.3},
            {"name": "Boniato", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 86, "protein_per_100g": 1.6, "carbs_per_100g": 20.1, "fat_per_100g": 0.1},
            {"name": "Pasta", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 131, "protein_per_100g": 5.0, "carbs_per_100g": 25.0, "fat_per_100g": 1.1},
            {"name": "Patata", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 77, "protein_per_100g": 2.0, "carbs_per_100g": 17.5, "fat_per_100g": 0.1},
            {"name": "Gnocchis", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 160, "protein_per_100g": 4.0, "carbs_per_100g": 33.0, "fat_per_100g": 0.5},
            {"name": "Pan integral", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 247, "protein_per_100g": 13.0, "carbs_per_100g": 41.0, "fat_per_100g": 3.4},
            {"name": "Quinoa", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 120, "protein_per_100g": 4.4, "carbs_per_100g": 21.3, "fat_per_100g": 1.9},
            {"name": "Cuscús", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 112, "protein_per_100g": 3.8, "carbs_per_100g": 23.0, "fat_per_100g": 0.2},
            {"name": "Lentejas", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 116, "protein_per_100g": 9.0, "carbs_per_100g": 20.0, "fat_per_100g": 0.4},
            {"name": "Garbanzos", "category_id": category_objs["Carbohidratos"].id, "calories_per_100g": 164, "protein_per_100g": 8.9, "carbs_per_100g": 27.4, "fat_per_100g": 2.6},
            
            # Proteínas (10+)
            {"name": "Pollo", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 165, "protein_per_100g": 31.0, "carbs_per_100g": 0.0, "fat_per_100g": 3.6},
            {"name": "Cerdo magro", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 143, "protein_per_100g": 26.0, "carbs_per_100g": 0.0, "fat_per_100g": 3.5},
            {"name": "Queso cottage", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 98, "protein_per_100g": 11.0, "carbs_per_100g": 3.4, "fat_per_100g": 4.3},
            {"name": "Huevos", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 155, "protein_per_100g": 13.0, "carbs_per_100g": 1.1, "fat_per_100g": 11.0},
            {"name": "Merluza", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 72, "protein_per_100g": 16.0, "carbs_per_100g": 0.0, "fat_per_100g": 0.8},
            {"name": "Pavo", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 104, "protein_per_100g": 24.0, "carbs_per_100g": 0.0, "fat_per_100g": 1.0},
            {"name": "Ternera magra", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 250, "protein_per_100g": 26.0, "carbs_per_100g": 0.0, "fat_per_100g": 15.0},
            {"name": "Atún", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 132, "protein_per_100g": 28.0, "carbs_per_100g": 0.0, "fat_per_100g": 1.0},
            {"name": "Claras de huevo", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 52, "protein_per_100g": 11.0, "carbs_per_100g": 0.7, "fat_per_100g": 0.2},
            {"name": "Salmón", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 208, "protein_per_100g": 20.0, "carbs_per_100g": 0.0, "fat_per_100g": 13.0},
            {"name": "Tofu", "category_id": category_objs["Proteínas"].id, "calories_per_100g": 144, "protein_per_100g": 16.0, "carbs_per_100g": 2.8, "fat_per_100g": 8.7},
            
            # Grasas (5+)
            {"name": "Cacahuetes", "category_id": category_objs["Grasas"].id, "calories_per_100g": 567, "protein_per_100g": 26.0, "carbs_per_100g": 16.0, "fat_per_100g": 49.0},
            {"name": "AOVE", "category_id": category_objs["Grasas"].id, "calories_per_100g": 884, "protein_per_100g": 0.0, "carbs_per_100g": 0.0, "fat_per_100g": 100.0},
            {"name": "Aguacate", "category_id": category_objs["Grasas"].id, "calories_per_100g": 160, "protein_per_100g": 2.0, "carbs_per_100g": 8.5, "fat_per_100g": 15.0},
            {"name": "Nueces", "category_id": category_objs["Grasas"].id, "calories_per_100g": 654, "protein_per_100g": 15.0, "carbs_per_100g": 14.0, "fat_per_100g": 65.0},
            {"name": "Almendras", "category_id": category_objs["Grasas"].id, "calories_per_100g": 579, "protein_per_100g": 21.0, "carbs_per_100g": 22.0, "fat_per_100g": 50.0},
            {"name": "Mantequilla de cacahuete", "category_id": category_objs["Grasas"].id, "calories_per_100g": 588, "protein_per_100g": 25.0, "carbs_per_100g": 20.0, "fat_per_100g": 50.0}
        ]
        
        for f in foods_data:
            existing = session.query(Food).filter_by(name=f["name"]).first()
            if not existing:
                food = Food(**f)
                session.add(food)
            
        session.commit()
        print("Seed data inserted successfully!")

if __name__ == "__main__":
    seed_data()
