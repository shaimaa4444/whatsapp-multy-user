import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Optional
from pathlib import Path
import aiosmtplib
from jinja2 import Environment, FileSystemLoader
import logging

from app.config import get_settings

settings = get_settings()
logger = logging.getLogger(__name__)

# Email templates directory
TEMPLATES_DIR = Path(__file__).parent.parent / "templates" / "email"

# Initialize Jinja2 environment
if TEMPLATES_DIR.exists():
    jinja_env = Environment(loader=FileSystemLoader(str(TEMPLATES_DIR)))
else:
    jinja_env = None
    logger.warning(f"Email templates directory not found: {TEMPLATES_DIR}")

class EmailService:
    """Email service for sending various types of emails"""
    
    def __init__(self):
        self.smtp_server = settings.email_host
        self.smtp_port = settings.email_port
        self.username = settings.email_user
        self.password = settings.email_password
        self.use_tls = settings.email_use_tls
        self.from_email = settings.email_from
        self.from_name = settings.email_from_name
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        html_content: str,
        text_content: Optional[str] = None,
        attachments: Optional[List[str]] = None,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None
    ) -> bool:
        """Send email using aiosmtplib"""
        
        if not settings.email_enabled:
            logger.info(f"Email sending disabled. Would send to {to_email}: {subject}")
            return True
        
        try:
            # Create message
            message = MIMEMultipart('alternative')
            message['From'] = f"{self.from_name} <{self.from_email}>"
            message['To'] = to_email
            message['Subject'] = subject
            
            if cc:
                message['Cc'] = ', '.join(cc)
            
            # Add text content
            if text_content:
                text_part = MIMEText(text_content, 'plain', 'utf-8')
                message.attach(text_part)
            
            # Add HTML content
            html_part = MIMEText(html_content, 'html', 'utf-8')
            message.attach(html_part)
            
            # Add attachments
            if attachments:
                for file_path in attachments:
                    if Path(file_path).exists():
                        with open(file_path, 'rb') as attachment:
                            part = MIMEBase('application', 'octet-stream')
                            part.set_payload(attachment.read())
                        
                        encoders.encode_base64(part)
                        part.add_header(
                            'Content-Disposition',
                            f'attachment; filename= {Path(file_path).name}'
                        )
                        message.attach(part)
            
            # Prepare recipients
            recipients = [to_email]
            if cc:
                recipients.extend(cc)
            if bcc:
                recipients.extend(bcc)
            
            # Send email
            await aiosmtplib.send(
                message,
                hostname=self.smtp_server,
                port=self.smtp_port,
                start_tls=self.use_tls,
                username=self.username,
                password=self.password,
                recipients=recipients
            )
            
            logger.info(f"Email sent successfully to {to_email}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send email to {to_email}: {str(e)}")
            return False
    
    def render_template(
        self,
        template_name: str,
        context: dict
    ) -> tuple[str, str]:
        """Render email template with context"""
        
        if not jinja_env:
            # Fallback to simple templates
            return self._get_fallback_template(template_name, context)
        
        try:
            # Load HTML template
            html_template = jinja_env.get_template(f"{template_name}.html")
            html_content = html_template.render(**context)
            
            # Load text template (optional)
            try:
                text_template = jinja_env.get_template(f"{template_name}.txt")
                text_content = text_template.render(**context)
            except:
                text_content = None
            
            return html_content, text_content
            
        except Exception as e:
            logger.error(f"Failed to render template {template_name}: {str(e)}")
            return self._get_fallback_template(template_name, context)
    
    def _get_fallback_template(
        self,
        template_name: str,
        context: dict
    ) -> tuple[str, str]:
        """Get fallback template when Jinja2 templates are not available"""
        
        base_url = context.get('base_url', settings.frontend_url)
        user_name = context.get('user_name', 'المستخدم')
        
        if template_name == 'verification':
            verification_url = context.get('verification_url', '')
            html_content = f"""
            <!DOCTYPE html>
            <html dir="rtl" lang="ar">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>تأكيد البريد الإلكتروني</title>
            </head>
            <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                    <h1 style="color: #333; text-align: center; margin-bottom: 30px;">مرحباً {user_name}</h1>
                    <p style="color: #666; font-size: 16px; line-height: 1.6;">شكراً لك على التسجيل في منصتنا. يرجى النقر على الرابط أدناه لتأكيد بريدك الإلكتروني:</p>
                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{verification_url}" style="background-color: #007bff; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">تأكيد البريد الإلكتروني</a>
                    </div>
                    <p style="color: #999; font-size: 14px;">إذا لم تقم بإنشاء حساب، يرجى تجاهل هذه الرسالة.</p>
                </div>
            </body>
            </html>
            """
            text_content = f"مرحباً {user_name}،\n\nيرجى تأكيد بريدك الإلكتروني بالنقر على الرابط التالي:\n{verification_url}\n\nإذا لم تقم بإنشاء حساب، يرجى تجاهل هذه الرسالة."
            
        elif template_name == 'password_reset':
            reset_url = context.get('reset_url', '')
            html_content = f"""
            <!DOCTYPE html>
            <html dir="rtl" lang="ar">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>إعادة تعيين كلمة المرور</title>
            </head>
            <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                    <h1 style="color: #333; text-align: center; margin-bottom: 30px;">إعادة تعيين كلمة المرور</h1>
                    <p style="color: #666; font-size: 16px; line-height: 1.6;">مرحباً {user_name}،</p>
                    <p style="color: #666; font-size: 16px; line-height: 1.6;">تلقينا طلباً لإعادة تعيين كلمة المرور الخاصة بك. انقر على الرابط أدناه لإعادة تعيين كلمة المرور:</p>
                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{reset_url}" style="background-color: #dc3545; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">إعادة تعيين كلمة المرور</a>
                    </div>
                    <p style="color: #999; font-size: 14px;">هذا الرابط صالح لمدة ساعة واحدة فقط. إذا لم تطلب إعادة تعيين كلمة المرور، يرجى تجاهل هذه الرسالة.</p>
                </div>
            </body>
            </html>
            """
            text_content = f"مرحباً {user_name}،\n\nتلقينا طلباً لإعادة تعيين كلمة المرور. انقر على الرابط التالي:\n{reset_url}\n\nهذا الرابط صالح لمدة ساعة واحدة فقط."
            
        elif template_name == 'welcome':
            dashboard_url = f"{base_url}/dashboard"
            html_content = f"""
            <!DOCTYPE html>
            <html dir="rtl" lang="ar">
            <head>
                <meta charset="UTF-8">
                <meta name="viewport" content="width=device-width, initial-scale=1.0">
                <title>مرحباً بك</title>
            </head>
            <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px;">
                <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
                    <h1 style="color: #333; text-align: center; margin-bottom: 30px;">مرحباً بك {user_name}!</h1>
                    <p style="color: #666; font-size: 16px; line-height: 1.6;">نحن سعداء لانضمامك إلى منصتنا. يمكنك الآن البدء في استخدام خدمات الذكاء الاصطناعي لـ WhatsApp.</p>
                    <div style="text-align: center; margin: 30px 0;">
                        <a href="{dashboard_url}" style="background-color: #28a745; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">الذهاب إلى لوحة التحكم</a>
                    </div>
                    <p style="color: #999; font-size: 14px;">إذا كان لديك أي أسئلة، لا تتردد في التواصل معنا.</p>
                </div>
            </body>
            </html>
            """
            text_content = f"مرحباً بك {user_name}!\n\nنحن سعداء لانضمامك إلى منصتنا. يمكنك زيارة لوحة التحكم: {dashboard_url}"
            
        else:
            html_content = f"<p>مرحباً {user_name}</p>"
            text_content = f"مرحباً {user_name}"
        
        return html_content, text_content

