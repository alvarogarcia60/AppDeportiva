from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import date
from app.core.database import get_db
from app.models.models import User, FoodCategory, Food, DailyLog, Meal, MealItem, DailyMacroTarget
from app.schemas.nutrition import (
    FoodCategoryResponse, FoodCategoryCreate,
    FoodResponse, FoodCreate,
    DailyLogResponse, DailyLogCreate,
    MealResponse, MealCreate,
    MealItemResponse, MealItemCreate,
    DailyMacroTargetResponse, DailyMacroTargetCreate,
    FoodSwapRequest, FoodSwapResponse
)
from app.api.deps import get_current_user

router = APIRouter(prefix="/nutrition", tags=["nutrition"])

# --- SEEDING POR DEFECTO ---

DEFAULT_CATEGORIES = [
    {"name": "Fuentes de Carbohidratos", "description": "Arroz, pasta, patatas, avena, pan, etc."},
    {"name": "Proteína Magra", "description": "Pollo, pavo, ternera magra, pescados blancos, claras, etc."},
    {"name": "Grasas Saludables", "description": "Aceite de oliva, aguacate, frutos secos, yema, etc."},
    {"name": "Lácteos y Derivados", "description": "Leche, yogur, queso, huevos enteros, etc."},
    {"name": "Frutas y Verduras", "description": "Manzanas, plátanos, brócoli, espinacas, etc."}
]

DEFAULT_FOODS = [
    {"name": "Arroz Blanco (Cocido)", "category_name": "Fuentes de Carbohidratos", "calories_per_100g": 130.0, "protein_per_100g": 2.7, "carbs_per_100g": 28.0, "fat_per_100g": 0.3},
    {"name": "Patata Cocida", "category_name": "Fuentes de Carbohidratos", "calories_per_100g": 87.0, "protein_per_100g": 1.9, "carbs_per_100g": 20.0, "fat_per_100g": 0.1},
    {"name": "Avena (Cruda)", "category_name": "Fuentes de Carbohidratos", "calories_per_100g": 389.0, "protein_per_100g": 16.9, "carbs_per_100g": 66.0, "fat_per_100g": 6.9},
    {"name": "Pechuga de Pollo (Cocida)", "category_name": "Proteína Magra", "calories_per_100g": 165.0, "protein_per_100g": 31.0, "carbs_per_100g": 0.0, "fat_per_100g": 3.6},
    {"name": "Lomo de Ternera", "category_name": "Proteína Magra", "calories_per_100g": 250.0, "protein_per_100g": 26.0, "carbs_per_100g": 0.0, "fat_per_100g": 15.0},
    {"name": "Salmón (Cocido)", "category_name": "Proteína Magra", "calories_per_100g": 208.0, "protein_per_100g": 20.0, "carbs_per_100g": 0.0, "fat_per_100g": 13.0},
    {"name": "Aceite de Oliva", "category_name": "Grasas Saludables", "calories_per_100g": 884.0, "protein_per_100g": 0.0, "carbs_per_100g": 0.0, "fat_per_100g": 100.0},
    {"name": "Aguacate", "category_name": "Grasas Saludables", "calories_per_100g": 160.0, "protein_per_100g": 2.0, "carbs_per_100g": 9.0, "fat_per_100g": 15.0},
    {"name": "Huevo Entero (Cocido)", "category_name": "Lácteos y Derivados", "calories_per_100g": 155.0, "protein_per_100g": 13.0, "carbs_per_100g": 1.1, "fat_per_100g": 11.0},
    {"name": "Plátano", "category_name": "Frutas y Verduras", "calories_per_100g": 89.0, "protein_per_100g": 1.1, "carbs_per_100g": 23.0, "fat_per_100g": 0.3},
    {"name": "Manzana", "category_name": "Frutas y Verduras", "calories_per_100g": 52.0, "protein_per_100g": 0.3, "carbs_per_100g": 14.0, "fat_per_100g": 0.2}
]

def seed_nutrition_if_empty(db: Session):
    if db.query(FoodCategory).count() == 0:
        # Agregar categorías
        category_map = {}
        for cat in DEFAULT_CATEGORIES:
            db_cat = FoodCategory(**cat)
            db.add(db_cat)
            db.commit()
            db.refresh(db_cat)
            category_map[db_cat.name] = db_cat.id
        
        # Agregar alimentos
        for f in DEFAULT_FOODS:
            cat_id = category_map.get(f["category_name"])
            db_food = Food(
                category_id=cat_id,
                name=f["name"],
                calories_per_100g=f["calories_per_100g"],
                protein_per_100g=f["protein_per_100g"],
                carbs_per_100g=f["carbs_per_100g"],
                fat_per_100g=f["fat_per_100g"]
            )
            db.add(db_food)
        db.commit()

