from fastapi import BackgroundTasks
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings
import logging

logger = logging.getLogger(__name__)

def get_verification_email_html(email: str, token: str) -> str:
    """Generate verification email HTML content"""
    verification_url = f"{settings.BACKEND_URL}/api/v1/auth/verify-email-page?token={token}"
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .button {{ display: inline-block; padding: 10px 20px; background-color: #4CAF50; color: white; text-decoration: none; border-radius: 5px; }}
            .footer {{ margin-top: 20px; font-size: 12px; color: #777; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2>Welcome to {settings.APP_NAME}!</h2>
            <p>Hello {email},</p>
            <p>Please verify your email address by clicking the button below:</p>
            <p><a href="{verification_url}" class="button">Verify Email</a></p>
            <p>Or copy this link: <a href="{verification_url}">{verification_url}</a></p>
            <p>Or use this token directly: <code>{token}</code></p>
            <p>This link will expire in 24 hours.</p>
            <div class="footer">
                <p>If you didn't create an account with {settings.APP_NAME}, please ignore this email.</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_password_reset_email_html(email: str, token: str) -> str:
    """Generate password reset email HTML content"""
    reset_url = f"{settings.BACKEND_URL}/api/v1/auth/reset-password-page?token={token}"
    
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .button {{ display: inline-block; padding: 10px 20px; background-color: #2196F3; color: white; text-decoration: none; border-radius: 5px; }}
            .warning {{ color: #f44336; font-size: 14px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2>Password Reset Request</h2>
            <p>Hello,</p>
            <p>We received a request to reset your password for {settings.APP_NAME}. Click the button below to create a new password:</p>
            <p><a href="{reset_url}" class="button">Reset Password</a></p>
            <p>Or copy this link: <a href="{reset_url}">{reset_url}</a></p>
            <p>Or use this token directly: <code>{token}</code></p>
            <p class="warning">This link will expire in 1 hour.</p>
            <p>If you didn't request this, please ignore this email.</p>
            <div class="footer">
                <p>Stay secure,<br>{settings.APP_NAME} Team</p>
            </div>
        </div>
    </body>
    </html>
    """

def get_task_reminder_email_html(task_title: str, due_date: str) -> str:
    """Generate task reminder email HTML content"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            .container {{ max-width: 600px; margin: 0 auto; padding: 20px; }}
            .task {{ background-color: #f5f5f5; padding: 15px; border-left: 4px solid #ff9800; margin: 20px 0; }}
        </style>
    </head>
    <body>
        <div class="container">
            <h2>Task Reminder</h2>
            <div class="task">
                <strong>Task:</strong> {task_title}<br>
                <strong>Due Date:</strong> {due_date}
            </div>
            <p>Don't forget to complete this task!</p>
            <p>Log in to your {settings.APP_NAME} account to view and manage your tasks.</p>
            <div class="footer">
                <p>This is an automated reminder from {settings.APP_NAME}.</p>
            </div>
        </div>
    </body>
    </html>
    """

async def send_email(
    to_email: str,
    subject: str,
    html_content: str,
    background_tasks: BackgroundTasks
):
    """Send email asynchronously using SSL on port 465"""
    
    async def _send():
        try:
            # Create message
            message = MIMEMultipart("alternative")
            message["Subject"] = subject
            message["From"] = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM}>"
            message["To"] = to_email
            
            # Attach HTML content
            html_part = MIMEText(html_content, "html")
            message.attach(html_part)
            
            # Use SSL directly for port 465
            await aiosmtplib.send(
                message,
                hostname=settings.SMTP_HOST,
                port=settings.SMTP_PORT,
                username=settings.SMTP_USER,
                password=settings.SMTP_PASSWORD,
                use_tls=True  # SSL for port 465
            )
            
            logger.info(f"✅ Email sent successfully to {to_email}")
            
        except Exception as e:
            logger.error(f"❌ Failed to send email to {to_email}: {str(e)}")
            
            # Extract and log verification token for manual testing
            if "verify-email-page?token=" in html_content:
                token_start = html_content.find("token=") + 6
                token_end = html_content.find('"', token_start)
                if token_end == -1:
                    token_end = html_content.find(' ', token_start)
                token = html_content[token_start:token_end]
                logger.info(f"🔑 VERIFICATION TOKEN (use this in Postman): {token}")
                logger.info(f"📝 Use: POST /api/v1/auth/verify-email")
                logger.info(f'   Body: {{"token": "{token}"}}')
            
            elif "reset-password-page?token=" in html_content:
                token_start = html_content.find("token=") + 6
                token_end = html_content.find('"', token_start)
                if token_end == -1:
                    token_end = html_content.find(' ', token_start)
                token = html_content[token_start:token_end]
                logger.info(f"🔑 RESET TOKEN (use this in Postman): {token}")
                logger.info(f"📝 Use: POST /api/v1/auth/reset-password")
                logger.info(f'   Body: {{"token": "{token}", "new_password": "your_password"}}')
    
    background_tasks.add_task(_send)

async def send_verification_email(email: str, token: str, background_tasks: BackgroundTasks):
    """Send email verification link"""
    html_content = get_verification_email_html(email, token)
    await send_email(
        to_email=email,
        subject=f"Verify your {settings.APP_NAME} account",
        html_content=html_content,
        background_tasks=background_tasks
    )

async def send_password_reset_email(email: str, token: str, background_tasks: BackgroundTasks):
    """Send password reset link"""
    html_content = get_password_reset_email_html(email, token)
    await send_email(
        to_email=email,
        subject=f"Reset your {settings.APP_NAME} password",
        html_content=html_content,
        background_tasks=background_tasks
    )

async def send_task_reminder_email(email: str, task_title: str, due_date: str, background_tasks: BackgroundTasks):
    """Send task reminder email"""
    html_content = get_task_reminder_email_html(task_title, due_date)
    await send_email(
        to_email=email,
        subject=f"Task Reminder: {task_title}",
        html_content=html_content,
        background_tasks=background_tasks
    )