from fastapi import APIRouter, Depends, BackgroundTasks, HTTPException, status
from fastapi.responses import HTMLResponse  # ADD THIS IMPORT
from sqlmodel.ext.asyncio.session import AsyncSession
from typing import Any
from app.core.database import get_db
from app.schemas.auth import (
    UserCreate, UserResponse, LoginRequest, Token,
    EmailVerificationRequest, ForgotPasswordRequest,
    ResetPasswordRequest, RefreshTokenRequest, UserUpdate
)
from app.services.auth import AuthService
from app.auth.dependencies import get_current_user, get_current_verified_user
from app.models.user import User

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Register a new user account"""
    service = AuthService(db)
    user = await service.register_user(user_data, background_tasks)
    return user

@router.post("/verify-email", response_model=UserResponse)
async def verify_email(
    verification_data: EmailVerificationRequest,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Verify user's email address"""
    service = AuthService(db)
    user = await service.verify_email(verification_data.token)
    return user

@router.get("/verify-email-page", response_class=HTMLResponse)
async def verify_email_page(
    token: str,
    db: AsyncSession = Depends(get_db)
):
    """Simple HTML page for email verification (for testing)"""
    try:
        service = AuthService(db)
        user = await service.verify_email(token)
        
        # Return success HTML page
        return HTMLResponse(content=f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Email Verified - TodoApp</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                }}
                .container {{
                    background: white;
                    padding: 40px;
                    border-radius: 10px;
                    box-shadow: 0 10px 40px rgba(0,0,0,0.1);
                    text-align: center;
                    max-width: 500px;
                }}
                .success {{
                    color: #4CAF50;
                    font-size: 64px;
                    margin-bottom: 20px;
                }}
                h1 {{ color: #333; margin-bottom: 10px; }}
                p {{ color: #666; line-height: 1.6; }}
                .email {{ 
                    background: #f5f5f5;
                    padding: 10px;
                    border-radius: 5px;
                    font-weight: bold;
                    color: #333;
                    margin: 20px 0;
                }}
                .button {{
                    display: inline-block;
                    padding: 12px 24px;
                    background-color: #4CAF50;
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                    margin-top: 20px;
                }}
                .api-link {{
                    margin-top: 20px;
                    font-size: 12px;
                    color: #999;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="success">✓</div>
                <h1>Email Verified Successfully!</h1>
                <p>Your email <span class="email">{user.email}</span> has been verified.</p>
                <p>You can now:</p>
                <ul style="text-align: left;">
                    <li>Login to your account</li>
                    <li>Create todo lists and tasks</li>
                    <li>Receive notifications</li>
                </ul>
                <a href="http://localhost:8000/docs" class="button">Go to API Docs</a>
                <div class="api-link">
                    <p>Or use Postman with these credentials:</p>
                    <code>POST /api/v1/auth/login</code><br>
                    <code>{{"email": "{user.email}", "password": "your_password"}}</code>
                </div>
            </div>
        </body>
        </html>
        """)
        
    except Exception as e:
        # Return error HTML page
        return HTMLResponse(content=f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Verification Failed - TodoApp</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    display: flex;
                    justify-content: center;
                    align-items: center;
                    height: 100vh;
                    margin: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                }}
                .container {{
                    background: white;
                    padding: 40px;
                    border-radius: 10px;
                    box-shadow: 0 10px 40px rgba(0,0,0,0.1);
                    text-align: center;
                    max-width: 500px;
                }}
                .error {{
                    color: #f44336;
                    font-size: 64px;
                    margin-bottom: 20px;
                }}
                h1 {{ color: #333; margin-bottom: 10px; }}
                p {{ color: #666; line-height: 1.6; }}
                .token {{
                    background: #f5f5f5;
                    padding: 10px;
                    border-radius: 5px;
                    font-family: monospace;
                    margin: 20px 0;
                    word-break: break-all;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="error">✗</div>
                <h1>Verification Failed</h1>
                <p>The verification link is invalid or has expired.</p>
                <div class="token">Token: {token}</div>
                <p>Possible reasons:</p>
                <ul style="text-align: left;">
                    <li>Token has already been used</li>
                    <li>Token has expired (24 hours limit)</li>
                    <li>Invalid token format</li>
                </ul>
                <p>Please request a new verification email.</p>
            </div>
        </body>
        </html>
        """, status_code=400)

@router.post("/login", response_model=Token)
async def login(
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Login and get access tokens"""
    service = AuthService(db)
    user = await service.authenticate_user(login_data.email, login_data.password)
    tokens = await service.create_tokens(user)
    return tokens

@router.post("/refresh", response_model=dict)
async def refresh_token(
    refresh_data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Get new access token using refresh token"""
    service = AuthService(db)
    new_token = await service.refresh_access_token(refresh_data.refresh_token)
    return new_token

@router.post("/logout")
async def logout(
    refresh_data: RefreshTokenRequest,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Logout and revoke refresh token"""
    service = AuthService(db)
    result = await service.logout(refresh_data.refresh_token)
    return result

@router.post("/forgot-password")
async def forgot_password(
    forgot_data: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Request password reset email"""
    service = AuthService(db)
    result = await service.forgot_password(forgot_data.email, background_tasks)
    return result

@router.post("/reset-password")
async def reset_password(
    reset_data: ResetPasswordRequest,
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Reset password using token"""
    service = AuthService(db)
    result = await service.reset_password(reset_data.token, reset_data.new_password)
    return result

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user)
) -> Any:
    """Get current user information"""
    return current_user

@router.put("/me", response_model=UserResponse)
async def update_current_user(
    user_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Any:
    """Update current user information"""
    service = AuthService(db)
    user = await service.update_user(current_user.id, user_data)
    return user