import random
from datetime import date, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.services.catalog import visible_foods
from app.models.models import (
    User, DailyMacroTarget, DietTemplate, MealSlot, Food, FoodCategory, 
    DailyLog, Meal, MealItem
)

class DietGenerator:
    def __init__(self, session: Session, user_id: str):
        self.session = session
        self.user_id = user_id

    def get_active_template(self) -> Optional[DietTemplate]:
        return self.session.query(DietTemplate).filter(
            DietTemplate.user_id == self.user_id
        ).order_by(DietTemplate.created_at.desc()).first()
        
    def get_active_macro_target(self) -> Optional[DailyMacroTarget]:
        target = self.session.query(DailyMacroTarget).filter(
            DailyMacroTarget.user_id == self.user_id
        ).order_by(DailyMacroTarget.start_date.desc()).first()
        
        if not target:
            # Create a default target
            from datetime import date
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

    def get_foods_by_category(self, category_id: str) -> List[Food]:
        if not category_id:
            return []
        return visible_foods(self.session, self.user_id).filter(Food.category_id == category_id).all()

    def generate_week(self, start_date: date):
        template = self.get_active_template()
        target = self.get_active_macro_target()

        if not template or not target:
            raise ValueError("No active template or macro target found")

        # Get categories and foods
        foods_cache = {}

        # Days of week map
        days_map = {0: "Lunes", 1: "Martes", 2: "Miércoles", 3: "Jueves", 4: "Viernes", 5: "Sábado", 6: "Domingo"}

        alimentos_usados_ayer = set()
        generated_days = []
        skipped_days = []

        # Iterate from Monday to Friday
        for i in range(5):
            current_date = start_date + timedelta(days=i)
            day_name = days_map[current_date.weekday()]
            
            # Find slots for this day
            slots_for_day = [s for s in template.slots if s.day_of_week == day_name]
            
            if not slots_for_day:
                continue

            # Nunca borrar lo que el usuario ya ha apuntado: si el día tiene alimentos,
            # se deja como está. Si existe pero está vacío, se sustituye.
            existing_log = self.session.query(DailyLog).filter(DailyLog.user_id == self.user_id, DailyLog.date == current_date).first()
            if existing_log:
                if any(meal.meal_items for meal in existing_log.meals):
                    skipped_days.append(current_date.isoformat())
                    continue
                self.session.delete(existing_log)
                self.session.flush()
            generated_days.append(current_date.isoformat())

            # Create DailyLog
            daily_log = DailyLog(user_id=self.user_id, date=current_date)
            self.session.add(daily_log)
            self.session.flush()

            alimentos_usados_hoy = set()
            
            # Group slots by meal
            meals_map = {}
            for slot in slots_for_day:
                if slot.meal_name not in meals_map:
                    meal = Meal(daily_log_id=daily_log.id, name=slot.meal_name)
                    self.session.add(meal)
                    self.session.flush()
                    meals_map[slot.meal_name] = meal
                
                meal = meals_map[slot.meal_name]

                # 1. Protein
                protein_food = self._select_food(slot.protein_category_id, foods_cache, alimentos_usados_ayer)
                protein_qty = 0
                protein_provided_carbs = 0
                protein_provided_fat = 0

                if protein_food:
                    target_protein = target.protein * slot.protein_pct
                    if protein_food.protein_per_100g > 0:
                        protein_qty = (target_protein / protein_food.protein_per_100g) * 100
                        protein_provided_carbs = (protein_food.carbs_per_100g / 100) * protein_qty
                        protein_provided_fat = (protein_food.fat_per_100g / 100) * protein_qty
                        
                        self._add_meal_item(meal.id, protein_food, protein_qty)
                        alimentos_usados_hoy.add(protein_food.id)

                # 2. Carbs
                carbs_food = self._select_food(slot.carbs_category_id, foods_cache, alimentos_usados_ayer)
                carbs_qty = 0
                carbs_provided_fat = 0

                if carbs_food:
                    target_carbs = (target.carbs * slot.carbs_pct) - protein_provided_carbs
                    if target_carbs < 0: target_carbs = 0
                    if carbs_food.carbs_per_100g > 0:
                        carbs_qty = (target_carbs / carbs_food.carbs_per_100g) * 100
                        carbs_provided_fat = (carbs_food.fat_per_100g / 100) * carbs_qty
                        
                        self._add_meal_item(meal.id, carbs_food, carbs_qty)
                        alimentos_usados_hoy.add(carbs_food.id)

                # 3. Fats
                fat_food = self._select_food(slot.fat_category_id, foods_cache, alimentos_usados_ayer)
                if fat_food:
                    target_fat = (target.fat * slot.fat_pct) - protein_provided_fat - carbs_provided_fat
                    if target_fat < 0: target_fat = 0
                    if fat_food.fat_per_100g > 0:
                        fat_qty = (target_fat / fat_food.fat_per_100g) * 100
                        
                        self._add_meal_item(meal.id, fat_food, fat_qty)
                        alimentos_usados_hoy.add(fat_food.id)

            alimentos_usados_ayer = alimentos_usados_hoy

        self.session.commit()
        message = f"Semana generada: {len(generated_days)} días."
        if skipped_days:
            message += f" No se han tocado {len(skipped_days)} días que ya tenían comidas apuntadas."
        return {
            "status": "success",
            "message": message,
            "generated_days": generated_days,
            "skipped_days": skipped_days,
        }

    def _select_food(self, category_id, foods_cache, alimentos_usados_ayer) -> Optional[Food]:
        if not category_id:
            return None
            
        if category_id not in foods_cache:
            foods_cache[category_id] = self.get_foods_by_category(category_id)
            
        available_foods = foods_cache[category_id]
        if not available_foods:
            return None
            
        filtered_foods = [f for f in available_foods if f.id not in alimentos_usados_ayer]
        
        # Si todos fueron excluidos, usar la lista completa
        if not filtered_foods:
            filtered_foods = available_foods
            
        return random.choice(filtered_foods)

    # Por debajo de esta cantidad no se añade el alimento (evita "0 g de almendras")
    MIN_QUANTITY_G = 5

    def _add_meal_item(self, meal_id: str, food: Food, quantity: float):
        if quantity < self.MIN_QUANTITY_G:
            return
        quantity = round(quantity)
        cal = (food.calories_per_100g / 100) * quantity
        pro = (food.protein_per_100g / 100) * quantity
        car = (food.carbs_per_100g / 100) * quantity
        fat = (food.fat_per_100g / 100) * quantity
        
        item = MealItem(
            meal_id=meal_id,
            food_id=food.id,
            quantity=quantity,
            calculated_calories=cal,
            calculated_protein=pro,
            calculated_carbs=car,
            calculated_fat=fat
        )
        self.session.add(item)
        self.session.flush()
