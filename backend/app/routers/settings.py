from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import SettingsOut, SettingsPatch
from app.services import settings as settings_service

router = APIRouter()


@router.get("/", response_model=SettingsOut)
def get_settings(db: Session = Depends(get_db)):
    return settings_service.get_settings(db)


@router.patch("/", response_model=SettingsOut)
def patch_settings(patch: SettingsPatch, db: Session = Depends(get_db)):
    return settings_service.patch_settings(db, patch)
