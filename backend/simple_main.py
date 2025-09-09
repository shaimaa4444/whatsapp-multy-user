from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os
from pathlib import Path

# تحميل متغيرات البيئة
try:
    from dotenv import load_dotenv
    env_file = Path(__file__).parent / ".env"
    if env_file.exists():
        load_dotenv(env_file)
except ImportError:
    pass
from fastapi.responses import JSONResponse

# إنشاء تطبيق FastAPI
app = FastAPI(
    title="SaaS AI WhatsApp",
    description="منصة الذكاء الاصطناعي لإدارة WhatsApp",
    version="1.0.0"
)

# إعداد CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "message": "مرحباً بك في منصة SaaS AI WhatsApp",
        "status": "running",
        "version": "1.0.0"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "message": "الخادم يعمل بشكل طبيعي"
    }

@app.get("/api/status")
async def api_status():
    # فحص حالة قاعدة البيانات
    database_status = "disconnected"
    try:
        from sqlalchemy import create_engine, text
        import os
        
        # الحصول على رابط قاعدة البيانات
        database_url = os.getenv("DATABASE_URL")
        if database_url:
            engine = create_engine(database_url)
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
            database_status = "connected"
    except Exception as e:
        database_status = f"error: {str(e)[:50]}"
    
    # فحص حالة الخدمات
    services_status = {
        "whatsapp": "configured" if os.getenv("WHATSAPP_API_KEY") else "not_configured",
        "openai": "configured" if os.getenv("OPENAI_API_KEY") else "not_configured",
        "stripe": "configured" if os.getenv("STRIPE_SECRET_KEY") else "not_configured"
    }
    
    return {
        "api": "active",
        "database": database_status,
        "redis": "not_configured",
        "services": services_status
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)