# دليل تثبيت Docker على Windows

## متطلبات النظام

### الحد الأدنى للمتطلبات:
- Windows 10 64-bit: Pro, Enterprise, أو Education (Build 16299 أو أحدث)
- Windows 11 64-bit: Home أو Pro version 21H2 أو أحدث
- تفعيل Hyper-V و Containers Windows features
- BIOS-level hardware virtualization support يجب أن يكون مُفعل في BIOS

## طريقة التثبيت

### الطريقة الأولى: Docker Desktop (الموصى بها)

1. **تحميل Docker Desktop:**
   - اذهب إلى: https://www.docker.com/products/docker-desktop/
   - اضغط على "Download for Windows"
   - حمل ملف `Docker Desktop Installer.exe`

2. **تثبيت Docker Desktop:**
   ```powershell
   # تشغيل المثبت كمدير
   Start-Process -FilePath "Docker Desktop Installer.exe" -Verb RunAs
   ```

3. **تكوين Docker Desktop:**
   - بعد التثبيت، أعد تشغيل الكمبيوتر
   - افتح Docker Desktop من قائمة Start
   - اتبع معالج الإعداد الأولي
   - تأكد من تفعيل WSL 2 integration

### الطريقة الثانية: تثبيت يدوي

1. **تفعيل Windows Features:**
   ```powershell
   # تشغيل PowerShell كمدير
   Enable-WindowsOptionalFeature -Online -FeatureName containers -All
   Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All
   ```

2. **تثبيت WSL 2:**
   ```powershell
   # تفعيل WSL
   dism.exe /online /enable-feature /featurename:Microsoft-Windows-Subsystem-Linux /all /norestart
   
   # تفعيل Virtual Machine Platform
   dism.exe /online /enable-feature /featurename:VirtualMachinePlatform /all /norestart
   
   # إعادة التشغيل مطلوبة
   Restart-Computer
   
   # تحديث WSL إلى الإصدار 2
   wsl --set-default-version 2
   ```

3. **تحميل وتثبيت Docker Engine:**
   ```powershell
   # تحميل Docker
   Invoke-WebRequest -Uri "https://download.docker.com/win/static/stable/x86_64/docker-20.10.21.zip" -OutFile "docker.zip"
   
   # استخراج الملفات
   Expand-Archive -Path "docker.zip" -DestinationPath "C:\Program Files"
   
   # إضافة Docker إلى PATH
   $env:PATH += ";C:\Program Files\docker"
   [Environment]::SetEnvironmentVariable("PATH", $env:PATH, [EnvironmentVariableTarget]::Machine)
   ```

## تثبيت Docker Compose

### مع Docker Desktop:
Docker Compose يأتي مُثبت مسبقاً مع Docker Desktop.

### تثبيت منفصل:
```powershell
# تحميل Docker Compose
$dockerComposeVersion = "v2.23.0"
Invoke-WebRequest -Uri "https://github.com/docker/compose/releases/download/$dockerComposeVersion/docker-compose-windows-x86_64.exe" -OutFile "C:\Program Files\Docker\docker-compose.exe"

# إضافة إلى PATH إذا لم يكن موجود
$env:PATH += ";C:\Program Files\Docker"
[Environment]::SetEnvironmentVariable("PATH", $env:PATH, [EnvironmentVariableTarget]::Machine)
```

## التحقق من التثبيت

```powershell
# التحقق من Docker
docker --version
docker run hello-world

# التحقق من Docker Compose
docker-compose --version
# أو
docker compose version
```

## إعداد Docker لمشروع SaaS WhatsApp AI

1. **إنشاء مجلد للمشروع:**
   ```powershell
   cd "C:\Users\TMCLOQ\Desktop\مشاريع\SaaS AI Whatsapp"
   ```

2. **نسخ ملف البيئة:**
   ```powershell
   Copy-Item '.env.example' '.env'
   ```

3. **تحرير متغيرات البيئة:**
   ```powershell
   notepad .env
   ```

4. **بناء الحاويات:**
   ```powershell
   # بناء جميع الخدمات
   docker-compose build
   
   # أو بناء خدمة محددة
   docker-compose build backend
   docker-compose build frontend
   ```

5. **تشغيل المشروع:**
   ```powershell
   # تشغيل جميع الخدمات
   docker-compose up -d
   
   # عرض حالة الخدمات
   docker-compose ps
   
   # عرض السجلات
   docker-compose logs -f
   ```

## حل المشاكل الشائعة

### مشكلة: "Docker daemon is not running"
```powershell
# تشغيل Docker Desktop
Start-Process "C:\Program Files\Docker\Docker\Docker Desktop.exe"

# أو إعادة تشغيل خدمة Docker
Restart-Service docker
```

### مشكلة: "WSL 2 installation is incomplete"
```powershell
# تحديث WSL kernel
wsl --update

# تعيين WSL 2 كافتراضي
wsl --set-default-version 2
```

### مشكلة: "Hyper-V is not enabled"
```powershell
# تفعيل Hyper-V
Enable-WindowsOptionalFeature -Online -FeatureName Microsoft-Hyper-V -All

# إعادة التشغيل مطلوبة
Restart-Computer
```

### مشكلة: "Access denied" أثناء التثبيت
```powershell
# تشغيل PowerShell كمدير
Start-Process powershell -Verb runAs

# أو استخدام الأمر مع صلاحيات المدير
Start-Process -FilePath "installer.exe" -Verb RunAs
```

## أوامر Docker المفيدة للمشروع

```powershell
# عرض الحاويات النشطة
docker ps

# عرض جميع الحاويات
docker ps -a

# عرض الصور
docker images

# تنظيف الموارد غير المستخدمة
docker system prune -f

# إيقاف جميع الحاويات
docker-compose down

# إعادة بناء وتشغيل
docker-compose up --build -d

# الدخول إلى حاوية
docker-compose exec backend bash
docker-compose exec frontend sh

# عرض سجلات خدمة محددة
docker-compose logs -f backend
docker-compose logs -f frontend
```

## نصائح للأداء

1. **تخصيص الذاكرة:**
   - افتح Docker Desktop Settings
   - اذهب إلى Resources > Advanced
   - زد Memory إلى 4GB على الأقل
   - زد CPU cores إلى 2 على الأقل

2. **تحسين القرص:**
   - استخدم SSD إذا كان متاحاً
   - تأكد من وجود مساحة كافية (10GB على الأقل)

3. **تحسين الشبكة:**
   - تأكد من أن Windows Defender لا يحجب Docker
   - أضف مجلد المشروع إلى استثناءات الحماية

## الخطوات التالية

بعد تثبيت Docker بنجاح:

1. انتقل إلى مجلد المشروع
2. اتبع تعليمات README.md
3. استخدم Makefile للأوامر المختصرة:
   ```powershell
   make help
   make prod-build
   make prod-up
   ```

## الدعم والمساعدة

- [Docker Documentation](https://docs.docker.com/)
- [Docker Desktop for Windows](https://docs.docker.com/desktop/windows/)
- [WSL 2 Documentation](https://docs.microsoft.com/en-us/windows/wsl/)
- [مجتمع Docker](https://forums.docker.com/)

---

**ملاحظة:** هذا الدليل مُحدث لإصدارات Docker الحديثة. تأكد من تحديث Docker Desktop بانتظام للحصول على أحدث الميزات والإصلاحات الأمنية.