from pydantic import BaseModel, ConfigDict
from typing import Optional
from datetime import datetime
import uuid
from app.models.notification import NotificationType

class NotificationBase(BaseModel):
    title: str
    message: str
    type: NotificationType = NotificationType.SYSTEM

class NotificationResponse(NotificationBase):
    id: uuid.UUID
    is_read: bool
    user_id: uuid.UUID
    related_item_id: Optional[uuid.UUID] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class NotificationUpdate(BaseModel):
    is_read: bool = True

class NotificationPreferences(BaseModel):
    email_reminders: bool = True
    task_due_notifications: bool = True
    daily_summary: bool = False