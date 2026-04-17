from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List, TYPE_CHECKING
from datetime import datetime
import uuid

if TYPE_CHECKING:
    from app.models.todo import TodoList, TodoItem, Attachment
    from app.models.idea import Idea
    from app.models.notification import Notification

class User(SQLModel, table=True):
    __tablename__ = "users"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    email: str = Field(unique=True, index=True, max_length=255)
    hashed_password: str = Field(max_length=255)
    full_name: Optional[str] = Field(default=None, max_length=255)
    is_active: bool = Field(default=True)
    is_verified: bool = Field(default=False)
    verification_token: Optional[str] = Field(default=None, max_length=255)
    verification_token_expires: Optional[datetime] = Field(default=None)
    reset_password_token: Optional[str] = Field(default=None, max_length=255)
    reset_password_expires: Optional[datetime] = Field(default=None)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    todo_lists: List["TodoList"] = Relationship(back_populates="owner")
    ideas: List["Idea"] = Relationship(back_populates="user")
    notifications: List["Notification"] = Relationship(back_populates="user")
    refresh_tokens: List["RefreshToken"] = Relationship(back_populates="user")

class RefreshToken(SQLModel, table=True):
    __tablename__ = "refresh_tokens"
    
    id: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)
    token: str = Field(unique=True, index=True, max_length=500)
    user_id: uuid.UUID = Field(foreign_key="users.id")
    expires_at: datetime
    revoked: bool = Field(default=False)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Relationships
    user: User = Relationship(back_populates="refresh_tokens")