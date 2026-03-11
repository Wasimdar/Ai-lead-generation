from sqlalchemy.orm import Session
from app.models.settings import UserSettings
from app.schemas.settings import UserSettingsUpdate

class SettingsService:
    def get_settings(self, db: Session) -> UserSettings:
        # We assume a single settings record for now. 
        # In a multi-user app, this would be filtered by user_id.
        settings = db.query(UserSettings).first()
        if not settings:
            # Create default settings if none exist
            settings = UserSettings()
            db.add(settings)
            db.commit()
            db.refresh(settings)
        return settings

    def update_settings(self, db: Session, settings_update: UserSettingsUpdate) -> UserSettings:
        settings = self.get_settings(db)
        
        update_data = settings_update.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(settings, key, value)
        
        db.add(settings)
        db.commit()
        db.refresh(settings)
        return settings

settings_service = SettingsService()
