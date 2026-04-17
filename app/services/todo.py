from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from sqlalchemy.orm import selectinload  # Add this import
from fastapi import HTTPException, status, UploadFile
from datetime import datetime, timedelta
import uuid
import os
import shutil
from typing import Optional, List

from app.models.todo import TodoList, TodoItem, Attachment, TodoStatus, Priority
from app.models.user import User
from app.schemas.todo import TodoListCreate, TodoListUpdate, TodoItemCreate, TodoItemUpdate
from app.core.config import settings

class TodoService:
    def __init__(self, db: AsyncSession, current_user: User):
        self.db = db
        self.current_user = current_user
    
    async def create_list(self, list_data: TodoListCreate) -> TodoList:
        """Create a new todo list"""
        todo_list = TodoList(
            **list_data.model_dump(),
            user_id=self.current_user.id
        )
        
        self.db.add(todo_list)
        await self.db.commit()
        await self.db.refresh(todo_list)
        
        return todo_list
    
    async def get_lists(self, include_archived: bool = False) -> List[TodoList]:
        """Get all todo lists for current user"""
        query = select(TodoList).where(TodoList.user_id == self.current_user.id)
        
        # Eager load items and their attachments to prevent lazy loading issues
        query = query.options(
            selectinload(TodoList.items).selectinload(TodoItem.attachments)
        )
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_list(self, list_id: uuid.UUID) -> TodoList:
        """Get a specific list with items"""
        query = select(TodoList).where(
            TodoList.id == list_id,
            TodoList.user_id == self.current_user.id
        ).options(
            selectinload(TodoList.items).selectinload(TodoItem.attachments)
        )
        
        result = await self.db.execute(query)
        todo_list = result.scalar_one_or_none()
        
        if not todo_list:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo list not found"
            )
        
        return todo_list
    
    async def update_list(self, list_id: uuid.UUID, list_data: TodoListUpdate) -> TodoList:
        """Update a todo list"""
        todo_list = await self.get_list(list_id)
        
        update_data = list_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(todo_list, field, value)
        
        todo_list.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(todo_list)
        
        return todo_list
    
    async def delete_list(self, list_id: uuid.UUID, permanent: bool = False):
        """Delete or soft delete a todo list"""
        # Get list with items and attachments loaded
        query = select(TodoList).where(
            TodoList.id == list_id,
            TodoList.user_id == self.current_user.id
        ).options(
            selectinload(TodoList.items).selectinload(TodoItem.attachments)
        )
        
        result = await self.db.execute(query)
        todo_list = result.scalar_one_or_none()
        
        if not todo_list:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo list not found"
            )
        
        if permanent:
            # Permanently delete all attachments first
            for item in todo_list.items:
                for attachment in item.attachments:
                    if os.path.exists(attachment.file_path):
                        os.remove(attachment.file_path)
            
            await self.db.delete(todo_list)
        else:
            # Soft delete - mark all items as deleted
            for item in todo_list.items:
                if item.status != TodoStatus.DELETED:
                    item.status = TodoStatus.DELETED
                    item.deleted_at = datetime.utcnow()
        
        await self.db.commit()
        
        return {"message": "List deleted successfully"}
    
    async def create_item(self, list_id: uuid.UUID, item_data: TodoItemCreate) -> TodoItem:
        """Create a new todo item"""
        # Verify list exists and belongs to user
        await self.get_list(list_id)
        
        todo_item = TodoItem(
            **item_data.model_dump(),
            list_id=list_id
        )
        
        self.db.add(todo_item)
        await self.db.commit()
        await self.db.refresh(todo_item)
        
        # ✅ FIX: Eagerly load attachments before returning
        # This prevents the MissingGreenlet error when serializing the response
        query = select(TodoItem).where(
            TodoItem.id == todo_item.id
        ).options(
            selectinload(TodoItem.attachments)
        )
        
        result = await self.db.execute(query)
        todo_item_with_attachments = result.scalar_one()
        
        return todo_item_with_attachments
    
    async def get_items(
        self,
        list_id: Optional[uuid.UUID] = None,
        status: Optional[TodoStatus] = None,
        priority: Optional[Priority] = None,
        include_deleted: bool = False
    ) -> List[TodoItem]:
        """Get todo items with filters"""
        query = select(TodoItem).where(TodoItem.list.has(user_id=self.current_user.id))
        
        # ✅ Eager load attachments to prevent lazy loading issues
        query = query.options(selectinload(TodoItem.attachments))
        
        if list_id:
            query = query.where(TodoItem.list_id == list_id)
        
        if status:
            query = query.where(TodoItem.status == status)
        
        if priority:
            query = query.where(TodoItem.priority == priority)
        
        if not include_deleted:
            query = query.where(TodoItem.status != TodoStatus.DELETED)
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_item(self, item_id: uuid.UUID) -> TodoItem:
        """Get a specific todo item"""
        query = select(TodoItem).where(
            TodoItem.id == item_id,
            TodoItem.list.has(user_id=self.current_user.id)
        ).options(
            selectinload(TodoItem.attachments)  # ✅ Eager load attachments
        )
        
        result = await self.db.execute(query)
        todo_item = result.scalar_one_or_none()
        
        if not todo_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo item not found"
            )
        
        return todo_item
    
    async def update_item(self, item_id: uuid.UUID, item_data: TodoItemUpdate) -> TodoItem:
        """Update a todo item"""
        todo_item = await self.get_item(item_id)
        
        update_data = item_data.model_dump(exclude_unset=True)
        
        # Handle status change to completed
        if "status" in update_data and update_data["status"] == TodoStatus.COMPLETED:
            update_data["completed_at"] = datetime.utcnow()
        elif "status" in update_data and update_data["status"] != TodoStatus.COMPLETED:
            update_data["completed_at"] = None
        
        for field, value in update_data.items():
            setattr(todo_item, field, value)
        
        todo_item.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(todo_item)
        
        # ✅ Reload with attachments after update
        query = select(TodoItem).where(
            TodoItem.id == item_id
        ).options(
            selectinload(TodoItem.attachments)
        )
        
        result = await self.db.execute(query)
        todo_item_with_attachments = result.scalar_one()
        
        return todo_item_with_attachments
    
    async def delete_item(self, item_id: uuid.UUID, permanent: bool = False):
        """Delete or soft delete a todo item"""
        # Get item with attachments loaded
        query = select(TodoItem).where(
            TodoItem.id == item_id,
            TodoItem.list.has(user_id=self.current_user.id)
        ).options(
            selectinload(TodoItem.attachments)
        )
        
        result = await self.db.execute(query)
        todo_item = result.scalar_one_or_none()
        
        if not todo_item:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Todo item not found"
            )
        
        if permanent:
            # Delete attachments from disk
            for attachment in todo_item.attachments:
                if os.path.exists(attachment.file_path):
                    os.remove(attachment.file_path)
            
            await self.db.delete(todo_item)
        else:
            # Soft delete
            todo_item.status = TodoStatus.DELETED
            todo_item.deleted_at = datetime.utcnow()
        
        await self.db.commit()
        
        return {"message": "Item deleted successfully"}
    
    async def restore_item(self, item_id: uuid.UUID) -> TodoItem:
        """Restore a soft-deleted item"""
        todo_item = await self.get_item(item_id)
        
        if todo_item.status != TodoStatus.DELETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Item is not deleted"
            )
        
        todo_item.status = TodoStatus.PENDING
        todo_item.deleted_at = None
        todo_item.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(todo_item)
        
        # ✅ Reload with attachments after restore
        query = select(TodoItem).where(
            TodoItem.id == item_id
        ).options(
            selectinload(TodoItem.attachments)
        )
        
        result = await self.db.execute(query)
        todo_item_with_attachments = result.scalar_one()
        
        return todo_item_with_attachments
    
    async def add_attachment(self, item_id: uuid.UUID, file: UploadFile) -> Attachment:
        """Add an attachment to a todo item"""
        todo_item = await self.get_item(item_id)
        
        # Validate file size
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        
        if file_size > settings.MAX_UPLOAD_SIZE:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE} bytes"
            )
        
        # Validate file extension
        file_extension = os.path.splitext(file.filename)[1].lower()
        if file_extension not in settings.ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File type not allowed. Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}"
            )
        
        # Save file
        file_path = os.path.join(
            settings.UPLOAD_DIR,
            f"{uuid.uuid4()}_{file.filename}"
        )
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        # Create attachment record
        attachment = Attachment(
            filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            mime_type=file.content_type or "application/octet-stream",
            todo_item_id=item_id
        )
        
        self.db.add(attachment)
        await self.db.commit()
        await self.db.refresh(attachment)
        
        return attachment
    
    async def remove_attachment(self, attachment_id: uuid.UUID):
        """Remove an attachment"""
        result = await self.db.execute(
            select(Attachment).where(
                Attachment.id == attachment_id,
                Attachment.todo_item.has(list.has(user_id=self.current_user.id))
            )
        )
        attachment = result.scalar_one_or_none()
        
        if not attachment:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Attachment not found"
            )
        
        # Delete file from disk
        if os.path.exists(attachment.file_path):
            os.remove(attachment.file_path)
        
        await self.db.delete(attachment)
        await self.db.commit()
        
        return {"message": "Attachment removed successfully"}
    
    async def get_today_items(self) -> List[TodoItem]:
        """Get items due today"""
        today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start.replace(hour=23, minute=59, second=59)
        
        query = select(TodoItem).where(
            TodoItem.list.has(user_id=self.current_user.id),
            TodoItem.due_date.between(today_start, today_end),
            TodoItem.status != TodoStatus.COMPLETED,
            TodoItem.status != TodoStatus.DELETED
        ).options(
            selectinload(TodoItem.attachments)  # ✅ Eager load attachments
        )
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_upcoming_items(self, days: int = 7) -> List[TodoItem]:
        """Get upcoming items for next N days"""
        now = datetime.utcnow()
        future = now + timedelta(days=days)
        
        query = select(TodoItem).where(
            TodoItem.list.has(user_id=self.current_user.id),
            TodoItem.due_date.between(now, future),
            TodoItem.status != TodoStatus.COMPLETED,
            TodoItem.status != TodoStatus.DELETED
        ).order_by(TodoItem.due_date).options(
            selectinload(TodoItem.attachments)  # ✅ Eager load attachments
        )
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_overdue_items(self) -> List[TodoItem]:
        """Get overdue items"""
        now = datetime.utcnow()
        
        query = select(TodoItem).where(
            TodoItem.list.has(user_id=self.current_user.id),
            TodoItem.due_date < now,
            TodoItem.status != TodoStatus.COMPLETED,
            TodoItem.status != TodoStatus.DELETED
        ).order_by(TodoItem.due_date).options(
            selectinload(TodoItem.attachments)  # ✅ Eager load attachments
        )
        
        result = await self.db.execute(query)
        return result.scalars().all()