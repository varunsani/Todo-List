from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, func, update
from fastapi import HTTPException, status, BackgroundTasks
from datetime import datetime, timedelta
from typing import Optional, List
import uuid

from app.models.notification import Notification, NotificationType
from app.models.todo import TodoItem, TodoStatus
from app.models.user import User
from app.schemas.notification import NotificationPreferences
from app.auth.email import send_task_reminder_email

class NotificationService:
    def __init__(self, db: AsyncSession, current_user: User):
        self.db = db
        self.current_user = current_user
    
    async def create_notification(
        self,
        title: str,
        message: str,
        notification_type: NotificationType,
        related_item_id: Optional[uuid.UUID] = None
    ) -> Notification:
        """Create a new notification for the user"""
        notification = Notification(
            title=title,
            message=message,
            type=notification_type,
            user_id=self.current_user.id,
            related_item_id=related_item_id
        )
        
        self.db.add(notification)
        await self.db.commit()
        await self.db.refresh(notification)
        
        return notification
    
    async def get_notifications(
        self, 
        unread_only: bool = False,
        limit: int = 50,
        offset: int = 0
    ) -> List[Notification]:
        """Get user's notifications"""
        query = select(Notification).where(
            Notification.user_id == self.current_user.id
        )
        
        if unread_only:
            query = query.where(Notification.is_read == False)
        
        query = query.order_by(Notification.created_at.desc())
        query = query.offset(offset).limit(limit)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_unread_count(self) -> int:
        """Get count of unread notifications"""
        result = await self.db.execute(
            select(func.count()).where(
                Notification.user_id == self.current_user.id,
                Notification.is_read == False
            )
        )
        return result.scalar()
    
    async def mark_as_read(self, notification_id: uuid.UUID) -> Notification:
        """Mark a notification as read"""
        result = await self.db.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == self.current_user.id
            )
        )
        notification = result.scalar_one_or_none()
        
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found"
            )
        
        notification.is_read = True
        await self.db.commit()
        await self.db.refresh(notification)
        
        return notification
    
    async def mark_all_as_read(self):
        """Mark all notifications as read"""
        await self.db.execute(
            update(Notification)
            .where(Notification.user_id == self.current_user.id)
            .values(is_read=True)
        )
        await self.db.commit()
    
    async def delete_notification(self, notification_id: uuid.UUID):
        """Delete a notification"""
        result = await self.db.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.user_id == self.current_user.id
            )
        )
        notification = result.scalar_one_or_none()
        
        if not notification:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Notification not found"
            )
        
        await self.db.delete(notification)
        await self.db.commit()
    
    async def get_preferences(self) -> NotificationPreferences:
        """Get user's notification preferences"""
        # Store preferences in user model or separate table
        return NotificationPreferences()
    
    async def update_preferences(self, preferences: NotificationPreferences) -> NotificationPreferences:
        """Update user's notification preferences"""
        return preferences
    
    async def check_and_send_reminders(self, background_tasks: BackgroundTasks):
        """Check for tasks that need reminders and send notifications"""
        now = datetime.utcnow()
        reminder_window = now + timedelta(hours=1)
        
        result = await self.db.execute(
            select(TodoItem).where(
                TodoItem.reminder_date <= reminder_window,
                TodoItem.reminder_date >= now,
                TodoItem.status == TodoStatus.PENDING,
                TodoItem.list.has(user_id=self.current_user.id)
            )
        )
        tasks = result.scalars().all()
        
        notifications = []
        for task in tasks:
            notification = await self.create_notification(
                title="Task Reminder",
                message=f"Task '{task.title}' is due soon!",
                notification_type=NotificationType.REMINDER,
                related_item_id=task.id
            )
            notifications.append(notification)
            
            preferences = await self.get_preferences()
            if preferences.email_reminders:
                await send_task_reminder_email(
                    self.current_user.email,
                    task.title,
                    task.due_date.strftime("%Y-%m-%d %H:%M") if task.due_date else "No due date",
                    background_tasks
                )
        
        return notifications