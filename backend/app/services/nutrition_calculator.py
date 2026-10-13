from datetime import date
from sqlalchemy.orm import Session
from app.models.models import UserProfile, BodyStat, DailyMacroTarget

class NutritionCalculator:
    def __init__(self, session: Session, user_id: str):
        self.session = session
        self.user_id = user_id

    def calculate_macros(self) -> DailyMacroTarget:
        profile = self.session.query(UserProfile).filter_by(user_id=self.user_id).first()
        latest_stat = self.session.query(BodyStat).filter_by(user_id=self.user_id).order_by(BodyStat.recorded_at.desc()).first()

        if not profile or not latest_stat:
            raise ValueError("Profile or BodyStat not found. Cannot calculate macros.")

        weight = latest_stat.weight
        height = profile.height
        age = profile.age
        gender = profile.gender
        activity_level = profile.activity_level
        goal = profile.goal
        diet_preference = profile.diet_preference

        if not all([weight, height, age, gender, activity_level, goal, diet_preference]):
            raise ValueError("Missing profile fields required for calculation.")

        # Mifflin-St Jeor Equation
        # Men: (10 x weight in kg) + (6.25 x height in cm) - (5 x age in years) + 5
        # Women: (10 x weight in kg) + (6.25 x height in cm) - (5 x age in years) - 161
        base_bmr = (10 * weight) + (6.25 * height) - (5 * age)
        if gender.upper() == 'M':
            bmr = base_bmr + 5
        else:
            bmr = base_bmr - 161

        # Activity multipliers
        activity_multipliers = {
            "sedentario": 1.2,
            "ligero": 1.375,
            "moderado": 1.55,
            "activo": 1.725,
            "muy_activo": 1.9
        }
        tdee = bmr * activity_multipliers.get(activity_level, 1.2)

        # Goal adjustments
        if goal == "perder_grasa":
            target_calories = tdee - 500  # Mild deficit
        elif goal == "ganar_musculo":
            target_calories = tdee + 300  # Mild surplus
        else:
            target_calories = tdee  # Mantenimiento

        # Macro distribution based on diet preference
        # Default: 30% Protein, 40% Carbs, 30% Fat
        protein_pct = 0.30
        carbs_pct = 0.40
        fat_pct = 0.30

        if diet_preference == "keto":
            protein_pct = 0.20
            carbs_pct = 0.05
            fat_pct = 0.75
        elif diet_preference == "low_carb":
            protein_pct = 0.35
            carbs_pct = 0.20
            fat_pct = 0.45
        elif diet_preference == "alta_proteina":
            protein_pct = 0.40
            carbs_pct = 0.30
            fat_pct = 0.30

        # Grams calculation (Protein/Carbs = 4 kcal/g, Fat = 9 kcal/g)
        protein_g = (target_calories * protein_pct) / 4.0
        carbs_g = (target_calories * carbs_pct) / 4.0
        fat_g = (target_calories * fat_pct) / 9.0

        # Save to database
        target = DailyMacroTarget(
            user_id=self.user_id,
            calories=round(target_calories, 1),
            protein=round(protein_g, 1),
            carbs=round(carbs_g, 1),
            fat=round(fat_g, 1),
            start_date=date.today()
        )
        
        # Deactivate old ones (by start date logic, we just add a new one for today)
        # We can delete future targets if they exist
        existing_targets = self.session.query(DailyMacroTarget).filter_by(user_id=self.user_id).all()
        for et in existing_targets:
            if et.start_date >= date.today():
                self.session.delete(et)
                
        self.session.add(target)
        self.session.commit()
        self.session.refresh(target)

        return target
