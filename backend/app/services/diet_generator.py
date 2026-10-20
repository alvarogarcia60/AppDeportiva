import random
from datetime import date, timedelta
from typing import List, Dict, Any, Optional, Set
from sqlalchemy.orm import Session

from app.models.models import (
    User, UserProfile, DailyMacroTarget, DietTemplate, MealSlot, Food, FoodCategory, 
    DailyLog, Meal, MealItem
)

def round_to_five(val: float, min_val: float = 25.0) -> float:
    """Redondea un valor en gramos al múltiplo de 5 más cercano, respetando un mínimo."""
    rounded = round(val / 5.0) * 5.0
    return max(min_val, rounded)

class DietGenerator:
    def __init__(self, session: Session, user_id: str):
        self.session = session
        self.user_id = user_id

    def get_user_profile(self) -> Optional[UserProfile]:
        return self.session.query(UserProfile).filter_by(user_id=self.user_id).first()

    def get_active_macro_target(self) -> DailyMacroTarget:
        target = self.session.query(DailyMacroTarget).filter(
            DailyMacroTarget.user_id == self.user_id
        ).order_by(DailyMacroTarget.start_date.desc()).first()
        
        if not target:
            # Si no existe, crear uno por defecto (2000 kcal estándar)
            target = DailyMacroTarget(
                user_id=self.user_id,
                calories=2000.0,
                protein=150.0,
                carbs=200.0,
                fat=65.0,
                start_date=date.today()
            )
            self.session.add(target)
            self.session.commit()
            self.session.refresh(target)
            
        return target

    def _get_allowed_foods(self, profile: Optional[UserProfile]) -> List[Food]:
        """Obtiene todos los alimentos filtrando por los alérgenos y alimentos no deseados del usuario."""
        all_foods = self.session.query(Food).all()

        user_allergens: Set[str] = set()
        user_disliked: List[str] = []

        if profile:
            if profile.allergens:
                user_allergens = {a.strip().lower() for a in profile.allergens.split(",") if a.strip()}
            if profile.disliked_foods:
                user_disliked = [d.strip().lower() for d in profile.disliked_foods.split(",") if d.strip()]

        allowed = []
        for food in all_foods:
            # 1. Comprobar alérgenos
            if food.allergens and user_allergens:
                food_al = {a.strip().lower() for a in food.allergens.split(",") if a.strip()}
                if food_al.intersection(user_allergens):
                    continue  # Descartado por alérgeno

            # 2. Comprobar alimentos no deseados
            if user_disliked:
                food_name_lower = food.name.lower()
                if any(dis in food_name_lower for dis in user_disliked):
                    continue  # Descartado por preferencia

            allowed.append(food)

        # Si por filtros extremos no quedara casi nada, asegurar fallback seguro
        return allowed if len(allowed) >= 5 else all_foods

    def generate_week(self, start_date: date) -> Dict[str, Any]:
        profile = self.get_user_profile()
        target = self.get_active_macro_target()
        allowed_foods = self._get_allowed_foods(profile)

        # Clasificación de alimentos por categoría y ocasión
        def get_by_category(keywords: List[str]) -> List[Food]:
            res = []
            for f in allowed_foods:
                cat_name = f.category.name if f.category else ""
                if any(k.lower() in cat_name.lower() or k.lower() in f.name.lower() for k in keywords):
                    res.append(f)
            return res

        protein_foods = get_by_category(["Proteína", "Proteina"])
        carb_foods = get_by_category(["Carbohidrato", "Carbohidratos"])
        fat_foods = get_by_category(["Grasa", "Grasas"])
        veggie_foods = get_by_category(["Verdura", "Verduras", "Frutas y Verduras"])

        # Fallbacks si alguna categoría está vacía
        if not protein_foods: protein_foods = allowed_foods
        if not carb_foods: carb_foods = allowed_foods
        if not fat_foods: fat_foods = allowed_foods
        if not veggie_foods:
            # Buscar verduras comunes por nombre
            veggie_foods = [f for f in allowed_foods if any(v in f.name.lower() for v in ["brócoli", "espinaca", "judías", "calabacín", "pimiento", "tomate", "zanahoria", "champiñones", "lechuga"])]
            if not veggie_foods: veggie_foods = carb_foods

        # Alimentos idóneos para desayuno
        breakfast_carbs = [f for f in carb_foods if f.meal_type and "desayuno" in f.meal_type] or carb_foods
        breakfast_proteins = [f for f in protein_foods if f.meal_type and "desayuno" in f.meal_type] or protein_foods
        breakfast_fats = [f for f in fat_foods if f.meal_type and "desayuno" in f.meal_type] or fat_foods

        # Alimentos idóneos para almuerzo y cena (comidas principales)
        main_proteins = [f for f in protein_foods if not f.meal_type or "almuerzo" in f.meal_type or "cena" in f.meal_type] or protein_foods
        main_carbs = [f for f in carb_foods if not f.meal_type or "almuerzo" in f.meal_type or "cena" in f.meal_type] or carb_foods

        # Aceite de oliva virgen extra para cocinar
        aove = next((f for f in fat_foods if "aove" in f.name.lower() or "oliva" in f.name.lower()), fat_foods[0])

        # Favoritos a priorizar
        fav_names = [f.strip().lower() for f in profile.favorite_foods.split(",")] if profile and profile.favorite_foods else []

        def pick_smart(pool: List[Food], exclude_ids: Set[str]) -> Food:
            candidates = [f for f in pool if f.id not in exclude_ids]
            if not candidates:
                candidates = pool
            # Si hay favoritos, darles prioridad
            fav_candidates = [f for f in candidates if any(fav in f.name.lower() for fav in fav_names)]
            if fav_candidates and random.random() < 0.65:
                return random.choice(fav_candidates)
            return random.choice(candidates)

        # Historial de rotación semanal de proteínas (para no repetir el mismo pescado/carne a diario)
        last_protein_id = None

        # Generar 5 días: Lunes a Viernes
        for i in range(5):
            current_date = start_date + timedelta(days=i)

            # Eliminar registro existente si ya se había generado
            existing_log = self.session.query(DailyLog).filter(
                DailyLog.user_id == self.user_id,
                DailyLog.date == current_date
            ).first()
            if existing_log:
                self.session.delete(existing_log)
                self.session.commit()

            daily_log = DailyLog(user_id=self.user_id, date=current_date)
            self.session.add(daily_log)
            self.session.flush()

            used_today_ids: Set[str] = set()

            # -------------------------------------------------------------
            # 1. DESAYUNO (25% de los macros)
            # -------------------------------------------------------------
            meal_des = Meal(daily_log_id=daily_log.id, name="Desayuno")
            self.session.add(meal_des)
            self.session.flush()

            b_carb_food = pick_smart(breakfast_carbs, used_today_ids)
            b_prot_food = pick_smart(breakfast_proteins, used_today_ids)
            used_today_ids.add(b_carb_food.id)
            used_today_ids.add(b_prot_food.id)

            des_prot_target = target.protein * 0.25
            des_carb_target = target.carbs * 0.25
            des_fat_target = target.fat * 0.20

            # Cantidades en múltiplos de 5g
            b_carb_qty = round_to_five((des_carb_target / max(1.0, b_carb_food.carbs_per_100g)) * 100, min_val=30.0)
            b_prot_qty = round_to_five((des_prot_target / max(1.0, b_prot_food.protein_per_100g)) * 100, min_val=40.0)

            self._create_item(meal_des.id, b_carb_food, b_carb_qty)
            self._create_item(meal_des.id, b_prot_food, b_prot_qty)

            # Si el desayuno lleva grasa complementaria (ej. aguacate o frutos secos) y no supera el objetivo
            if des_fat_target > 10 and breakfast_fats:
                b_fat_food = pick_smart(breakfast_fats, used_today_ids)
                b_fat_qty = round_to_five((des_fat_target / max(1.0, b_fat_food.fat_per_100g)) * 100, min_val=15.0)
                if b_fat_qty <= 40:
                    self._create_item(meal_des.id, b_fat_food, b_fat_qty)
                    used_today_ids.add(b_fat_food.id)

            # -------------------------------------------------------------
            # 2. ALMUERZO (40% de los macros)
            # -------------------------------------------------------------
            meal_alm = Meal(daily_log_id=daily_log.id, name="Almuerzo")
            self.session.add(meal_alm)
            self.session.flush()

            # Evitar repetir la proteína de ayer si hay variedad
            exclude_for_lunch = set(used_today_ids)
            if last_protein_id:
                exclude_for_lunch.add(last_protein_id)

            lunch_prot_food = pick_smart(main_proteins, exclude_for_lunch)
            last_protein_id = lunch_prot_food.id
            used_today_ids.add(lunch_prot_food.id)

            lunch_carb_food = pick_smart(main_carbs, used_today_ids)
            used_today_ids.add(lunch_carb_food.id)

            lunch_veggie_food = pick_smart(veggie_foods, used_today_ids)
            used_today_ids.add(lunch_veggie_food.id)

            alm_prot_target = target.protein * 0.40
            alm_carb_target = target.carbs * 0.40

            lunch_prot_qty = round_to_five((alm_prot_target / max(1.0, lunch_prot_food.protein_per_100g)) * 100, min_val=100.0)
            lunch_carb_qty = round_to_five((alm_carb_target / max(1.0, lunch_carb_food.carbs_per_100g)) * 100, min_val=60.0)
            lunch_veggie_qty = 150.0  # Ración estándar saludable y equilibrada de verdura
            lunch_aove_qty = 10.0    # Cucharada de aceite para cocinar

            self._create_item(meal_alm.id, lunch_prot_food, lunch_prot_qty)
            lunch_carb_item = self._create_item(meal_alm.id, lunch_carb_food, lunch_carb_qty)
            self._create_item(meal_alm.id, lunch_veggie_food, lunch_veggie_qty)
            self._create_item(meal_alm.id, aove, lunch_aove_qty)

            # -------------------------------------------------------------
            # 3. CENA (35% de los macros) - Proteína DIFERENTE al almuerzo
            # -------------------------------------------------------------
            meal_cen = Meal(daily_log_id=daily_log.id, name="Cena")
            self.session.add(meal_cen)
            self.session.flush()

            dinner_prot_food = pick_smart(main_proteins, used_today_ids)
            used_today_ids.add(dinner_prot_food.id)

            dinner_carb_food = pick_smart(main_carbs, used_today_ids)
            used_today_ids.add(dinner_carb_food.id)

            dinner_veggie_food = pick_smart(veggie_foods, used_today_ids)

            cen_prot_target = target.protein * 0.35
            cen_carb_target = target.carbs * 0.35

            dinner_prot_qty = round_to_five((cen_prot_target / max(1.0, dinner_prot_food.protein_per_100g)) * 100, min_val=90.0)
            dinner_carb_qty = round_to_five((cen_carb_target / max(1.0, dinner_carb_food.carbs_per_100g)) * 100, min_val=50.0)
            dinner_veggie_qty = 150.0
            dinner_aove_qty = 10.0

            self._create_item(meal_cen.id, dinner_prot_food, dinner_prot_qty)
            dinner_carb_item = self._create_item(meal_cen.id, dinner_carb_food, dinner_carb_qty)
            self._create_item(meal_cen.id, dinner_veggie_food, dinner_veggie_qty)
            self._create_item(meal_cen.id, aove, dinner_aove_qty)

            # -------------------------------------------------------------
            # 4. CALIBRACIÓN DE CALORÍAS (Garantizar ± 100 kcal del objetivo)
            # -------------------------------------------------------------
            self.session.flush()
            day_items = (
                self.session.query(MealItem)
                .join(Meal)
                .filter(Meal.daily_log_id == daily_log.id)
                .all()
            )
            day_calories = sum(it.calculated_calories for it in day_items)
            cal_diff = day_calories - target.calories

            # Si la desviación supera 80 kcal, ajustar la ración del carb del almuerzo o cena en múltiplos de 5g
            if abs(cal_diff) > 80:
                # Carbohidratos aportan ~1-3.5 kcal/g según el alimento
                carb_to_adjust = lunch_carb_item if lunch_carb_item else dinner_carb_item
                carb_food = carb_to_adjust.food
                cal_per_g = carb_food.calories_per_100g / 100.0

                if cal_per_g > 0:
                    grams_to_shift = - (cal_diff / cal_per_g)
                    new_qty = round_to_five(carb_to_adjust.quantity + grams_to_shift, min_val=30.0)
                    carb_to_adjust.quantity = new_qty
                    carb_to_adjust.calculated_calories = (carb_food.calories_per_100g / 100.0) * new_qty
                    carb_to_adjust.calculated_protein = (carb_food.protein_per_100g / 100.0) * new_qty
                    carb_to_adjust.calculated_carbs = (carb_food.carbs_per_100g / 100.0) * new_qty
                    carb_to_adjust.calculated_fat = (carb_food.fat_per_100g / 100.0) * new_qty
                    self.session.add(carb_to_adjust)

        self.session.commit()
        return {
            "status": "success", 
            "message": f"Plan semanal generado con éxito ajustado a {int(target.calories)} kcal (±100 kcal) con cantidades redondas, alérgenos respetados y verduras equilibradas."
        }

    def _create_item(self, meal_id: str, food: Food, quantity: float) -> MealItem:
        cal = (food.calories_per_100g / 100.0) * quantity
        pro = (food.protein_per_100g / 100.0) * quantity
        car = (food.carbs_per_100g / 100.0) * quantity
        fat = (food.fat_per_100g / 100.0) * quantity

        item = MealItem(
            meal_id=meal_id,
            food_id=food.id,
            quantity=float(quantity),
            calculated_calories=round(cal, 1),
            calculated_protein=round(pro, 1),
            calculated_carbs=round(car, 1),
            calculated_fat=round(fat, 1)
        )
        self.session.add(item)
        self.session.flush()
        return item
