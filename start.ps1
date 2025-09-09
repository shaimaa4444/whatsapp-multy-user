# SaaS AI WhatsApp - PowerShell Startup Script
# تشغيل سريع مع فحص شامل للبيئة

# تعيين ترميز UTF-8
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# ألوان للطباعة
$Colors = @{
    Green = 'Green'
    Red = 'Red'
    Yellow = 'Yellow'
    Cyan = 'Cyan'
    Blue = 'Blue'
    Magenta = 'Magenta'
    White = 'White'
}

function Write-ColoredText {
    param(
        [string]$Text,
        [string]$Color = 'White'
    )
    Write-Host $Text -ForegroundColor $Colors[$Color]
}

function Write-Header {
    param([string]$Title)
    Write-Host "`n" -NoNewline
    Write-Host ("=" * 60) -ForegroundColor Cyan
    Write-ColoredText "🚀 $Title" 'Cyan'
    Write-Host ("=" * 60) -ForegroundColor Cyan
}

function Test-PythonInstallation {
    Write-Header "التحقق من Python"
    
    try {
        $pythonVersion = python --version 2>&1
        if ($LASTEXITCODE -eq 0) {
            Write-ColoredText "✅ Python متوفر: $pythonVersion" 'Green'
            return $true
        }
    }
    catch {
        Write-ColoredText "❌ Python غير مثبت أو غير موجود في PATH" 'Red'
        Write-ColoredText "يرجى تثبيت Python 3.8+ من https://python.org" 'Yellow'
        return $false
    }
    
    Write-ColoredText "❌ Python غير متوفر" 'Red'
    return $false
}

function Test-EnvironmentFiles {
    Write-Header "التحقق من ملفات البيئة"
    
    $envFiles = @{
        "Root .env" = ".env"
        "Backend .env" = "backend\.env"
    }
    
    $allExist = $true
    
    foreach ($name in $envFiles.Keys) {
        $path = $envFiles[$name]
        if (Test-Path $path) {
            Write-ColoredText "✅ $name`: موجود" 'Green'
        }
        else {
            Write-ColoredText "❌ $name`: غير موجود" 'Red'
            $allExist = $false
        }
    }
    
    return $allExist
}

function Test-ProjectStructure {
    Write-Header "التحقق من هيكل المشروع"
    
    $requiredPaths = @{
        "Backend Directory" = "backend"
        "Main App" = "backend\app\main.py"
        "Requirements" = "backend\requirements.txt"
    }
    
    $allExist = $true
    
    foreach ($name in $requiredPaths.Keys) {
        $path = $requiredPaths[$name]
        if (Test-Path $path) {
            Write-ColoredText "✅ $name`: موجود" 'Green'
        }
        else {
            Write-ColoredText "❌ $name`: غير موجود" 'Red'
            $allExist = $false
        }
    }
    
    return $allExist
}

function Install-Dependencies {
    Write-Header "تثبيت التبعيات"
    
    if (Test-Path "backend\requirements.txt") {
        Write-ColoredText "📦 تثبيت التبعيات من requirements.txt..." 'Yellow'
        
        try {
            Set-Location "backend"
            python -m pip install --upgrade pip
            python -m pip install -r requirements.txt
            Set-Location ".."
            
            if ($LASTEXITCODE -eq 0) {
                Write-ColoredText "✅ تم تثبيت جميع التبعيات بنجاح" 'Green'
                return $true
            }
            else {
                Write-ColoredText "❌ فشل في تثبيت بعض التبعيات" 'Red'
                return $false
            }
        }
        catch {
            Write-ColoredText "❌ خطأ في تثبيت التبعيات: $($_.Exception.Message)" 'Red'
            Set-Location ".."
            return $false
        }
    }
    else {
        Write-ColoredText "⚠️  ملف requirements.txt غير موجود" 'Yellow'
        return $true
    }
}

function Start-SetupWizard {
    Write-Header "معالج الإعداد"
    
    if (Test-Path "setup_env.py") {
        Write-ColoredText "🔧 تشغيل معالج الإعداد..." 'Yellow'
        
        try {
            python setup_env.py
            if ($LASTEXITCODE -eq 0) {
                Write-ColoredText "✅ تم الإعداد بنجاح" 'Green'
                return $true
            }
            else {
                Write-ColoredText "❌ فشل في الإعداد" 'Red'
                return $false
            }
        }
        catch {
            Write-ColoredText "❌ خطأ في تشغيل معالج الإعداد: $($_.Exception.Message)" 'Red'
            return $false
        }
    }
    else {
        Write-ColoredText "⚠️  معالج الإعداد غير موجود" 'Yellow'
        return $false
    }
}

