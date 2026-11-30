import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Integer, ForeignKey, DateTime, Date, Time, Boolean
from sqlalchemy.orm import relationship
from app.core.database import Base

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relaciones
    profile = relationship("UserProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    body_stats = relationship("BodyStat", back_populates="user", cascade="all, delete-orphan")
    routines = relationship("Routine", back_populates="user", cascade="all, delete-orphan")
    workout_sessions = relationship("WorkoutSession", back_populates="user", cascade="all, delete-orphan")
    daily_logs = relationship("DailyLog", back_populates="user", cascade="all, delete-orphan")
    macro_targets = relationship("DailyMacroTarget", back_populates="user", cascade="all, delete-orphan")
    diet_templates = relationship("DietTemplate", back_populates="user", cascade="all, delete-orphan")


class UserProfile(Base):
    __tablename__ = "user_profiles"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    gender = Column(String(10), nullable=True)  # M / F
    age = Column(Integer, nullable=True)
    height = Column(Float, nullable=True)  # in cm
    activity_level = Column(String(50), nullable=True) # sedentario, ligero, moderado, activo, muy_activo
    goal = Column(String(50), nullable=True) # perder_grasa, mantenimiento, ganar_musculo
    diet_preference = Column(String(50), nullable=True) # estandar, keto, low_carb, alta_proteina
    training_days = Column(Integer, nullable=True, default=3)
    
    # Relación inversa
    user = relationship("User", back_populates="profile")



class BodyStat(Base):
    __tablename__ = "body_stats"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    weight = Column(Float, nullable=False)  # en kg
    body_fat_percentage = Column(Float, nullable=True)  # % de grasa
    recorded_at = Column(Date, nullable=False)
    
    # Relación inversa
    user = relationship("User", back_populates="body_stats")


class DailyMacroTarget(Base):
    __tablename__ = "daily_macro_targets"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    calories = Column(Float, nullable=False)
    protein = Column(Float, nullable=False)
    carbs = Column(Float, nullable=False)
    fat = Column(Float, nullable=False)
    start_date = Column(Date, nullable=False)
    
    # Relación inversa
    user = relationship("User", back_populates="macro_targets")


class Exercise(Base):
    __tablename__ = "exercises"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    # owner_id NULL = catálogo común; si no, ejercicio propio de ese usuario
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(255), index=True, nullable=False)
    muscle_group = Column(String(100), nullable=False)  # ej. Pecho, Espalda, Piernas
    equipment_type = Column(String(100), nullable=False)  # ej. Poleas, Peso Libre, Máquina
    description = Column(String(1000), nullable=True)
    
    # Relaciones
    routine_exercises = relationship("RoutineExercise", back_populates="exercise", cascade="all, delete-orphan")
    workout_sets = relationship("WorkoutSet", back_populates="exercise")


class Routine(Base):
    __tablename__ = "routines"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)  # ej. Push Day
    description = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relaciones
    user = relationship("User", back_populates="routines")
    routine_exercises = relationship("RoutineExercise", back_populates="routine", cascade="all, delete-orphan", order_by="RoutineExercise.order_index")
    workout_sessions = relationship("WorkoutSession", back_populates="routine")


class RoutineExercise(Base):
    __tablename__ = "routine_exercises"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    routine_id = Column(String(36), ForeignKey("routines.id", ondelete="CASCADE"), nullable=False)
    exercise_id = Column(String(36), ForeignKey("exercises.id", ondelete="CASCADE"), nullable=False)
    order_index = Column(Integer, nullable=False)
    target_sets = Column(Integer, nullable=False, default=3)
    # Rango de repeticiones objetivo (doble progresión): p. ej. 8-12. Si min == max, reps fijas.
    target_reps_min = Column(Integer, nullable=False, default=8)
    target_reps_max = Column(Integer, nullable=False, default=12)
    # Cuánto subir cuando se alcanza el techo del rango (kg). NULL = según el equipamiento.
    weight_increment = Column(Float, nullable=True)
    notes = Column(String(1000), nullable=True)  # notas fijas del ejercicio en esta rutina
    
    # Relaciones
    routine = relationship("Routine", back_populates="routine_exercises")
    exercise = relationship("Exercise", back_populates="routine_exercises")


