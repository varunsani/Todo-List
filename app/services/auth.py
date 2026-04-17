from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from fastapi import BackgroundTasks, HTTPException, status
from datetime import datetime
import uuid

from app.models.user import User, RefreshToken
from app.schemas.auth import UserCreate, UserUpdate
from app.auth.security import (
    verify_password, get_password_hash, create_access_token,
    create_refresh_token, generate_verification_token, generate_reset_token
)
from app.auth.email import send_verification_email, send_password_reset_email

class AuthService:
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def register_user(self, user_data: UserCreate, background_tasks: BackgroundTasks) -> User:
        """Register a new user"""
        # Check if user exists
        result = await self.db.execute(
            select(User).where(User.email == user_data.email)
        )
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Create new user
        verification_token, token_expires = generate_verification_token()
        user = User(
            email=user_data.email,
            full_name=user_data.full_name,
            hashed_password=get_password_hash(user_data.password),
            verification_token=verification_token,
            verification_token_expires=token_expires
        )
        
        self.db.add(user)
        await self.db.commit()
        await self.db.refresh(user)
        
        # Send verification email
        await send_verification_email(user.email, verification_token, background_tasks)
        
        return user
    
    async def verify_email(self, token: str) -> User:
        """Verify user's email"""
        result = await self.db.execute(
            select(User).where(
                User.verification_token == token,
                User.verification_token_expires > datetime.utcnow()
            )
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired verification token"
            )
        
        user.is_verified = True
        user.verification_token = None
        user.verification_token_expires = None
        user.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(user)
        
        return user
    
    async def authenticate_user(self, email: str, password: str) -> User:
        """Authenticate user with email and password"""
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password"
            )
        
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Account is disabled"
            )
        
        # Check if email is verified
        if not user.is_verified:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Email not verified. Please check your email for verification link."
            )
        
        return user
    
    async def create_tokens(self, user: User) -> dict:
        """Create access and refresh tokens"""
        access_token = create_access_token(data={"sub": str(user.id)})
        # FIXED: Removed the data parameter - create_refresh_token() takes no arguments
        refresh_token, expires_at = create_refresh_token()
        
        # Store refresh token
        db_refresh_token = RefreshToken(
            token=refresh_token,
            user_id=user.id,
            expires_at=expires_at
        )
        self.db.add(db_refresh_token)
        await self.db.commit()
        
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer"
        }
    
    async def refresh_access_token(self, refresh_token: str) -> dict:
        """Get new access token using refresh token"""
        result = await self.db.execute(
            select(RefreshToken).where(
                RefreshToken.token == refresh_token,
                RefreshToken.revoked == False,
                RefreshToken.expires_at > datetime.utcnow()
            )
        )
        token = result.scalar_one_or_none()
        
        if not token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token"
            )
        
        user_result = await self.db.execute(select(User).where(User.id == token.user_id))
        user = user_result.scalar_one_or_none()
        
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        access_token = create_access_token(data={"sub": str(user.id)})
        return {"access_token": access_token}
    
    async def logout(self, refresh_token: str):
        """Revoke refresh token"""
        result = await self.db.execute(
            select(RefreshToken).where(RefreshToken.token == refresh_token)
        )
        token = result.scalar_one_or_none()
        
        if token:
            token.revoked = True
            await self.db.commit()
        
        return {"message": "Successfully logged out"}
    
    async def forgot_password(self, email: str, background_tasks: BackgroundTasks):
        """Send password reset email"""
        result = await self.db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()
        
        if user:
            reset_token, expires_at = generate_reset_token()
            user.reset_password_token = reset_token
            user.reset_password_expires = expires_at
            user.updated_at = datetime.utcnow()
            
            await self.db.commit()
            await send_password_reset_email(email, reset_token, background_tasks)
        
        # Always return success to prevent email enumeration
        return {"message": "If email exists, reset link has been sent"}
    
    async def reset_password(self, token: str, new_password: str):
        """Reset user's password"""
        result = await self.db.execute(
            select(User).where(
                User.reset_password_token == token,
                User.reset_password_expires > datetime.utcnow()
            )
        )
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token"
            )
        
        user.hashed_password = get_password_hash(new_password)
        user.reset_password_token = None
        user.reset_password_expires = None
        user.updated_at = datetime.utcnow()
        
        await self.db.commit()
        
        return {"message": "Password successfully reset"}
    
    async def get_user(self, user_id: uuid.UUID) -> User:
        """Get user by ID"""
        result = await self.db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return user
    
    async def update_user(self, user_id: uuid.UUID, user_data: UserUpdate) -> User:
        """Update user information"""
        user = await self.get_user(user_id)
        
        if user_data.full_name is not None:
            user.full_name = user_data.full_name
        
        if user_data.password:
            user.hashed_password = get_password_hash(user_data.password)
        
        user.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(user)
        
        return user