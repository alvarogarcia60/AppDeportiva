"""Catálogo común de alimentos y ejercicios.

Es la única fuente de datos base de la app (antes había dos catálogos distintos y
contradictorios). `seed_catalog` es idempotente: se ejecuta al arrancar el backend,
añade lo que falte y corrige nombres de categorías y grupos musculares antiguos.

Alimentos: valores por 100 g **en crudo** (tablas estándar, aproximados).
"""
from sqlalchemy import inspect
from sqlalchemy.orm import Session

from app.models.models import Exercise, Food, FoodCategory

# --- Categorías ---------------------------------------------------------------

PROTEIN = "Proteínas"
CARBS = "Carbohidratos"
FATS = "Grasas"
DAIRY = "Lácteos"
FRUIT = "Frutas"
VEG = "Verduras"
SAUCES = "Salsas y condimentos"

CATEGORIES = {
    PROTEIN: "Carnes magras, huevos, claras, pescado, tofu, proteína en polvo",
    CARBS: "Arroz, pasta, patata, pan, avena, legumbres",
    FATS: "Aceite de oliva, frutos secos, cremas de frutos secos",
    DAIRY: "Lácteos y derivados",
    FRUIT: "Fruta fresca",
    VEG: "Verduras y hortalizas",
    SAUCES: "Salsas, condimentos y otros",
}

# Categorías de los catálogos antiguos -> categoría actual
LEGACY_CATEGORIES = {
    "Proteína Magra": PROTEIN,
    "Fuentes de Carbohidratos": CARBS,
    "Grasas Saludables": FATS,
    "Lácteos y Derivados": DAIRY,
    "Frutas y Verduras": FRUIT,
}

# Categoría -> macronutriente principal (para cuadrar cantidades al sustituir)
PRIMARY_MACRO = {PROTEIN: "protein", CARBS: "carbs", FATS: "fat"}


def _f(name, cat, kcal, p, c, g, unit="g"):
    return {"name": name, "category": cat, "calories_per_100g": kcal, "protein_per_100g": p,
            "carbs_per_100g": c, "fat_per_100g": g, "serving_unit": unit}


