from pydantic import BaseModel
from typing import List, Optional
from datetime import date, time

# Categorías de Alimentos
class FoodCategoryBase(BaseModel):
    name: str
    description: Optional[str] = None

class FoodCategoryCreate(FoodCategoryBase):
    pass

class FoodCategoryResponse(FoodCategoryBase):
    id: str

    class Config:
        from_attributes = True

# Alimentos
class FoodBase(BaseModel):
    category_id: Optional[str] = None
    name: str
    calories_per_100g: float
    protein_per_100g: float
    carbs_per_100g: float
    fat_per_100g: float
    serving_unit: str = "g"
    allergens: Optional[str] = None
    meal_type: Optional[str] = None

class FoodCreate(FoodBase):
    pass

class FoodResponse(FoodBase):
    id: str
    category: Optional[FoodCategoryResponse] = None

    class Config:
        from_attributes = True

# Items de Comida (Plato real)
class MealItemBase(BaseModel):
    food_id: str
    quantity: float  # g o unidades

class MealItemCreate(MealItemBase):
    pass

class MealItemResponse(BaseModel):
    id: str
    quantity: float
    calculated_calories: float
    calculated_protein: float
    calculated_carbs: float
    calculated_fat: float
    food: FoodResponse

    class Config:
        from_attributes = True

# Comidas (Desayuno, Almuerzo, etc.)
class MealBase(BaseModel):
    name: str
    time: Optional[time] = None

class MealCreate(MealBase):
    meal_items: List[MealItemCreate] = []

class MealResponse(MealBase):
    id: str
    meal_items: List[MealItemResponse]

    class Config:
        from_attributes = True

# Registro Diario de Nutrición
class DailyLogBase(BaseModel):
    date: date
    water_intake_ml: float = 0.0

class DailyLogCreate(DailyLogBase):
    pass

class DailyLogResponse(DailyLogBase):
    id: str
    meals: List[MealResponse]

    class Config:
        from_attributes = True

# Metas Nutricionales
class DailyMacroTargetBase(BaseModel):
    calories: float
    protein: float
    carbs: float
    fat: float
    start_date: date

class DailyMacroTargetCreate(DailyMacroTargetBase):
    pass

class DailyMacroTargetResponse(DailyMacroTargetBase):
    id: str

    class Config:
        from_attributes = True

# Sustitución de Alimentos (Smart Diet Rotation)
class FoodSwapRequest(BaseModel):
    original_food_id: str
    original_quantity: float
    target_food_id: str
    match_nutrient: str = "carbs"  # carbs, protein, fat, calories

class FoodSwapResponse(BaseModel):
    target_food: FoodResponse
    target_quantity: float
    original_calories: float
    original_protein: float
    original_carbs: float
    original_fat: float
    new_calories: float
    new_protein: float
    new_carbs: float
    new_fat: float

# Meal Slots
class MealSlotBase(BaseModel):
    day_of_week: str
    meal_name: str
    protein_category_id: Optional[str] = None
    protein_pct: float = 0.0
    carbs_category_id: Optional[str] = None
    carbs_pct: float = 0.0
    fat_category_id: Optional[str] = None
    fat_pct: float = 0.0

class MealSlotCreate(MealSlotBase):
    pass

class MealSlotResponse(MealSlotBase):
    id: str
    protein_category: Optional[FoodCategoryResponse] = None
    carbs_category: Optional[FoodCategoryResponse] = None
    fat_category: Optional[FoodCategoryResponse] = None

    class Config:
        from_attributes = True

# Diet Templates
class DietTemplateBase(BaseModel):
    name: str

class DietTemplateCreate(DietTemplateBase):
    slots: List[MealSlotCreate] = []

class DietTemplateResponse(DietTemplateBase):
    id: str
    slots: List[MealSlotResponse]

    class Config:
        from_attributes = True