# Initialize email service
email_service = EmailService()

# Convenience functions
async def send_verification_email(
    email: str,
    verification_token: str,
    user_name: str
) -> bool:
    """Send email verification email"""
    
    verification_url = f"{settings.frontend_url}/verify-email?token={verification_token}"
    
    context = {
        'user_name': user_name,
        'verification_url': verification_url,
        'base_url': settings.frontend_url
    }
    
    html_content, text_content = email_service.render_template('verification', context)
    
    return await email_service.send_email(
        to_email=email,
        subject="تأكيد البريد الإلكتروني - منصة الذكاء الاصطناعي",
        html_content=html_content,
        text_content=text_content
    )

async def send_password_reset_email(
    email: str,
    reset_token: str,
    user_name: str
) -> bool:
    """Send password reset email"""
    
    reset_url = f"{settings.frontend_url}/reset-password?token={reset_token}"
    
    context = {
        'user_name': user_name,
        'reset_url': reset_url,
        'base_url': settings.frontend_url
    }
    
    html_content, text_content = email_service.render_template('password_reset', context)
    
    return await email_service.send_email(
        to_email=email,
        subject="إعادة تعيين كلمة المرور - منصة الذكاء الاصطناعي",
        html_content=html_content,
        text_content=text_content
    )

async def send_welcome_email(
    email: str,
    user_name: str
) -> bool:
    """Send welcome email"""
    
    context = {
        'user_name': user_name,
        'base_url': settings.frontend_url
    }
    
    html_content, text_content = email_service.render_template('welcome', context)
    
    return await email_service.send_email(
        to_email=email,
        subject="مرحباً بك في منصة الذكاء الاصطناعي",
        html_content=html_content,
        text_content=text_content
    )