FOODS = [
    # Carbohidratos (en crudo)
    _f("Arroz blanco (crudo)", CARBS, 354, 7.0, 78.0, 0.6),
    _f("Arroz integral (crudo)", CARBS, 362, 7.5, 76.0, 2.7),
    _f("Pasta (cruda)", CARBS, 357, 12.5, 71.0, 1.5),
    _f("Pasta integral (cruda)", CARBS, 348, 13.0, 65.0, 2.5),
    _f("Patata (cruda)", CARBS, 77, 2.0, 17.0, 0.1),
    _f("Boniato (crudo)", CARBS, 86, 1.6, 20.0, 0.1),
    _f("Ñoquis de patata", CARBS, 150, 3.5, 32.0, 0.5),
    _f("Avena", CARBS, 389, 16.9, 66.0, 6.9),
    _f("Pan de cristal", CARBS, 225, 8.3, 43.2, 1.9),
    _f("Pan integral", CARBS, 247, 13.0, 41.0, 3.4),
    _f("Tortitas de arroz", CARBS, 387, 8.0, 81.0, 2.8),
    _f("Cuscús (crudo)", CARBS, 376, 12.8, 77.0, 0.6),
    _f("Quinoa (cruda)", CARBS, 368, 14.0, 64.0, 6.0),
    _f("Lentejas (crudas)", CARBS, 352, 24.0, 50.0, 1.1),
    _f("Garbanzos (crudos)", CARBS, 364, 19.0, 55.0, 6.0),
    # Proteínas (en crudo)
    _f("Pechuga de pollo", PROTEIN, 110, 23.0, 0.0, 1.5),
    _f("Pechuga de pavo", PROTEIN, 105, 24.0, 0.0, 1.0),
    _f("Carne picada de pollo magra", PROTEIN, 120, 21.0, 0.0, 4.0),
    _f("Ternera magra", PROTEIN, 120, 21.5, 0.0, 4.0),
    _f("Lomo de cerdo", PROTEIN, 143, 22.0, 0.0, 6.0),
    _f("Fiambre de pavo", PROTEIN, 100, 19.5, 1.5, 2.0),
    _f("Huevo", PROTEIN, 143, 12.6, 0.7, 9.5),
    _f("Claras de huevo", PROTEIN, 52, 11.0, 0.7, 0.2),
    _f("Tofu firme", PROTEIN, 120, 13.0, 2.0, 7.0),
    _f("Seitán", PROTEIN, 140, 25.0, 4.0, 2.0),
    _f("Proteína whey", PROTEIN, 380, 78.0, 6.0, 5.0),
    _f("Merluza", PROTEIN, 72, 16.0, 0.0, 0.8),
    _f("Salmón", PROTEIN, 208, 20.0, 0.0, 13.0),
    _f("Atún al natural", PROTEIN, 110, 25.0, 0.0, 1.0),
    # Lácteos
    _f("Queso cottage", DAIRY, 98, 11.0, 3.4, 4.3),
    _f("Queso fresco batido 0%", DAIRY, 46, 8.0, 3.5, 0.2),
    _f("Skyr natural", DAIRY, 63, 11.0, 4.0, 0.2),
    _f("Yogur natural", DAIRY, 61, 3.5, 4.7, 3.3),
    _f("Leche semidesnatada", DAIRY, 46, 3.2, 4.7, 1.6, "ml"),
    # Grasas
    _f("Aceite de oliva virgen extra", FATS, 884, 0.0, 0.0, 100.0, "ml"),
    _f("Nueces", FATS, 654, 15.0, 14.0, 65.0),
    _f("Almendras", FATS, 579, 21.0, 22.0, 50.0),
    _f("Cacahuetes", FATS, 567, 26.0, 16.0, 49.0),
    _f("Crema de cacahuete", FATS, 588, 25.0, 20.0, 50.0),
    _f("Aguacate", FATS, 160, 2.0, 8.5, 15.0),
    # Frutas
    _f("Plátano", FRUIT, 89, 1.1, 23.0, 0.3),
    _f("Manzana", FRUIT, 52, 0.3, 14.0, 0.2),
    _f("Naranja", FRUIT, 47, 0.9, 12.0, 0.1),
    _f("Fresas", FRUIT, 32, 0.7, 7.7, 0.3),
    _f("Arándanos", FRUIT, 57, 0.7, 14.0, 0.3),
    # Verduras
    _f("Brócoli", VEG, 34, 2.8, 7.0, 0.4),
    _f("Calabacín", VEG, 17, 1.2, 3.1, 0.3),
    _f("Judías verdes", VEG, 31, 1.8, 7.0, 0.2),
    _f("Espinacas", VEG, 23, 2.9, 3.6, 0.4),
    _f("Pimiento", VEG, 31, 1.0, 6.0, 0.3),
    _f("Ensalada variada", VEG, 15, 1.4, 2.9, 0.2),
    # Salsas
    _f("Salsa de tomate", SAUCES, 70, 1.5, 9.0, 3.0),
]

# --- Ejercicios ---------------------------------------------------------------

MUSCLE_GROUPS = ["Pecho", "Espalda", "Piernas", "Hombros", "Bíceps", "Tríceps", "Core"]


def _e(name, group, equipment, description=None):
    return {"name": name, "muscle_group": group, "equipment_type": equipment, "description": description}


EXERCISES = [
    _e("Press de banca plano", "Pecho", "Barra"),
    _e("Press inclinado con mancuernas", "Pecho", "Mancuernas"),
    _e("Press inclinado en máquina", "Pecho", "Máquina"),
    _e("Press horizontal en máquina", "Pecho", "Máquina"),
    _e("Pec-deck (contractora)", "Pecho", "Máquina"),
    _e("Cruce de poleas", "Pecho", "Poleas"),
    _e("Fondos en paralelas", "Pecho", "Peso corporal"),
    _e("Dominadas", "Espalda", "Peso corporal"),
    _e("Jalón al pecho", "Espalda", "Poleas"),
    _e("Jalón supino", "Espalda", "Poleas"),
    _e("Remo con barra", "Espalda", "Barra"),
    _e("Remo en máquina", "Espalda", "Máquina"),
    _e("Remo en polea baja", "Espalda", "Poleas"),
    _e("Pull-over en polea", "Espalda", "Poleas"),
    _e("Remo para espalda alta", "Espalda", "Máquina"),
    _e("Sentadilla", "Piernas", "Barra"),
    _e("Prensa de piernas", "Piernas", "Máquina"),
    _e("Sentadilla hack", "Piernas", "Máquina"),
    _e("Aductores en máquina", "Piernas", "Máquina"),
    _e("Abductores en máquina", "Piernas", "Máquina"),
    _e("Extensión de cuádriceps", "Piernas", "Máquina"),
    _e("Peso muerto rumano", "Piernas", "Barra"),
    _e("Curl femoral tumbado", "Piernas", "Máquina"),
    _e("Curl femoral sentado", "Piernas", "Máquina"),
    _e("Hip thrust", "Piernas", "Barra"),
    _e("Zancadas", "Piernas", "Mancuernas"),
    _e("Elevación de talones", "Piernas", "Máquina"),
    _e("Press militar", "Hombros", "Barra"),
    _e("Elevaciones laterales con mancuernas", "Hombros", "Mancuernas"),
    _e("Elevaciones laterales en polea", "Hombros", "Poleas"),
    _e("Pec-deck inverso", "Hombros", "Máquina"),
    _e("Face pull", "Hombros", "Poleas"),
    _e("Curl con barra", "Bíceps", "Barra"),
    _e("Curl martillo", "Bíceps", "Mancuernas"),
    _e("Curl predicador", "Bíceps", "Máquina"),
    _e("Curl inclinado con mancuernas", "Bíceps", "Mancuernas"),
    _e("Curl en polea", "Bíceps", "Poleas"),
    _e("Extensión de tríceps en polea", "Tríceps", "Poleas"),
    _e("Press francés", "Tríceps", "Barra"),
    _e("Press francés unilateral", "Tríceps", "Mancuernas"),
    _e("Extensión de tríceps unilateral en polea", "Tríceps", "Poleas"),
    _e("Crunch abdominal", "Core", "Peso corporal"),
    _e("Plancha", "Core", "Peso corporal"),
    _e("Elevación de piernas colgado", "Core", "Peso corporal"),
    _e("Rueda abdominal", "Core", "Peso corporal"),
]


