from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime
import uuid
from app.models.idea import IdeaStatus

class IdeaBase(BaseModel):
    title: str = Field(max_length=200)
    description: Optional[str] = None
    category: Optional[str] = Field(default=None, max_length=100)

class IdeaCreate(IdeaBase):
    pass

class IdeaUpdate(BaseModel):
    title: Optional[str] = Field(default=None, max_length=200)
    description: Optional[str] = None
    status: Optional[IdeaStatus] = None
    category: Optional[str] = Field(default=None, max_length=100)

class IdeaResponse(IdeaBase):
    id: uuid.UUID
    status: IdeaStatus
    user_id: uuid.UUID
    converted_to_list_id: Optional[uuid.UUID] = None
    created_at: datetime
    updated_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

class IdeaConvertRequest(BaseModel):
    list_title: str = Field(max_length=200)
    move_to_list_id: Optional[uuid.UUID] = None