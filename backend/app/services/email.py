from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from typing import List, Optional
from jinja2 import Environment, FileSystemLoader
import os
from pathlib import Path

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)

# Email configuration
conf = ConnectionConfig(
    MAIL_USERNAME=settings.MAIL_USERNAME,
    MAIL_PASSWORD=settings.MAIL_PASSWORD,
    MAIL_FROM=settings.MAIL_FROM,
    MAIL_PORT=settings.MAIL_PORT,
    MAIL_SERVER=settings.MAIL_SERVER,
    MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
    MAIL_STARTTLS=settings.MAIL_STARTTLS,
    MAIL_SSL_TLS=settings.MAIL_SSL_TLS,
    USE_CREDENTIALS=True,
    VALIDATE_CERTS=True
)

fastmail = FastMail(conf)

# Template environment
templates_dir = Path(__file__).parent.parent / "templates" / "email"
if not templates_dir.exists():
    templates_dir.mkdir(parents=True, exist_ok=True)

template_env = Environment(loader=FileSystemLoader(str(templates_dir)))

class EmailService:
    """Email service for sending various types of emails"""
    
    @staticmethod
    async def send_email(
        recipients: List[str],
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        attachments: Optional[List] = None
    ) -> bool:
        """Send a basic email"""
        try:
            message = MessageSchema(
                subject=subject,
                recipients=recipients,
                body=body,
                html=html_body,
                attachments=attachments or []
            )
            
            await fastmail.send_message(message)
            logger.info(f"Email sent successfully to {recipients}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {recipients}: {str(e)}")
            return False
    
    @staticmethod
    async def send_verification_email(email: str, token: str, user_name: str) -> bool:
        """Send email verification email"""
        try:
            verification_url = f"{settings.FRONTEND_URL}/verify-email?token={token}"
            
            # Try to use template if exists
            try:
                template = template_env.get_template("verification.html")
                html_body = template.render(
                    user_name=user_name,
                    verification_url=verification_url,
                    app_name=settings.APP_NAME
                )
            except:
                html_body = f"""
                <html>
                <body>
                    <h2>مرحباً {user_name}</h2>
                    <p>شكراً لتسجيلك في {settings.APP_NAME}!</p>
                    <p>يرجى النقر على الرابط التالي لتأكيد بريدك الإلكتروني:</p>
                    <a href="{verification_url}" style="background-color: #4CAF50; color: white; padding: 14px 20px; text-decoration: none; display: inline-block; border-radius: 4px;">تأكيد البريد الإلكتروني</a>
                    <p>إذا لم تقم بإنشاء هذا الحساب، يرجى تجاهل هذا البريد.</p>
                    <p>مع تحيات فريق {settings.APP_NAME}</p>
                </body>
                </html>
                """
            
            text_body = f"""
            مرحباً {user_name},
            
            شكراً لتسجيلك في {settings.APP_NAME}!
            
            يرجى زيارة الرابط التالي لتأكيد بريدك الإلكتروني:
            {verification_url}
            
            إذا لم تقم بإنشاء هذا الحساب، يرجى تجاهل هذا البريد.
            
            مع تحيات فريق {settings.APP_NAME}
            """
            
            return await EmailService.send_email(
                recipients=[email],
                subject=f"تأكيد البريد الإلكتروني - {settings.APP_NAME}",
                body=text_body,
                html_body=html_body
            )
            
        except Exception as e:
            logger.error(f"Failed to send verification email to {email}: {str(e)}")
            return False
    
    @staticmethod
    async def send_password_reset_email(email: str, token: str, user_name: str) -> bool:
        """Send password reset email"""
        try:
            reset_url = f"{settings.FRONTEND_URL}/reset-password?token={token}"
            
            # Try to use template if exists
            try:
                template = template_env.get_template("password_reset.html")
                html_body = template.render(
                    user_name=user_name,
                    reset_url=reset_url,
                    app_name=settings.APP_NAME
                )
            except:
                html_body = f"""
                <html>
                <body>
                    <h2>مرحباً {user_name}</h2>
                    <p>تلقينا طلباً لإعادة تعيين كلمة المرور الخاصة بك في {settings.APP_NAME}.</p>
                    <p>يرجى النقر على الرابط التالي لإعادة تعيين كلمة المرور:</p>
                    <a href="{reset_url}" style="background-color: #f44336; color: white; padding: 14px 20px; text-decoration: none; display: inline-block; border-radius: 4px;">إعادة تعيين كلمة المرور</a>
                    <p>إذا لم تطلب إعادة تعيين كلمة المرور، يرجى تجاهل هذا البريد.</p>
                    <p>هذا الرابط صالح لمدة 24 ساعة فقط.</p>
                    <p>مع تحيات فريق {settings.APP_NAME}</p>
                </body>
                </html>
                """
            
            text_body = f"""
            مرحباً {user_name},
            
            تلقينا طلباً لإعادة تعيين كلمة المرور الخاصة بك في {settings.APP_NAME}.
            
            يرجى زيارة الرابط التالي لإعادة تعيين كلمة المرور:
            {reset_url}
            
            إذا لم تطلب إعادة تعيين كلمة المرور، يرجى تجاهل هذا البريد.
            هذا الرابط صالح لمدة 24 ساعة فقط.
            
            مع تحيات فريق {settings.APP_NAME}
            """
            
            return await EmailService.send_email(
                recipients=[email],
                subject=f"إعادة تعيين كلمة المرور - {settings.APP_NAME}",
                body=text_body,
                html_body=html_body
            )
            
        except Exception as e:
            logger.error(f"Failed to send password reset email to {email}: {str(e)}")
            return False
    
    @staticmethod
    async def send_welcome_email(email: str, user_name: str) -> bool:
        """Send welcome email after successful registration"""
        try:
            # Try to use template if exists
            try:
                template = template_env.get_template("welcome.html")
                html_body = template.render(
                    user_name=user_name,
                    app_name=settings.APP_NAME,
                    dashboard_url=f"{settings.FRONTEND_URL}/dashboard"
                )
            except:
                html_body = f"""
                <html>
                <body>
                    <h2>مرحباً {user_name}!</h2>
                    <p>أهلاً وسهلاً بك في {settings.APP_NAME}!</p>
                    <p>تم تأكيد حسابك بنجاح ويمكنك الآن البدء في استخدام خدماتنا.</p>
                    <p>يمكنك الوصول إلى لوحة التحكم الخاصة بك من خلال الرابط التالي:</p>
                    <a href="{settings.FRONTEND_URL}/dashboard" style="background-color: #2196F3; color: white; padding: 14px 20px; text-decoration: none; display: inline-block; border-radius: 4px;">الذهاب إلى لوحة التحكم</a>
                    <p>إذا كان لديك أي أسئلة، لا تتردد في التواصل معنا.</p>
                    <p>مع تحيات فريق {settings.APP_NAME}</p>
                </body>
                </html>
                """
            
            text_body = f"""
            مرحباً {user_name}!
            
            أهلاً وسهلاً بك في {settings.APP_NAME}!
            
            تم تأكيد حسابك بنجاح ويمكنك الآن البدء في استخدام خدماتنا.
            
            يمكنك الوصول إلى لوحة التحكم الخاصة بك من خلال الرابط التالي:
            {settings.FRONTEND_URL}/dashboard
            
            إذا كان لديك أي أسئلة، لا تتردد في التواصل معنا.
            
            مع تحيات فريق {settings.APP_NAME}
            """
            
            return await EmailService.send_email(
                recipients=[email],
                subject=f"مرحباً بك في {settings.APP_NAME}!",
                body=text_body,
                html_body=html_body
            )
            
        except Exception as e:
            logger.error(f"Failed to send welcome email to {email}: {str(e)}")
            return False
    
    @staticmethod
    async def send_subscription_notification(
        email: str, 
        user_name: str, 
        plan_name: str, 
        is_upgrade: bool = True
    ) -> bool:
        """Send subscription change notification"""
        try:
            action = "ترقية" if is_upgrade else "تغيير"
            
            html_body = f"""
            <html>
            <body>
                <h2>مرحباً {user_name}</h2>
                <p>تم {action} اشتراكك بنجاح إلى خطة {plan_name}!</p>
                <p>يمكنك الآن الاستفادة من جميع المزايا الجديدة المتاحة في خطتك.</p>
                <p>يمكنك مراجعة تفاصيل اشتراكك من لوحة التحكم:</p>
                <a href="{settings.FRONTEND_URL}/billing" style="background-color: #4CAF50; color: white; padding: 14px 20px; text-decoration: none; display: inline-block; border-radius: 4px;">عرض تفاصيل الاشتراك</a>
                <p>شكراً لثقتك في {settings.APP_NAME}</p>
                <p>مع تحيات فريق {settings.APP_NAME}</p>
            </body>
            </html>
            """
            
            text_body = f"""
            مرحباً {user_name},
            
            تم {action} اشتراكك بنجاح إلى خطة {plan_name}!
            
            يمكنك الآن الاستفادة من جميع المزايا الجديدة المتاحة في خطتك.
            
            يمكنك مراجعة تفاصيل اشتراكك من لوحة التحكم:
            {settings.FRONTEND_URL}/billing
            
            شكراً لثقتك في {settings.APP_NAME}
            
            مع تحيات فريق {settings.APP_NAME}
            """
            
            return await EmailService.send_email(
                recipients=[email],
                subject=f"{action} الاشتراك - {settings.APP_NAME}",
                body=text_body,
                html_body=html_body
            )
            
        except Exception as e:
            logger.error(f"Failed to send subscription notification to {email}: {str(e)}")
            return False