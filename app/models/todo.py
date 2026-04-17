from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime
import uuid
from enum import Enum

if TYPE_CHECKING:
    from app.models.user import User

class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"

class TodoStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    ARCHIVED = "archived"
    DELETED = "deleted"

class TodoList(SQLModel, table=True):
    __tablename__ = "todo_lists"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    title: str = Field(max_length=200)
    description: Optional[str] = Field(default=None)
    color: Optional[str] = Field(default="#ffffff", max_length=7)
    user_id: uuid.UUID = Field(foreign_key="users.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    owner: "User" = Relationship(back_populates="todo_lists")
    items: List["TodoItem"] = Relationship(back_populates="list")

class TodoItem(SQLModel, table=True):
    __tablename__ = "todo_items"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    title: str = Field(max_length=200)
    description: Optional[str] = Field(default=None)
    status: TodoStatus = Field(default=TodoStatus.PENDING)
    priority: Priority = Field(default=Priority.MEDIUM)
    due_date: Optional[datetime] = Field(default=None)
    reminder_date: Optional[datetime] = Field(default=None)
    completed_at: Optional[datetime] = Field(default=None)
    list_id: uuid.UUID = Field(foreign_key="todo_lists.id")
    parent_item_id: Optional[uuid.UUID] = Field(default=None, foreign_key="todo_items.id")
    order_index: int = Field(default=0)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    deleted_at: Optional[datetime] = Field(default=None)
    
    # Relationships - Simplified working version
    list: TodoList = Relationship(back_populates="items")
    attachments: List["Attachment"] = Relationship(back_populates="todo_item")

class Attachment(SQLModel, table=True):
    __tablename__ = "attachments"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    filename: str = Field(max_length=255)
    file_path: str = Field(max_length=500)
    file_size: int
    mime_type: str = Field(max_length=100)
    todo_item_id: uuid.UUID = Field(foreign_key="todo_items.id")
    uploaded_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    todo_item: TodoItem = Relationship(back_populates="attachments")