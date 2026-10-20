from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from datetime import date

from app.core.database import get_db
from app.api.auth import get_current_user
from app.models.models import User, UserProfile, BodyStat
from app.schemas.user import UserProfileUpdate, UserProfileResponse
from app.services.nutrition_calculator import NutritionCalculator

router = APIRouter()

@router.get("", response_model=UserProfileResponse)
@router.get("/", response_model=UserProfileResponse)
def get_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
        
    latest_stat = db.query(BodyStat).filter(BodyStat.user_id == current_user.id).order_by(BodyStat.recorded_at.desc()).first()
    
    response = UserProfileResponse.model_validate(profile)
    response.weight = latest_stat.weight if latest_stat else None
    
    return response

@router.post("", response_model=UserProfileResponse)
@router.post("/", response_model=UserProfileResponse)
def update_profile(
    profile_data: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)
        
    profile.gender = profile_data.gender or profile.gender
    profile.age = profile_data.age or profile.age
    profile.height = profile_data.height or profile.height
    profile.activity_level = profile_data.activity_level or profile.activity_level
    profile.goal = profile_data.goal or profile.goal
    profile.diet_preference = profile_data.diet_preference or profile.diet_preference
    profile.training_days = profile_data.training_days or profile.training_days

    if profile_data.allergens is not None:
        profile.allergens = profile_data.allergens
    if profile_data.disliked_foods is not None:
        profile.disliked_foods = profile_data.disliked_foods
    if profile_data.favorite_foods is not None:
        profile.favorite_foods = profile_data.favorite_foods
    if profile_data.meals_count is not None:
        profile.meals_count = profile_data.meals_count
    if profile_data.meals_distribution is not None:
        profile.meals_distribution = profile_data.meals_distribution

    # Update BodyStat if weight provided
    if profile_data.weight is not None:
        today = date.today()
        stat = db.query(BodyStat).filter(
            BodyStat.user_id == current_user.id,
            BodyStat.recorded_at == today
        ).first()
        
        if stat:
            stat.weight = profile_data.weight
        else:
            stat = BodyStat(user_id=current_user.id, weight=profile_data.weight, recorded_at=today)
            db.add(stat)

    db.commit()
    db.refresh(profile)
    
    # Calculate macros automatically!
    try:
        calculator = NutritionCalculator(db, current_user.id)
        calculator.calculate_macros()
    except Exception as e:
        print(f"Warning: Could not calculate macros yet: {str(e)}")

    latest_stat = db.query(BodyStat).filter(BodyStat.user_id == current_user.id).order_by(BodyStat.recorded_at.desc()).first()
    response = UserProfileResponse.model_validate(profile)
    response.weight = latest_stat.weight if latest_stat else None
    
    return response
