from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List
from datetime import datetime
import uuid
from app.models.todo import Priority, TodoStatus

class AttachmentBase(BaseModel):
    filename: str
    file_size: int
    mime_type: str

class AttachmentResponse(AttachmentBase):
    id: uuid.UUID
    file_path: str
    uploaded_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class TodoItemBase(BaseModel):
    title: str = Field(max_length=200)
    description: Optional[str] = None
    priority: Priority = Priority.MEDIUM
    due_date: Optional[datetime] = None
    reminder_date: Optional[datetime] = None
    order_index: int = 0

class TodoItemCreate(TodoItemBase):
    pass

class TodoItemUpdate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = None
    status: Optional[TodoStatus] = None
    priority: Optional[Priority] = None
    due_date: Optional[datetime] = None
    reminder_date: Optional[datetime] = None
    order_index: Optional[int] = None

class TodoItemResponse(TodoItemBase):
    id: uuid.UUID
    status: TodoStatus
    completed_at: Optional[datetime] = None
    list_id: uuid.UUID
    parent_item_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime
    attachments: List[AttachmentResponse] = []
    subtasks: List["TodoItemResponse"] = []
    
    model_config = ConfigDict(from_attributes=True)

class TodoListBase(BaseModel):
    title: str = Field(max_length=200)
    description: Optional[str] = None
    color: Optional[str] = Field(default="#ffffff", max_length=7)

class TodoListCreate(TodoListBase):
    pass

class TodoListUpdate(TodoListBase):
    title: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = None

# Schema for list WITHOUT items (for collection endpoints)
class TodoListResponse(TodoListBase):
    id: uuid.UUID
    user_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

# Schema for list WITH items (for detail endpoint)
class TodoListWithItemsResponse(TodoListResponse):
    items: List[TodoItemResponse] = []

# Update forward references
TodoItemResponse.model_rebuild()