def _legacy_muscle_group(exercise: Exercise) -> str | None:
    """Grupo actual para ejercicios de catálogos antiguos con 'Brazos'."""
    if exercise.muscle_group != "Brazos":
        return None
    name = exercise.name.lower()
    return "Bíceps" if "curl" in name else "Tríceps"


def _tables_exist(db: Session) -> bool:
    names = set(inspect(db.get_bind()).get_table_names())
    return {"foods", "food_categories", "exercises"} <= names


def seed_catalog(db: Session) -> None:
    if not _tables_exist(db):
        return

    # 1. Categorías actuales
    categories = {c.name: c for c in db.query(FoodCategory).all()}
    for name, desc in CATEGORIES.items():
        if name not in categories:
            categories[name] = FoodCategory(name=name, description=desc)
            db.add(categories[name])
    db.flush()

    # 2. Fusionar categorías antiguas en las actuales
    for legacy, current in LEGACY_CATEGORIES.items():
        old = categories.get(legacy)
        if old is None:
            continue
        new = categories[current]
        db.query(Food).filter(Food.category_id == old.id).update({Food.category_id: new.id})
        # Las plantillas antiguas que apuntaban a la categoría vieja pasan a la nueva
        from app.models.models import MealSlot
        for col in (MealSlot.protein_category_id, MealSlot.carbs_category_id, MealSlot.fat_category_id):
            db.query(MealSlot).filter(col == old.id).update({col: new.id})
        db.delete(old)
    # "Verduras" ya es una categoría actual; la de seed.py se reutiliza tal cual
    db.flush()

    # 3. Alimentos del catálogo común (comparando nombres sin mayúsculas)
    existing_foods = {f.name.lower() for f in db.query(Food).filter(Food.owner_id.is_(None)).all()}
    for food in FOODS:
        if food["name"].lower() in existing_foods:
            continue
        data = {k: v for k, v in food.items() if k != "category"}
        db.add(Food(category_id=categories[food["category"]].id, owner_id=None, **data))

    # 4. Ejercicios del catálogo común
    exercises = db.query(Exercise).filter(Exercise.owner_id.is_(None)).all()
    for ex in exercises:
        new_group = _legacy_muscle_group(ex)
        if new_group:
            ex.muscle_group = new_group
    existing_ex = {e.name.lower() for e in exercises}
    for ex in EXERCISES:
        if ex["name"].lower() not in existing_ex:
            db.add(Exercise(owner_id=None, **ex))

    db.commit()


# --- Visibilidad ----------------------------------------------------------------

def visible_foods(db: Session, user_id: str):
    """Alimentos que un usuario puede ver: catálogo común + los suyos."""
    return db.query(Food).filter((Food.owner_id.is_(None)) | (Food.owner_id == user_id))


def visible_exercises(db: Session, user_id: str):
    """Ejercicios que un usuario puede ver: catálogo común + los suyos."""
    return db.query(Exercise).filter((Exercise.owner_id.is_(None)) | (Exercise.owner_id == user_id))
