from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select, func
from fastapi import HTTPException, status
from datetime import datetime
from typing import Optional, List
import uuid

from app.models.idea import Idea, IdeaStatus
from app.models.todo import TodoList, TodoItem
from app.models.user import User
from app.schemas.idea import IdeaCreate, IdeaUpdate, IdeaConvertRequest

class IdeaService:
    def __init__(self, db: AsyncSession, current_user: User):
        self.db = db
        self.current_user = current_user
    
    async def create_idea(self, idea_data: IdeaCreate) -> Idea:
        """Create a new idea"""
        idea = Idea(
            **idea_data.model_dump(),
            user_id=self.current_user.id
        )
        
        self.db.add(idea)
        await self.db.commit()
        await self.db.refresh(idea)
        
        return idea
    
    async def get_ideas(
        self, 
        status: Optional[IdeaStatus] = None, 
        category: Optional[str] = None
    ) -> List[Idea]:
        """Get ideas with filters"""
        query = select(Idea).where(Idea.user_id == self.current_user.id)
        
        if status:
            query = query.where(Idea.status == status)
        
        if category:
            query = query.where(Idea.category == category)
        
        query = query.order_by(Idea.created_at.desc())
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def get_idea(self, idea_id: uuid.UUID) -> Idea:
        """Get a specific idea"""
        result = await self.db.execute(
            select(Idea).where(
                Idea.id == idea_id,
                Idea.user_id == self.current_user.id
            )
        )
        idea = result.scalar_one_or_none()
        
        if not idea:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Idea not found"
            )
        
        return idea
    
    async def update_idea(self, idea_id: uuid.UUID, idea_data: IdeaUpdate) -> Idea:
        """Update an idea"""
        idea = await self.get_idea(idea_id)
        
        update_data = idea_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(idea, field, value)
        
        idea.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(idea)
        
        return idea
    
    async def delete_idea(self, idea_id: uuid.UUID):
        """Delete an idea"""
        idea = await self.get_idea(idea_id)
        
        await self.db.delete(idea)
        await self.db.commit()
        
        return {"message": "Idea deleted successfully"}
    
    async def convert_to_todo(self, idea_id: uuid.UUID, convert_data: IdeaConvertRequest) -> Idea:
        """Convert an idea to a todo list"""
        idea = await self.get_idea(idea_id)
        
        # Create a new todo list from the idea
        todo_list = TodoList(
            title=convert_data.list_title,
            description=idea.description,
            user_id=self.current_user.id
        )
        
        self.db.add(todo_list)
        await self.db.flush()
        
        # Create a todo item from the idea
        todo_item = TodoItem(
            title=idea.title,
            description=idea.description,
            list_id=todo_list.id
        )
        
        self.db.add(todo_item)
        
        # Update idea status
        idea.status = IdeaStatus.CONVERTED
        idea.converted_to_list_id = todo_list.id
        idea.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(idea)
        
        return idea
    
    async def get_categories(self) -> List[str]:
        """Get all unique categories"""
        result = await self.db.execute(
            select(Idea.category)
            .where(Idea.user_id == self.current_user.id)
            .where(Idea.category.isnot(None))
            .distinct()
        )
        categories = result.scalars().all()
        return [cat for cat in categories if cat]