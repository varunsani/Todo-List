from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import Optional, List
import uuid

from app.core.database import get_db
from app.schemas.idea import (
    IdeaCreate, IdeaUpdate, IdeaResponse, IdeaConvertRequest
)
from app.services.idea import IdeaService
from app.auth.dependencies import get_current_verified_user
from app.models.user import User
from app.models.idea import IdeaStatus

router = APIRouter(prefix="/ideas", tags=["Ideas"])

@router.post("/", response_model=IdeaResponse, status_code=status.HTTP_201_CREATED)
async def create_idea(
    idea_data: IdeaCreate,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new idea"""
    service = IdeaService(db, current_user)
    return await service.create_idea(idea_data)

@router.get("/", response_model=List[IdeaResponse])
async def get_ideas(
    status: Optional[IdeaStatus] = Query(None, description="Filter by status"),
    category: Optional[str] = Query(None, description="Filter by category"),
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all ideas for current user"""
    service = IdeaService(db, current_user)
    return await service.get_ideas(status, category)

@router.get("/{idea_id}", response_model=IdeaResponse)
async def get_idea(
    idea_id: uuid.UUID,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific idea"""
    service = IdeaService(db, current_user)
    return await service.get_idea(idea_id)

@router.put("/{idea_id}", response_model=IdeaResponse)
async def update_idea(
    idea_id: uuid.UUID,
    idea_data: IdeaUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Update an idea"""
    service = IdeaService(db, current_user)
    return await service.update_idea(idea_id, idea_data)

@router.delete("/{idea_id}")
async def delete_idea(
    idea_id: uuid.UUID,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete an idea"""
    service = IdeaService(db, current_user)
    return await service.delete_idea(idea_id)

@router.post("/{idea_id}/convert", response_model=IdeaResponse)
async def convert_idea_to_todo(
    idea_id: uuid.UUID,
    convert_data: IdeaConvertRequest,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Convert an idea to a todo list"""
    service = IdeaService(db, current_user)
    return await service.convert_to_todo(idea_id, convert_data)

@router.get("/categories/all", response_model=List[str])
async def get_categories(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all unique categories used by user"""
    service = IdeaService(db, current_user)
    return await service.get_categories()