function Start-Server {
    Write-Header "تشغيل الخادم"
    
    Write-ColoredText "🔥 تشغيل خادم FastAPI..." 'Yellow'
    Write-ColoredText "📍 الرابط الرئيسي: http://localhost:8000" 'Cyan'
    Write-ColoredText "📖 توثيق API: http://localhost:8000/docs" 'Cyan'
    Write-ColoredText "📊 ReDoc: http://localhost:8000/redoc" 'Cyan'
    Write-ColoredText "🔍 الحالة: http://localhost:8000/health" 'Cyan'
    Write-Host ""
    Write-ColoredText "⏹️  للإيقاف: اضغط Ctrl+C" 'Yellow'
    Write-Host ""
    
    try {
        Set-Location "backend"
        
        # تشغيل الخادم مع إعدادات التطوير
        python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload --log-level info
        
        Set-Location ".."
    }
    catch {
        Write-ColoredText "❌ خطأ في تشغيل الخادم: $($_.Exception.Message)" 'Red'
        Set-Location ".."
        return $false
    }
    
    Write-ColoredText "`n🛑 تم إيقاف الخادم" 'Yellow'
    return $true
}

function Show-QuickStart {
    Write-Header "دليل التشغيل السريع"
    
    Write-ColoredText "📋 الأوامر المفيدة:" 'Cyan'
    Write-ColoredText "   • تشغيل الخادم: .\start.ps1" 'White'
    Write-ColoredText "   • إعداد البيئة: python setup_env.py" 'White'
    Write-ColoredText "   • تثبيت التبعيات: pip install -r backend/requirements.txt" 'White'
    Write-ColoredText "   • تشغيل الاختبارات: cd backend && python -m pytest" 'White'
    Write-Host ""
    
    Write-ColoredText "🔗 روابط مهمة:" 'Cyan'
    Write-ColoredText "   • التطبيق: http://localhost:8000" 'White'
    Write-ColoredText "   • API Docs: http://localhost:8000/docs" 'White'
    Write-ColoredText "   • Admin Panel: http://localhost:8000/admin" 'White'
    Write-Host ""
    
    Write-ColoredText "📁 ملفات مهمة:" 'Cyan'
    Write-ColoredText "   • إعدادات البيئة: .env, backend/.env" 'White'
    Write-ColoredText "   • دليل الإعداد: دليل_إعداد_متغيرات_البيئة.md" 'White'
    Write-ColoredText "   • تقرير المكتبات: تقرير_نهائي_المكتبات.md" 'White'
}

# الدالة الرئيسية
function Main {
    Clear-Host
    
    Write-ColoredText "🎯 SaaS AI WhatsApp - PowerShell Launcher" 'Cyan'
    Write-ColoredText "مرحباً بك في معالج التشغيل المتقدم" 'White'
    
    # 1. التحقق من Python
    if (-not (Test-PythonInstallation)) {
        Write-ColoredText "`n❌ لا يمكن المتابعة بدون Python" 'Red'
        Read-Host "اضغط Enter للخروج"
        return
    }
    
    # 2. التحقق من هيكل المشروع
    if (-not (Test-ProjectStructure)) {
        Write-ColoredText "`n❌ هيكل المشروع غير مكتمل" 'Red'
        Read-Host "اضغط Enter للخروج"
        return
    }
    
    # 3. التحقق من ملفات البيئة
    $envExists = Test-EnvironmentFiles
    
    if (-not $envExists) {
        Write-ColoredText "`n⚠️  ملفات البيئة مفقودة" 'Yellow'
        $response = Read-Host "هل تريد تشغيل معالج الإعداد؟ (y/n)"
        
        if ($response -match '^(y|yes|نعم|ن)$') {
            if (-not (Start-SetupWizard)) {
                Write-ColoredText "❌ فشل في الإعداد" 'Red'
                Read-Host "اضغط Enter للخروج"
                return
            }
        }
        else {
            Write-ColoredText "❌ لا يمكن المتابعة بدون ملفات البيئة" 'Red'
            Show-QuickStart
            Read-Host "اضغط Enter للخروج"
            return
        }
    }
    
    # 4. تثبيت التبعيات
    $response = Read-Host "`nهل تريد تثبيت/تحديث التبعيات؟ (y/n)"
    if ($response -match '^(y|yes|نعم|ن)$') {
        Install-Dependencies
    }
    
    # 5. تشغيل الخادم
    Write-Host ""
    $response = Read-Host "هل تريد تشغيل الخادم الآن؟ (y/n)"
    if ($response -match '^(y|yes|نعم|ن)$') {
        Start-Server
    }
    else {
        Show-QuickStart
    }
    
    Write-ColoredText "`n👋 شكراً لاستخدام SaaS AI WhatsApp!" 'Cyan'
}

# تشغيل البرنامج
try {
    Main
}
catch {
    Write-ColoredText "`n❌ خطأ غير متوقع: $($_.Exception.Message)" 'Red'
    Write-ColoredText "تفاصيل الخطأ: $($_.ScriptStackTrace)" 'Red'
}
finally {
    Read-Host "`nاضغط Enter للخروج"
}