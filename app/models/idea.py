from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, TYPE_CHECKING
from datetime import datetime
import uuid
from enum import Enum

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.todo import TodoList

class IdeaStatus(str, Enum):
    NEW = "new"
    CONSIDERED = "considered"
    CONVERTED = "converted"
    DISCARDED = "discarded"

class Idea(SQLModel, table=True):
    __tablename__ = "ideas"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    title: str = Field(max_length=200)
    description: Optional[str] = Field(default=None)
    status: IdeaStatus = Field(default=IdeaStatus.NEW)
    category: Optional[str] = Field(default=None, max_length=100)
    user_id: uuid.UUID = Field(foreign_key="users.id")
    converted_to_list_id: Optional[uuid.UUID] = Field(default=None, foreign_key="todo_lists.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    user: "User" = Relationship(back_populates="ideas")
    converted_list: Optional["TodoList"] = Relationship()