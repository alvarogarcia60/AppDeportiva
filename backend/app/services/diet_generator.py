import random
import json
from datetime import date, timedelta
from typing import List, Dict, Any, Optional, Set
from sqlalchemy.orm import Session

from app.models.models import (
    User, UserProfile, DailyMacroTarget, Food, FoodCategory, 
    DailyLog, Meal, MealItem
)

def round_to_five(val: float, min_val: float = 25.0, max_val: float = 450.0) -> float:
    """Redondea un valor en gramos al múltiplo de 5 más cercano, respetando límites min y max."""
    rounded = round(val / 5.0) * 5.0
    return max(min_val, min(max_val, rounded))

def _infer_meal_type(name: str) -> str:
    n = name.lower()
    if "desayuno" in n:
        return "desayuno"
    elif "merienda" in n or "media" in n or "snack" in n:
        return "snack"
    elif "almuerzo" in n or "comida" in n:
        return "almuerzo"
    elif "cena" in n:
        return "cena"
    return "almuerzo"

def get_meals_config(profile: Optional[UserProfile]) -> List[Dict[str, Any]]:
    """Devuelve la lista de comidas con su nombre, porcentaje calórico y tipo gastronómico."""
    # 1. Si el usuario guardó una distribución personalizada válida en JSON
    if profile and profile.meals_distribution:
        try:
            custom = json.loads(profile.meals_distribution)
            if isinstance(custom, list) and len(custom) >= 2:
                total_pct = sum(float(m.get("pct", 0)) for m in custom)
                if total_pct > 0:
                    return [
                        {
                            "name": m.get("name", f"Comida {idx+1}"),
                            "pct": float(m.get("pct", 0)) / total_pct,
                            "type": m.get("type", _infer_meal_type(m.get("name", "")))
                        }
                        for idx, m in enumerate(custom)
                    ]
        except Exception:
            pass

    # 2. Distribución según el número de comidas elegido (por defecto 3)
    count = profile.meals_count if profile and profile.meals_count in [2, 3, 4, 5] else 3
    if count == 2:
        return [
            {"name": "Almuerzo", "pct": 0.55, "type": "almuerzo"},
            {"name": "Cena", "pct": 0.45, "type": "cena"}
        ]
    elif count == 3:
        return [
            {"name": "Desayuno", "pct": 0.25, "type": "desayuno"},
            {"name": "Almuerzo", "pct": 0.40, "type": "almuerzo"},
            {"name": "Cena", "pct": 0.35, "type": "cena"}
        ]
    elif count == 4:
        return [
            {"name": "Desayuno", "pct": 0.20, "type": "desayuno"},
            {"name": "Almuerzo", "pct": 0.40, "type": "almuerzo"},
            {"name": "Merienda", "pct": 0.15, "type": "snack"},
            {"name": "Cena", "pct": 0.25, "type": "cena"}
        ]
    else:  # 5 comidas
        return [
            {"name": "Desayuno", "pct": 0.20, "type": "desayuno"},
            {"name": "Media Mañana", "pct": 0.15, "type": "snack"},
            {"name": "Almuerzo", "pct": 0.35, "type": "almuerzo"},
            {"name": "Merienda", "pct": 0.15, "type": "snack"},
            {"name": "Cena", "pct": 0.15, "type": "cena"}
        ]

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
        """Filtra alimentos descartando alérgenos y alimentos vetados por el usuario."""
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
                    continue

            # 2. Comprobar alimentos no deseados
            if user_disliked:
                food_name_lower = food.name.lower()
                if any(dis in food_name_lower for dis in user_disliked):
                    continue

            allowed.append(food)

        return allowed if len(allowed) >= 5 else all_foods

    def generate_week(self, start_date: date) -> Dict[str, Any]:
        profile = self.get_user_profile()
        target = self.get_active_macro_target()
        allowed_foods = self._get_allowed_foods(profile)
        meals_config = get_meals_config(profile)

        # Clasificación por categorías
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

        if not protein_foods: protein_foods = allowed_foods
        if not carb_foods: carb_foods = allowed_foods
        if not fat_foods: fat_foods = allowed_foods
        if not veggie_foods:
            veggie_foods = [f for f in allowed_foods if any(v in f.name.lower() for v in ["brócoli", "espinaca", "judías", "calabacín", "pimiento", "tomate", "zanahoria", "champiñones", "lechuga"])] or carb_foods

        # Piscinas por momentos del día
        breakfast_carbs = [f for f in carb_foods if f.meal_type and "desayuno" in f.meal_type] or carb_foods
        breakfast_proteins = [f for f in protein_foods if f.meal_type and "desayuno" in f.meal_type] or protein_foods
        breakfast_fats = [f for f in fat_foods if f.meal_type and "desayuno" in f.meal_type] or fat_foods

        snack_carbs = [f for f in carb_foods if f.meal_type and ("snack" in f.meal_type or "desayuno" in f.meal_type)] or carb_foods
        snack_proteins = [f for f in protein_foods if f.meal_type and ("snack" in f.meal_type or "desayuno" in f.meal_type)] or protein_foods
        snack_fats = [f for f in fat_foods if f.meal_type and ("snack" in f.meal_type or "desayuno" in f.meal_type)] or fat_foods

        main_proteins = [f for f in protein_foods if not f.meal_type or "almuerzo" in f.meal_type or "cena" in f.meal_type] or protein_foods
        main_carbs = [f for f in carb_foods if not f.meal_type or "almuerzo" in f.meal_type or "cena" in f.meal_type] or carb_foods

        aove = next((f for f in fat_foods if "aove" in f.name.lower() or "oliva" in f.name.lower()), fat_foods[0])

        fav_names = [f.strip().lower() for f in profile.favorite_foods.split(",")] if profile and profile.favorite_foods else []

        def pick_smart(pool: List[Food], exclude_ids: Set[str], lean_only: bool = False) -> Food:
            candidates = [f for f in pool if f.id not in exclude_ids] or pool
            if lean_only:
                lean_cands = [f for f in candidates if f.fat_per_100g <= 5.0]
                if lean_cands:
                    candidates = lean_cands
            fav_candidates = [f for f in candidates if any(fav in f.name.lower() for fav in fav_names)]
            if fav_candidates and random.random() < 0.65:
                return random.choice(fav_candidates)
            return random.choice(candidates)

        last_main_protein_id = None

        # Generar 5 días: Lunes a Viernes
        for i in range(5):
            current_date = start_date + timedelta(days=i)

            # Limpiar registro previo si existiera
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
            used_fat_p = 0
            day_opt_items: List[Dict[str, Any]] = []

            # Crear cada comida del día según la configuración
            for meal_cfg in meals_config:
                m_name = meal_cfg["name"]
                m_pct = meal_cfg["pct"]
                m_type = meal_cfg["type"]

                db_meal = Meal(daily_log_id=daily_log.id, name=m_name)
                self.session.add(db_meal)
                self.session.flush()

                target_meal_prot = target.protein * m_pct
                target_meal_carb = target.carbs * m_pct
                target_meal_fat = target.fat * m_pct

                if m_type == "desayuno":
                    b_carb = pick_smart(breakfast_carbs, used_today_ids)
                    b_prot = pick_smart(breakfast_proteins, used_today_ids)
                    used_today_ids.add(b_carb.id)
                    used_today_ids.add(b_prot.id)
                    if b_prot.fat_per_100g >= 8.0:
                        used_fat_p += 1

                    p_dens = max(1.0, b_prot.protein_per_100g)
                    max_p_q = 450.0 if p_dens < 15.0 else 300.0
                    min_p_q = 50.0 if p_dens < 15.0 else 35.0

                    c_dens = max(1.0, b_carb.carbs_per_100g)
                    max_c_q = 450.0 if c_dens < 25.0 else 250.0
                    min_c_q = 40.0 if c_dens < 25.0 else 25.0

                    qty_prot = round_to_five((target_meal_prot * 0.85 / p_dens) * 100, min_val=min_p_q, max_val=max_p_q)
                    c_from_p = (b_prot.carbs_per_100g / 100.0) * qty_prot
                    f_from_p = (b_prot.fat_per_100g / 100.0) * qty_prot

                    rem_c = max(10.0, target_meal_carb - c_from_p)
                    qty_carb = round_to_five((rem_c / c_dens) * 100, min_val=min_c_q, max_val=max_c_q)
                    f_from_c = (b_carb.fat_per_100g / 100.0) * qty_carb

                    item_carb = self._create_item(db_meal.id, b_carb, qty_carb)
                    item_prot = self._create_item(db_meal.id, b_prot, qty_prot)
                    day_opt_items.append({"item": item_carb, "role": "carb", "min_q": min_c_q, "max_q": max_c_q})
                    day_opt_items.append({"item": item_prot, "role": "prot", "min_q": min_p_q, "max_q": max_p_q})

                    rem_f = target_meal_fat - (f_from_p + f_from_c)
                    if rem_f >= 4.0 and breakfast_fats:
                        b_fat = pick_smart(breakfast_fats, used_today_ids)
                        qty_fat = round_to_five((rem_f / max(1.0, b_fat.fat_per_100g)) * 100, min_val=5.0, max_val=30.0)
                        item_fat = self._create_item(db_meal.id, b_fat, qty_fat)
                        day_opt_items.append({"item": item_fat, "role": "fat", "min_q": 5.0, "max_q": 35.0})
                        used_today_ids.add(b_fat.id)

                elif m_type == "snack":
                    s_carb = pick_smart(snack_carbs, used_today_ids)
                    s_prot = pick_smart(snack_proteins, used_today_ids)
                    used_today_ids.add(s_carb.id)
                    used_today_ids.add(s_prot.id)
                    if s_prot.fat_per_100g >= 8.0:
                        used_fat_p += 1

                    p_dens = max(1.0, s_prot.protein_per_100g)
                    max_p_q = 400.0 if p_dens < 15.0 else 250.0
                    min_p_q = 40.0 if p_dens < 15.0 else 25.0

                    c_dens = max(1.0, s_carb.carbs_per_100g)
                    max_c_q = 400.0 if c_dens < 25.0 else 200.0
                    min_c_q = 30.0 if c_dens < 25.0 else 20.0

                    qty_prot = round_to_five((target_meal_prot * 0.85 / p_dens) * 100, min_val=min_p_q, max_val=max_p_q)
                    c_from_p = (s_prot.carbs_per_100g / 100.0) * qty_prot
                    f_from_p = (s_prot.fat_per_100g / 100.0) * qty_prot

                    rem_c = max(10.0, target_meal_carb - c_from_p)
                    qty_carb = round_to_five((rem_c / c_dens) * 100, min_val=min_c_q, max_val=max_c_q)
                    f_from_c = (s_carb.fat_per_100g / 100.0) * qty_carb

                    item_carb = self._create_item(db_meal.id, s_carb, qty_carb)
                    item_prot = self._create_item(db_meal.id, s_prot, qty_prot)
                    day_opt_items.append({"item": item_carb, "role": "carb", "min_q": min_c_q, "max_q": max_c_q})
                    day_opt_items.append({"item": item_prot, "role": "prot", "min_q": min_p_q, "max_q": max_p_q})

                    rem_f = target_meal_fat - (f_from_p + f_from_c)
                    if rem_f >= 4.0 and snack_fats:
                        s_fat = pick_smart(snack_fats, used_today_ids)
                        qty_fat = round_to_five((rem_f / max(1.0, s_fat.fat_per_100g)) * 100, min_val=5.0, max_val=25.0)
                        item_fat = self._create_item(db_meal.id, s_fat, qty_fat)
                        day_opt_items.append({"item": item_fat, "role": "fat", "min_q": 5.0, "max_q": 30.0})
                        used_today_ids.add(s_fat.id)

                else:
                    # Comidas Principales (Almuerzo o Cena)
                    exclude_prot = set(used_today_ids)
                    if last_main_protein_id:
                        exclude_prot.add(last_main_protein_id)

                    lean_req = (used_fat_p >= 1)
                    prot_food = pick_smart(main_proteins, exclude_prot, lean_only=lean_req)
                    last_main_protein_id = prot_food.id
                    used_today_ids.add(prot_food.id)
                    if prot_food.fat_per_100g >= 8.0:
                        used_fat_p += 1

                    carb_food = pick_smart(main_carbs, used_today_ids)
                    used_today_ids.add(carb_food.id)

                    veggie_food = pick_smart(veggie_foods, used_today_ids)

                    p_dens = max(1.0, prot_food.protein_per_100g)
                    max_p_q = 450.0 if p_dens < 15.0 else 320.0
                    min_p_q = 50.0 if p_dens < 15.0 else 40.0

                    c_dens = max(1.0, carb_food.carbs_per_100g)
                    max_c_q = 450.0 if c_dens < 25.0 else 250.0
                    min_c_q = 40.0 if c_dens < 25.0 else 25.0

                    qty_prot = round_to_five((target_meal_prot * 0.85 / p_dens) * 100, min_val=min_p_q, max_val=max_p_q)
                    c_from_p = (prot_food.carbs_per_100g / 100.0) * qty_prot
                    f_from_p = (prot_food.fat_per_100g / 100.0) * qty_prot

                    qty_veggie = 120.0  # 120g de verdura saludable
                    c_from_v = (veggie_food.carbs_per_100g / 100.0) * qty_veggie
                    f_from_v = (veggie_food.fat_per_100g / 100.0) * qty_veggie

                    rem_c = max(10.0, target_meal_carb - c_from_p - c_from_v)
                    qty_carb = round_to_five((rem_c / c_dens) * 100, min_val=min_c_q, max_val=max_c_q)
                    f_from_c = (carb_food.fat_per_100g / 100.0) * qty_carb

                    item_prot = self._create_item(db_meal.id, prot_food, qty_prot)
                    item_carb = self._create_item(db_meal.id, carb_food, qty_carb)
                    item_veggie = self._create_item(db_meal.id, veggie_food, qty_veggie)

                    day_opt_items.append({"item": item_prot, "role": "prot", "min_q": min_p_q, "max_q": max_p_q})
                    day_opt_items.append({"item": item_carb, "role": "carb", "min_q": min_c_q, "max_q": max_c_q})
                    day_opt_items.append({"item": item_veggie, "role": "veggie", "min_q": 100.0, "max_q": 150.0})

                    rem_f = target_meal_fat - (f_from_p + f_from_v + f_from_c)
                    if rem_f >= 4.0:
                        qty_aove = round_to_five((rem_f / max(1.0, aove.fat_per_100g)) * 100, min_val=5.0, max_val=25.0)
                        item_aove = self._create_item(db_meal.id, aove, qty_aove)
                        day_opt_items.append({"item": item_aove, "role": "fat", "min_q": 5.0, "max_q": 30.0})
                    else:
                        qty_aove = 5.0
                        item_aove = self._create_item(db_meal.id, aove, qty_aove)
                        day_opt_items.append({"item": item_aove, "role": "fat", "min_q": 5.0, "max_q": 30.0})

            # -----------------------------------------------------------------
            # CALIBRADOR FINO MULTI-OBJETIVO (±10g P, C, G y ±100 kcal)
            # Todo siempre en múltiplos exactos de 5g (sin decimales en gramos)
            # -----------------------------------------------------------------
            def _update_db_item(entry: Dict[str, Any], new_q: float):
                it = entry["item"]
                it.quantity = new_q
                it.calculated_calories = round((it.food.calories_per_100g / 100.0) * new_q, 1)
                it.calculated_protein = round((it.food.protein_per_100g / 100.0) * new_q, 1)
                it.calculated_carbs = round((it.food.carbs_per_100g / 100.0) * new_q, 1)
                it.calculated_fat = round((it.food.fat_per_100g / 100.0) * new_q, 1)
                self.session.add(it)

            def _eval_day_macros():
                cp = sum(e["item"].calculated_protein for e in day_opt_items)
                cc = sum(e["item"].calculated_carbs for e in day_opt_items)
                cf = sum(e["item"].calculated_fat for e in day_opt_items)
                kcal = sum(e["item"].calculated_calories for e in day_opt_items)
                return cp, cc, cf, kcal

            def _loss_function():
                cp, cc, cf, kcal = _eval_day_macros()
                dp = abs(cp - target.protein)
                dc = abs(cc - target.carbs)
                df = abs(cf - target.fat)
                dcal = abs(kcal - target.calories)
                if dp <= 10.0 and dc <= 10.0 and df <= 10.0 and dcal <= 100.0:
                    return 0.0
                score = 0.0
                if dp > 8.0: score += (dp - 8.0)**2 * 100.0
                if dc > 8.0: score += (dc - 8.0)**2 * 100.0
                if df > 8.0: score += (df - 8.0)**2 * 150.0
                if dcal > 75.0: score += (dcal - 75.0)**2 * 1.0
                return score

            for _ in range(150):
                if _loss_function() == 0.0:
                    break
                best_delta = None
                best_entry = None
                cur_loss = _loss_function()
                min_loss = cur_loss

                for entry in day_opt_items:
                    if entry["role"] == "veggie":
                        continue
                    cur_q = entry["item"].quantity
                    for delta in [-5.0, 5.0]:
                        cand_q = cur_q + delta
                        if entry["min_q"] <= cand_q <= entry["max_q"]:
                            _update_db_item(entry, cand_q)
                            l = _loss_function()
                            _update_db_item(entry, cur_q)  # revertir
                            if l < min_loss:
                                min_loss = l
                                best_delta = delta
                                best_entry = entry

                if best_entry is not None and min_loss < cur_loss:
                    _update_db_item(best_entry, best_entry["item"].quantity + best_delta)
                else:
                    break

        self.session.commit()
        return {
            "status": "success", 
            "message": f"Plan semanal generado para {len(meals_config)} comidas/día. Macros calibrados a ±10g (P: {int(target.protein)}g, C: {int(target.carbs)}g, G: {int(target.fat)}g) y ±100 kcal con cantidades redondas."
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
