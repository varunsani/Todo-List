from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, status, Query
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import List, Optional
import uuid

from app.core.database import get_db
from app.schemas.notification import (
    NotificationResponse, NotificationUpdate, NotificationPreferences
)
from app.services.notification import NotificationService
from app.auth.dependencies import get_current_verified_user
from app.models.user import User

router = APIRouter(prefix="/notifications", tags=["Notifications"])

@router.get("/", response_model=List[NotificationResponse])
async def get_notifications(
    unread_only: bool = Query(False, description="Get only unread notifications"),
    limit: int = Query(50, ge=1, le=100, description="Number of notifications to return"),
    offset: int = Query(0, ge=0, description="Number of notifications to skip"),
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's notifications"""
    service = NotificationService(db, current_user)
    return await service.get_notifications(unread_only, limit, offset)

@router.get("/unread-count", response_model=dict)
async def get_unread_count(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get count of unread notifications"""
    service = NotificationService(db, current_user)
    count = await service.get_unread_count()
    return {"unread_count": count}

@router.patch("/{notification_id}/read", response_model=NotificationResponse)
async def mark_as_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark a specific notification as read"""
    service = NotificationService(db, current_user)
    return await service.mark_as_read(notification_id)

@router.patch("/read-all")
async def mark_all_as_read(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Mark all notifications as read"""
    service = NotificationService(db, current_user)
    await service.mark_all_as_read()
    return {"message": "All notifications marked as read"}

@router.delete("/{notification_id}")
async def delete_notification(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a notification"""
    service = NotificationService(db, current_user)
    await service.delete_notification(notification_id)
    return {"message": "Notification deleted successfully"}

@router.get("/preferences", response_model=NotificationPreferences)
async def get_preferences(
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's notification preferences"""
    service = NotificationService(db, current_user)
    return await service.get_preferences()

@router.put("/preferences", response_model=NotificationPreferences)
async def update_preferences(
    preferences: NotificationPreferences,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Update user's notification preferences"""
    service = NotificationService(db, current_user)
    return await service.update_preferences(preferences)

@router.post("/check-reminders")
async def check_reminders(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_verified_user),
    db: AsyncSession = Depends(get_db)
):
    """Manually trigger reminder checks"""
    service = NotificationService(db, current_user)
    notifications = await service.check_and_send_reminders(background_tasks)
    return {"message": f"Sent {len(notifications)} reminders"}