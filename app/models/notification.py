from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from datetime import datetime
import uuid
from enum import Enum

if TYPE_CHECKING:
    from app.models.user import User

class NotificationType(str, Enum):
    REMINDER = "reminder"
    TASK_DUE = "task_due"
    TASK_OVERDUE = "task_overdue"
    SYSTEM = "system"

class Notification(SQLModel, table=True):
    __tablename__ = "notifications"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    title: str = Field(max_length=200)
    message: str
    type: NotificationType = Field(default=NotificationType.SYSTEM)
    is_read: bool = Field(default=False)
    user_id: uuid.UUID = Field(foreign_key="users.id")
    related_item_id: Optional[uuid.UUID] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    user: "User" = Relationship(back_populates="notifications")