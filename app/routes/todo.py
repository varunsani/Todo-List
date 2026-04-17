from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import Optional, List
import uuid

from app.core.database import get_db
from app.schemas.todo import (
    TodoListCreate, TodoListUpdate, TodoListResponse, TodoListWithItemsResponse,
    TodoItemCreate, TodoItemUpdate, TodoItemResponse,
    AttachmentResponse
)
from app.services.todo import TodoService
from app.auth.dependencies import get_current_verified_user
from app.models.user import User
from app.models.todo import TodoStatus, Priority

router = APIRouter(prefix="/todos", tags=["Todos"])

@router.post("/lists", response_model=TodoListResponse, status_code=status.HTTP_201_CREATED)
async def create_list(
    list_data: TodoListCreate,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new todo list"""
    service = TodoService(db, current_user)
    return await service.create_list(list_data)

@router.get("/lists", response_model=List[TodoListResponse])
async def get_lists(
    include_archived: bool = Query(False, description="Include archived lists"),
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all todo lists for current user (items not included for performance)"""
    service = TodoService(db, current_user)
    return await service.get_lists(include_archived)

@router.get("/lists/{list_id}", response_model=TodoListWithItemsResponse)
async def get_list(
    list_id: uuid.UUID,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific todo list with all its items"""
    service = TodoService(db, current_user)
    return await service.get_list(list_id)

@router.put("/lists/{list_id}", response_model=TodoListResponse)
async def update_list(
    list_id: uuid.UUID,
    list_data: TodoListUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a todo list"""
    service = TodoService(db, current_user)
    return await service.update_list(list_id, list_data)

@router.delete("/lists/{list_id}")
async def delete_list(
    list_id: uuid.UUID,
    permanent: bool = Query(False, description="Permanently delete"),
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a todo list (soft delete by default)"""
    service = TodoService(db, current_user)
    return await service.delete_list(list_id, permanent)

@router.post("/items", response_model=TodoItemResponse, status_code=status.HTTP_201_CREATED)
async def create_item(
    list_id: uuid.UUID = Query(..., description="List ID to add item to"),
    item_data: TodoItemCreate = None,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new todo item"""
    service = TodoService(db, current_user)
    return await service.create_item(list_id, item_data)

@router.get("/items", response_model=List[TodoItemResponse])
async def get_items(
    list_id: Optional[uuid.UUID] = Query(None, description="Filter by list ID"),
    status: Optional[TodoStatus] = Query(None, description="Filter by status"),
    priority: Optional[Priority] = Query(None, description="Filter by priority"),
    include_deleted: bool = Query(False, description="Include deleted items"),
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get todo items with filters"""
    service = TodoService(db, current_user)
    return await service.get_items(list_id, status, priority, include_deleted)

@router.get("/items/{item_id}", response_model=TodoItemResponse)
async def get_item(
    item_id: uuid.UUID,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific todo item"""
    service = TodoService(db, current_user)
    return await service.get_item(item_id)

@router.put("/items/{item_id}", response_model=TodoItemResponse)
async def update_item(
    item_id: uuid.UUID,
    item_data: TodoItemUpdate,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Update a todo item"""
    service = TodoService(db, current_user)
    return await service.update_item(item_id, item_data)

@router.delete("/items/{item_id}")
async def delete_item(
    item_id: uuid.UUID,
    permanent: bool = Query(False, description="Permanently delete"),
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a todo item (soft delete by default)"""
    service = TodoService(db, current_user)
    return await service.delete_item(item_id, permanent)

@router.post("/items/{item_id}/restore", response_model=TodoItemResponse)
async def restore_item(
    item_id: uuid.UUID,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Restore a soft-deleted todo item"""
    service = TodoService(db, current_user)
    return await service.restore_item(item_id)

@router.post("/items/{item_id}/attachments", response_model=AttachmentResponse)
async def add_attachment(
    item_id: uuid.UUID,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Add an attachment to a todo item"""
    service = TodoService(db, current_user)
    return await service.add_attachment(item_id, file)

@router.delete("/attachments/{attachment_id}")
async def remove_attachment(
    attachment_id: uuid.UUID,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Remove an attachment"""
    service = TodoService(db, current_user)
    return await service.remove_attachment(attachment_id)

@router.get("/views/today", response_model=List[TodoItemResponse])
async def get_today_tasks(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get tasks due today"""
    service = TodoService(db, current_user)
    return await service.get_today_items()

@router.get("/views/upcoming", response_model=List[TodoItemResponse])
async def get_upcoming_tasks(
    days: int = Query(7, description="Number of days to look ahead"),
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get upcoming tasks for next N days"""
    service = TodoService(db, current_user)
    return await service.get_upcoming_items(days)

@router.get("/views/overdue", response_model=List[TodoItemResponse])
async def get_overdue_tasks(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get overdue tasks"""
    service = TodoService(db, current_user)
    return await service.get_overdue_items()