async def send_subscription_notification(
    email: str,
    user_name: str,
    plan_name: str,
    action: str  # 'created', 'updated', 'cancelled'
) -> bool:
    """Send subscription notification email"""
    
    if action == 'created':
        subject = f"تم تفعيل اشتراكك في خطة {plan_name}"
        message = f"تم تفعيل اشتراكك في خطة {plan_name} بنجاح. يمكنك الآن الاستفادة من جميع المزايا."
    elif action == 'updated':
        subject = f"تم تحديث اشتراكك إلى خطة {plan_name}"
        message = f"تم تحديث اشتراكك إلى خطة {plan_name} بنجاح."
    elif action == 'cancelled':
        subject = "تم إلغاء اشتراكك"
        message = "تم إلغاء اشتراكك بنجاح. ستتمكن من الوصول إلى الخدمات حتى نهاية فترة الفوترة الحالية."
    else:
        subject = "تحديث الاشتراك"
        message = "تم تحديث حالة اشتراكك."
    
    html_content = f"""
    <!DOCTYPE html>
    <html dir="rtl" lang="ar">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{subject}</title>
    </head>
    <body style="font-family: Arial, sans-serif; background-color: #f4f4f4; margin: 0; padding: 20px;">
        <div style="max-width: 600px; margin: 0 auto; background-color: white; padding: 30px; border-radius: 10px; box-shadow: 0 2px 10px rgba(0,0,0,0.1);">
            <h1 style="color: #333; text-align: center; margin-bottom: 30px;">{subject}</h1>
            <p style="color: #666; font-size: 16px; line-height: 1.6;">مرحباً {user_name},</p>
            <p style="color: #666; font-size: 16px; line-height: 1.6;">{message}</p>
            <div style="text-align: center; margin: 30px 0;">
                <a href="{settings.frontend_url}/dashboard" style="background-color: #007bff; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">الذهاب إلى لوحة التحكم</a>
            </div>
        </div>
    </body>
    </html>
    """
    
    text_content = f"مرحباً {user_name},\n\n{message}\n\nيمكنك زيارة لوحة التحكم: {settings.frontend_url}/dashboard"
    
    return await email_service.send_email(
        to_email=email,
        subject=subject,
        html_content=html_content,
        text_content=text_content
    )