class WorkoutSession(Base):
    __tablename__ = "workout_sessions"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    routine_id = Column(String(36), ForeignKey("routines.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(255), nullable=False)  # ej. Entrenamiento Empuje
    date = Column(DateTime, nullable=False, default=lambda: datetime.now(timezone.utc))
    # True cuando no se sabe la fecha real (p. ej. marcas importadas): `date` es aproximada
    # y solo sirve para ordenar.
    date_is_estimated = Column(Boolean, nullable=False, default=False)
    notes = Column(String(2000), nullable=True)
    # Origen de la sesión cuando no se registró en la app (p. ej. "import:marcas")
    source = Column(String(100), nullable=True)

    # Relaciones
    user = relationship("User", back_populates="workout_sessions")
    routine = relationship("Routine", back_populates="workout_sessions")
    workout_sets = relationship(
        "WorkoutSet", back_populates="workout_session", cascade="all, delete-orphan",
        order_by="WorkoutSet.position",
    )
    exercise_notes = relationship("WorkoutExerciseNote", back_populates="workout_session", cascade="all, delete-orphan")


class WorkoutSet(Base):
    __tablename__ = "workout_sets"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    workout_session_id = Column(String(36), ForeignKey("workout_sessions.id", ondelete="CASCADE"), nullable=False)
    exercise_id = Column(String(36), ForeignKey("exercises.id"), nullable=False)
    set_number = Column(Integer, nullable=False)
    position = Column(Integer, nullable=False, default=0)  # orden de registro dentro de la sesión
    # 0 = serie principal; 1, 2... = bajadas de un dropset de esa misma serie
    drop_index = Column(Integer, nullable=False, default=0)
    weight = Column(Float, nullable=False)  # en kg (por lado si per_side)
    per_side = Column(Boolean, nullable=False, default=False)  # "20 por lado"
    reps = Column(Float, nullable=True)  # admite medias repes (7.5); NULL = no se anotó
    rpe = Column(Float, nullable=True)  # RPE (1-10)
    to_failure = Column(Boolean, nullable=False, default=False)
    is_completed = Column(Boolean, default=True)

    # Relaciones
    workout_session = relationship("WorkoutSession", back_populates="workout_sets")
    exercise = relationship("Exercise", back_populates="workout_sets")


class WorkoutExerciseNote(Base):
    """Nota de un ejercicio concreto en una sesión ("Última muy dura")."""
    __tablename__ = "workout_exercise_notes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    workout_session_id = Column(String(36), ForeignKey("workout_sessions.id", ondelete="CASCADE"), nullable=False, index=True)
    exercise_id = Column(String(36), ForeignKey("exercises.id", ondelete="CASCADE"), nullable=False)
    note = Column(String(1000), nullable=False)

    workout_session = relationship("WorkoutSession", back_populates="exercise_notes")
    exercise = relationship("Exercise")


class DailyLog(Base):
    __tablename__ = "daily_logs"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    date = Column(Date, nullable=False)
    water_intake_ml = Column(Float, default=0.0)
    
    # Relaciones
    user = relationship("User", back_populates="daily_logs")
    meals = relationship("Meal", back_populates="daily_log", cascade="all, delete-orphan")


class Meal(Base):
    __tablename__ = "meals"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    daily_log_id = Column(String(36), ForeignKey("daily_logs.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)  # ej. Desayuno, Almuerzo
    time = Column(Time, nullable=True)
    
    # Relaciones
    daily_log = relationship("DailyLog", back_populates="meals")
    meal_items = relationship("MealItem", back_populates="meal", cascade="all, delete-orphan")


class FoodCategory(Base):
    __tablename__ = "food_categories"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(255), unique=True, index=True, nullable=False)  # ej. Carbohidratos, Grasas, Proteínas
    description = Column(String(500), nullable=True)
    
    # Relaciones
    foods = relationship("Food", back_populates="category")


class Food(Base):
    __tablename__ = "foods"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    category_id = Column(String(36), ForeignKey("food_categories.id", ondelete="SET NULL"), nullable=True)
    # owner_id NULL = catálogo común; si no, alimento propio de ese usuario
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(255), index=True, nullable=False)
    calories_per_100g = Column(Float, nullable=False)
    protein_per_100g = Column(Float, nullable=False)
    carbs_per_100g = Column(Float, nullable=False)
    fat_per_100g = Column(Float, nullable=False)
    serving_unit = Column(String(50), default="g")  # g, ml, unidad
    
    # Relaciones
    category = relationship("FoodCategory", back_populates="foods")
    meal_items = relationship("MealItem", back_populates="food")


class MealItem(Base):
    __tablename__ = "meal_items"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    meal_id = Column(String(36), ForeignKey("meals.id", ondelete="CASCADE"), nullable=False)
    food_id = Column(String(36), ForeignKey("foods.id"), nullable=False)
    quantity = Column(Float, nullable=False)  # gramos o unidades
    
    # Valores calculados congelados
    calculated_calories = Column(Float, nullable=False)
    calculated_protein = Column(Float, nullable=False)
    calculated_carbs = Column(Float, nullable=False)
    calculated_fat = Column(Float, nullable=False)
    
    # Relaciones
    meal = relationship("Meal", back_populates="meal_items")
    food = relationship("Food", back_populates="meal_items")


class DietTemplate(Base):
    __tablename__ = "diet_templates"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    
    # Relaciones
    user = relationship("User", back_populates="diet_templates")
    slots = relationship("MealSlot", back_populates="diet_template", cascade="all, delete-orphan")


class MealSlot(Base):
    __tablename__ = "meal_slots"
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    diet_template_id = Column(String(36), ForeignKey("diet_templates.id", ondelete="CASCADE"), nullable=False)
    day_of_week = Column(String(50), nullable=False)  # "Lunes", "Martes", "Miércoles", "Jueves", "Viernes"
    meal_name = Column(String(255), nullable=False)  # ej. "Comida 1 (Pre-entreno)"
    
    # Categoría e % de proteína magra a cubrir
    protein_category_id = Column(String(36), ForeignKey("food_categories.id", ondelete="SET NULL"), nullable=True)
    protein_pct = Column(Float, default=0.0)  # porcentaje de proteína diaria a cubrir (e.g. 0.40)
    
    # Categoría e % de carbohidratos a cubrir
    carbs_category_id = Column(String(36), ForeignKey("food_categories.id", ondelete="SET NULL"), nullable=True)
    carbs_pct = Column(Float, default=0.0)  # porcentaje de carbohidratos a cubrir (e.g. 0.50)
    
    # Categoría e % de grasas a cubrir
    fat_category_id = Column(String(36), ForeignKey("food_categories.id", ondelete="SET NULL"), nullable=True)
    fat_pct = Column(Float, default=0.0)  # porcentaje de grasas a cubrir (e.g. 0.10)
    
    # Relaciones
    diet_template = relationship("DietTemplate", back_populates="slots")
    protein_category = relationship("FoodCategory", foreign_keys=[protein_category_id])
    carbs_category = relationship("FoodCategory", foreign_keys=[carbs_category_id])
    fat_category = relationship("FoodCategory", foreign_keys=[fat_category_id])