# --- CATEGORÍAS DE ALIMENTOS ---

@router.get("/food-categories", response_model=List[FoodCategoryResponse])
def get_food_categories(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    seed_nutrition_if_empty(db)
    return db.query(FoodCategory).order_by(FoodCategory.name).all()

# --- ALIMENTOS ---

@router.get("/foods", response_model=List[FoodResponse])
def get_foods(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    seed_nutrition_if_empty(db)
    return db.query(Food).order_by(Food.name).all()

@router.post("/foods", response_model=FoodResponse, status_code=status.HTTP_201_CREATED)
def create_food(food_in: FoodCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    existing = db.query(Food).filter(Food.name == food_in.name).first()
    if existing:
        raise HTTPException(status_code=400, detail="Ya existe un alimento con ese nombre")
    
    db_food = Food(**food_in.model_dump())
    db.add(db_food)
    db.commit()
    db.refresh(db_food)
    return db_food

# --- METAS NUTRICIONALES ---

@router.get("/macro-targets", response_model=List[DailyMacroTargetResponse])
def get_macro_targets(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(DailyMacroTarget).filter(DailyMacroTarget.user_id == current_user.id).order_by(DailyMacroTarget.start_date.desc()).all()

@router.post("/macro-targets", response_model=DailyMacroTargetResponse, status_code=status.HTTP_201_CREATED)
def create_macro_target(target_in: DailyMacroTargetCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Crear meta
    db_target = DailyMacroTarget(
        user_id=current_user.id,
        **target_in.model_dump()
    )
    db.add(db_target)
    db.commit()
    db.refresh(db_target)
    return db_target

# --- DIARIO DIARIO Y COMIDAS ---

@router.get("/daily-logs/{log_date}", response_model=DailyLogResponse)
def get_or_create_daily_log(log_date: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        parsed_date = date.fromisoformat(log_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de fecha inválido. Debe ser YYYY-MM-DD")
    
    # Buscar registro
    db_log = db.query(DailyLog).filter(DailyLog.user_id == current_user.id, DailyLog.date == parsed_date).first()
    
    # Si no existe, crear uno con comidas básicas preestablecidas
    if not db_log:
        db_log = DailyLog(user_id=current_user.id, date=parsed_date, water_intake_ml=0.0)
        db.add(db_log)
        db.commit()
        db.refresh(db_log)
        
        # Crear 4 comidas básicas
        basic_meals = ["Desayuno", "Almuerzo", "Merienda", "Cena"]
        for meal_name in basic_meals:
            db_meal = Meal(daily_log_id=db_log.id, name=meal_name)
            db.add(db_meal)
        db.commit()
        db.refresh(db_log)
        
    return db_log

@router.post("/daily-logs/{log_date}/water", response_model=DailyLogResponse)
def update_water_intake(log_date: str, water_ml: float, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db_log = get_or_create_daily_log(log_date, db, current_user)
    db_log.water_intake_ml = water_ml
    db.commit()
    db.refresh(db_log)
    return db_log

# --- AGREGAR / REMOVER ITEMS A LAS COMIDAS ---

@router.post("/meals/{meal_id}/items", response_model=MealResponse)
def add_item_to_meal(meal_id: str, item_in: MealItemCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Verificar comida
    db_meal = db.query(Meal).filter(Meal.id == meal_id).first()
    if not db_meal:
        raise HTTPException(status_code=404, detail="Comida no encontrada")
    
    # Verificar que pertenece al usuario
    if db_meal.daily_log.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tienes permiso para modificar esta comida")
        
    # Obtener el alimento para calcular sus macros
    db_food = db.query(Food).filter(Food.id == item_in.food_id).first()
    if not db_food:
        raise HTTPException(status_code=404, detail="Alimento no encontrado")
    
    # Calcular macros reales según cantidad
    factor = item_in.quantity / 100.0
    calc_cal = db_food.calories_per_100g * factor
    calc_prot = db_food.protein_per_100g * factor
    calc_carb = db_food.carbs_per_100g * factor
    calc_fat = db_food.fat_per_100g * factor
    
    # Agregar item
    db_item = MealItem(
        meal_id=db_meal.id,
        food_id=item_in.food_id,
        quantity=item_in.quantity,
        calculated_calories=calc_cal,
        calculated_protein=calc_prot,
        calculated_carbs=calc_carb,
        calculated_fat=calc_fat
    )
    db.add(db_item)
    db.commit()
    db.refresh(db_meal)
    return db_meal

@router.delete("/meals/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_item_from_meal(item_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    db_item = db.query(MealItem).filter(MealItem.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item no encontrado")
        
    # Verificar propiedad
    if db_item.meal.daily_log.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="No tienes permiso para eliminar este item")
        
    db.delete(db_item)
    db.commit()
    return None

# --- ROTACIÓN DE COMIDAS (SMART DIET) ---

@router.post("/swap-food", response_model=FoodSwapResponse)
def calculate_food_swap(request: FoodSwapRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    food_a = db.query(Food).filter(Food.id == request.original_food_id).first()
    food_b = db.query(Food).filter(Food.id == request.target_food_id).first()
    
    if not food_a or not food_b:
        raise HTTPException(status_code=404, detail="Uno de los alimentos especificados no fue encontrado")
    
    # Calcular macros del alimento original
    factor_a = request.original_quantity / 100.0
    orig_cal = food_a.calories_per_100g * factor_a
    orig_prot = food_a.protein_per_100g * factor_a
    orig_carb = food_a.carbs_per_100g * factor_a
    orig_fat = food_a.fat_per_100g * factor_a
    
    # Calcular cantidad equivalente del alimento B
    match = request.match_nutrient.lower()
    
    if match == "carbs":
        if food_b.carbs_per_100g <= 0:
            raise HTTPException(status_code=400, detail=f"El alimento destino ({food_b.name}) no contiene carbohidratos para realizar el cuadre")
        target_qty = (orig_carb * 100.0) / food_b.carbs_per_100g
    elif match == "protein":
        if food_b.protein_per_100g <= 0:
            raise HTTPException(status_code=400, detail=f"El alimento destino ({food_b.name}) no contiene proteínas para realizar el cuadre")
        target_qty = (orig_prot * 100.0) / food_b.protein_per_100g
    elif match == "fat":
        if food_b.fat_per_100g <= 0:
            raise HTTPException(status_code=400, detail=f"El alimento destino ({food_b.name}) no contiene grasas para realizar el cuadre")
        target_qty = (orig_fat * 100.0) / food_b.fat_per_100g
    elif match == "calories":
        if food_b.calories_per_100g <= 0:
            raise HTTPException(status_code=400, detail=f"El alimento destino ({food_b.name}) no contiene calorías para realizar el cuadre")
        target_qty = (orig_cal * 100.0) / food_b.calories_per_100g
    else:
        raise HTTPException(status_code=400, detail="Nutriente de cuadre no válido. Use 'carbs', 'protein', 'fat' o 'calories'")
    
    # Calcular nuevos macros reales para la porción calculada
    factor_b = target_qty / 100.0
    new_cal = food_b.calories_per_100g * factor_b
    new_prot = food_b.protein_per_100g * factor_b
    new_carb = food_b.carbs_per_100g * factor_b
    new_fat = food_b.fat_per_100g * factor_b
    
    return {
        "target_food": food_b,
        "target_quantity": round(target_qty, 1),
        "original_calories": orig_cal,
        "original_protein": orig_prot,
        "original_carbs": orig_carb,
        "original_fat": orig_fat,
        "new_calories": new_cal,
        "new_protein": new_prot,
        "new_carbs": new_carb,
        "new_fat": new_fat
    }

# --- DIET TEMPLATES AND SMART GENERATION ---
from app.models.models import DietTemplate, MealSlot
from app.schemas.nutrition import DietTemplateResponse, DietTemplateCreate
from app.services.diet_generator import DietGenerator

@router.get("/templates", response_model=DietTemplateResponse)
def get_active_template(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    template = db.query(DietTemplate).filter(DietTemplate.user_id == current_user.id).order_by(DietTemplate.created_at.desc()).first()
    if not template:
        raise HTTPException(status_code=404, detail="No template found")
    return template

@router.post("/templates/default", response_model=DietTemplateResponse)
def create_default_template(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Delete old ones or just create a new one
    db.query(DietTemplate).filter(DietTemplate.user_id == current_user.id).delete()
    db.commit()

    template = DietTemplate(user_id=current_user.id, name="Plantilla de Lunes a Viernes")
    db.add(template)
    db.commit()
    db.refresh(template)

    days = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    meals = [
        {"name": "Desayuno", "prot_pct": 0.25, "carb_pct": 0.30, "fat_pct": 0.25},
        {"name": "Almuerzo", "prot_pct": 0.40, "carb_pct": 0.40, "fat_pct": 0.40},
        {"name": "Cena", "prot_pct": 0.35, "carb_pct": 0.30, "fat_pct": 0.35}
    ]

    prot_cat = db.query(FoodCategory).filter(FoodCategory.name == "Proteínas").first()
    carb_cat = db.query(FoodCategory).filter(FoodCategory.name == "Carbohidratos").first()
    fat_cat = db.query(FoodCategory).filter(FoodCategory.name == "Grasas").first()

    for day in days:
        for meal in meals:
            slot = MealSlot(
                diet_template_id=template.id,
                day_of_week=day,
                meal_name=meal["name"],
                protein_category_id=prot_cat.id if prot_cat else None,
                protein_pct=meal["prot_pct"],
                carbs_category_id=carb_cat.id if carb_cat else None,
                carbs_pct=meal["carb_pct"],
                fat_category_id=fat_cat.id if fat_cat else None,
                fat_pct=meal["fat_pct"]
            )
            db.add(slot)
    
    db.commit()
    db.refresh(template)
    return template

from pydantic import BaseModel
class GenerateWeekRequest(BaseModel):
    start_date: str

@router.post("/generate-week")
def generate_week(request: GenerateWeekRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        parsed_date = date.fromisoformat(request.start_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")

    generator = DietGenerator(session=db, user_id=current_user.id)
    try:
        result = generator.generate_week(parsed_date)
        return result
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/meals/items/{item_id}/shuffle", response_model=MealItemResponse)
def shuffle_meal_item(item_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    # Intercambia el alimento de un item existente por otro de su misma categoría
    db_item = db.query(MealItem).filter(MealItem.id == item_id).first()
    if not db_item:
        raise HTTPException(status_code=404, detail="Item not found")

    db_meal = db_item.meal
    if db_meal.daily_log.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Unauthorized")

    original_food = db_item.food
    if not original_food.category_id:
        raise HTTPException(status_code=400, detail="Original food has no category")

    # Get random food from same category
    import random
    available_foods = db.query(Food).filter(
        Food.category_id == original_food.category_id,
        Food.id != original_food.id
    ).all()

    if not available_foods:
        raise HTTPException(status_code=400, detail="No alternative foods available in this category")

    new_food = random.choice(available_foods)

    # We need to maintain the same primary macro. But how do we know the primary macro?
    # Simple heuristic: we replace by matching calories or finding the biggest macro.
    primary_macro = "calories"
    if original_food.category.name == "Proteínas":
        primary_macro = "protein"
    elif original_food.category.name == "Carbohidratos":
        primary_macro = "carbs"
    elif original_food.category.name == "Grasas":
        primary_macro = "fat"

    # Use existing swap logic
    swap_req = FoodSwapRequest(
        original_food_id=original_food.id,
        original_quantity=db_item.quantity,
        target_food_id=new_food.id,
        match_nutrient=primary_macro
    )

    swap_res = calculate_food_swap(swap_req, db, current_user)

    # Update item
    db_item.food_id = new_food.id
    db_item.quantity = swap_res["target_quantity"]
    db_item.calculated_calories = swap_res["new_calories"]
    db_item.calculated_protein = swap_res["new_protein"]
    db_item.calculated_carbs = swap_res["new_carbs"]
    db_item.calculated_fat = swap_res["new_fat"]

    db.commit()
    db.refresh(db_item)
    return db_item


from datetime import timedelta

@router.get("/weekly-plan/{start_date}", response_model=List[DailyLogResponse])
def get_weekly_plan(start_date: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        parsed_date = date.fromisoformat(start_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Formato de fecha inválido. Debe ser YYYY-MM-DD")
    
    logs = []
    for i in range(5):
        current_date = parsed_date + timedelta(days=i)
        log = db.query(DailyLog).filter(DailyLog.user_id == current_user.id, DailyLog.date == current_date).first()
        if not log:
            log = DailyLog(user_id=current_user.id, date=current_date, water_intake_ml=0.0)
            db.add(log)
            db.commit()
            db.refresh(log)
            
            template = db.query(DietTemplate).filter(DietTemplate.user_id == current_user.id).order_by(DietTemplate.created_at.desc()).first()
            days_map = {0: "Lunes", 1: "Martes", 2: "Miércoles", 3: "Jueves", 4: "Viernes", 5: "Sábado", 6: "Domingo"}
            day_name = days_map[current_date.weekday()]
            
            meal_names = []
            if template:
                meal_names = list(dict.fromkeys([s.meal_name for s in template.slots if s.day_of_week == day_name]))
            
            if not meal_names:
                meal_names = ["Desayuno", "Almuerzo", "Cena"]
                
            for meal_name in meal_names:
                db_meal = Meal(daily_log_id=log.id, name=meal_name)
                db.add(db_meal)
            db.commit()
            db.refresh(log)
        logs.append(log)
        
    return logs


@router.post("/templates/generate-by-meals", response_model=DietTemplateResponse)
def generate_template_by_meals(num_meals: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if num_meals < 2 or num_meals > 5:
        raise HTTPException(status_code=400, detail="El número de comidas debe estar entre 2 y 5")
        
    db.query(DietTemplate).filter(DietTemplate.user_id == current_user.id).delete()
    db.commit()
    
    template = DietTemplate(user_id=current_user.id, name=f"Plantilla de {num_meals} comidas")
    db.add(template)
    db.commit()
    db.refresh(template)
    
    days = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes"]
    
    if num_meals == 2:
        meals = [
            {"name": "Comida 1", "prot_pct": 0.50, "carb_pct": 0.50, "fat_pct": 0.50},
            {"name": "Comida 2", "prot_pct": 0.50, "carb_pct": 0.50, "fat_pct": 0.50}
        ]
    elif num_meals == 3:
        meals = [
            {"name": "Desayuno", "prot_pct": 0.25, "carb_pct": 0.30, "fat_pct": 0.25},
            {"name": "Almuerzo", "prot_pct": 0.40, "carb_pct": 0.40, "fat_pct": 0.40},
            {"name": "Cena", "prot_pct": 0.35, "carb_pct": 0.30, "fat_pct": 0.35}
        ]
    elif num_meals == 4:
        meals = [
            {"name": "Desayuno", "prot_pct": 0.20, "carb_pct": 0.25, "fat_pct": 0.20},
            {"name": "Almuerzo", "prot_pct": 0.35, "carb_pct": 0.35, "fat_pct": 0.35},
            {"name": "Merienda", "prot_pct": 0.15, "carb_pct": 0.15, "fat_pct": 0.15},
            {"name": "Cena", "prot_pct": 0.30, "carb_pct": 0.25, "fat_pct": 0.30}
        ]
    else:  # 5 meals
        meals = [
            {"name": "Desayuno", "prot_pct": 0.20, "carb_pct": 0.20, "fat_pct": 0.20},
            {"name": "Media Mañana", "prot_pct": 0.15, "carb_pct": 0.15, "fat_pct": 0.15},
            {"name": "Almuerzo", "prot_pct": 0.30, "carb_pct": 0.30, "fat_pct": 0.30},
            {"name": "Merienda", "prot_pct": 0.15, "carb_pct": 0.15, "fat_pct": 0.15},
            {"name": "Cena", "prot_pct": 0.20, "carb_pct": 0.20, "fat_pct": 0.20}
        ]
        
    prot_cat = db.query(FoodCategory).filter(FoodCategory.name.in_(["Proteínas", "Proteína Magra"])).first()
    carb_cat = db.query(FoodCategory).filter(FoodCategory.name.in_(["Carbohidratos", "Fuentes de Carbohidratos"])).first()
    fat_cat = db.query(FoodCategory).filter(FoodCategory.name.in_(["Grasas", "Grasas Saludables"])).first()
    
    for day in days:
        for meal in meals:
            slot = MealSlot(
                diet_template_id=template.id,
                day_of_week=day,
                meal_name=meal["name"],
                protein_category_id=prot_cat.id if prot_cat else None,
                protein_pct=meal["prot_pct"],
                carbs_category_id=carb_cat.id if carb_cat else None,
                carbs_pct=meal["carb_pct"],
                fat_category_id=fat_cat.id if fat_cat else None,
                fat_pct=meal["fat_pct"]
            )
            db.add(slot)
            
    db.commit()
    db.refresh(template)
    return template

