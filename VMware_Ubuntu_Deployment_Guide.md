# دليل نشر المشروع على VMware Ubuntu 22.04

## نظرة عامة
هذا الدليل يوضح خطوات نشر منصة SaaS WhatsApp AI على VMware باستخدام Ubuntu 22.04 LTS.

## المتطلبات الأساسية

### متطلبات VMware
- VMware Workstation Pro 16+ أو VMware ESXi 7.0+
- Ubuntu 22.04 LTS ISO
- 8GB+ RAM (موصى به 16GB)
- 100GB+ مساحة تخزين
- 4+ CPU cores
- اتصال إنترنت مستقر

### متطلبات الشبكة
- عنوان IP ثابت (اختياري)
- فتح المنافذ المطلوبة
- DNS resolution

## الخطوة 1: إعداد VMware والـ Ubuntu

### إنشاء Virtual Machine

```bash
# إعدادات VM الموصى بها:
- OS: Ubuntu 22.04 LTS (64-bit)
- RAM: 16GB
- Storage: 100GB (Thin Provisioned)
- CPU: 4 cores
- Network: NAT أو Bridged
```

### تثبيت Ubuntu 22.04

1. تحميل Ubuntu 22.04 LTS من الموقع الرسمي
2. إنشاء VM جديدة في VMware
3. تثبيت Ubuntu مع الإعدادات التالية:
   - Username: `saas-admin`
   - Enable SSH server
   - Install OpenSSH server

### إعداد الشبكة

```bash
# التحقق من عنوان IP
ip addr show

# إعداد IP ثابت (اختياري)
sudo nano /etc/netplan/00-installer-config.yaml

# مثال على إعداد IP ثابت:
network:
  version: 2
  ethernets:
    ens33:
      dhcp4: false
      addresses:
        - 192.168.1.100/24
      gateway4: 192.168.1.1
      nameservers:
        addresses:
          - 8.8.8.8
          - 8.8.4.4

# تطبيق الإعدادات
sudo netplan apply
```

## الخطوة 2: إعداد النظام الأساسي

### تحديث النظام

```bash
# تحديث قوائم الحزم
sudo apt update

# ترقية النظام
sudo apt upgrade -y

# تثبيت الأدوات الأساسية
sudo apt install -y curl wget git vim htop tree unzip

# إعادة تشغيل النظام
sudo reboot
```

### إعداد Firewall

```bash
# تفعيل UFW
sudo ufw enable

# السماح بـ SSH
sudo ufw allow ssh

# فتح المنافذ المطلوبة للمشروع
sudo ufw allow 80/tcp      # HTTP
sudo ufw allow 443/tcp     # HTTPS
sudo ufw allow 3000/tcp    # Frontend Billing
sudo ufw allow 8000/tcp    # Backend API
sudo ufw allow 3001/tcp    # Grafana
sudo ufw allow 9090/tcp    # Prometheus
sudo ufw allow 5601/tcp    # Kibana
sudo ufw allow 9000/tcp    # MinIO
sudo ufw allow 9001/tcp    # MinIO Console
sudo ufw allow 5555/tcp    # Flower
sudo ufw allow 8080/tcp    # Adminer
sudo ufw allow 8081/tcp    # Redis Commander

# عرض حالة Firewall
sudo ufw status
```

## الخطوة 3: تثبيت Docker و Docker Compose

### تثبيت Docker

```bash
# إزالة إصدارات Docker القديمة
sudo apt remove docker docker-engine docker.io containerd runc

# تثبيت المتطلبات
sudo apt install -y apt-transport-https ca-certificates curl gnupg lsb-release

# إضافة GPG key الخاص بـ Docker
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg

# إضافة repository
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg] https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# تحديث قوائم الحزم
sudo apt update

# تثبيت Docker
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-compose-plugin

# إضافة المستخدم لمجموعة docker
sudo usermod -aG docker $USER

# تفعيل Docker للبدء التلقائي
sudo systemctl enable docker
sudo systemctl start docker

# إعادة تسجيل الدخول لتطبيق التغييرات
newgrp docker

# التحقق من التثبيت
docker --version
docker compose version
```

### تحسين إعدادات Docker

```bash
# إنشاء ملف إعدادات Docker
sudo mkdir -p /etc/docker
sudo tee /etc/docker/daemon.json > /dev/null <<EOF
{
  "log-driver": "json-file",
  "log-opts": {
    "max-size": "10m",
    "max-file": "3"
  },
  "storage-driver": "overlay2"
}
EOF

# إعادة تشغيل Docker
sudo systemctl restart docker
```

## الخطوة 4: تثبيت Node.js (للـ Frontend)

```bash
# تثبيت Node.js 18.x
curl -fsSL https://deb.nodesource.com/setup_18.x | sudo -E bash -
sudo apt install -y nodejs

# التحقق من التثبيت
node --version
npm --version

# تثبيت PM2 لإدارة العمليات
sudo npm install -g pm2
```

## الخطوة 5: نشر المشروع

### استنساخ المشروع

```bash
# إنشاء مجلد للمشاريع
mkdir -p ~/projects
cd ~/projects

# استنساخ المشروع
git clone <repository-url>
cd "SaaS AI Whatsapp"

# التحقق من الهيكل
ls -la
```

### إعداد متغيرات البيئة

```bash
# نسخ ملف البيئة
cp backend/.env.example backend/.env

# تحرير متغيرات البيئة
nano backend/.env
```

#### مثال على ملف .env:

```env
# Database
DATABASE_URL=postgresql://saas_user:secure_password@postgres:5432/saas_whatsapp
REDIS_URL=redis://redis:6379/0

# Security
JWT_SECRET=your-super-secure-jwt-secret-key-here
ENCRYPTION_KEY=your-32-character-encryption-key

# WhatsApp Business API
WHATSAPP_API_TOKEN=your-whatsapp-business-api-token
WEBHOOK_SECRET=your-webhook-verification-token
WHATSAPP_PHONE_NUMBER_ID=your-phone-number-id

# AI APIs
OPENAI_API_KEY=your-openai-api-key
ANTHROPIC_API_KEY=your-anthropic-api-key
GEMINI_API_KEY=your-google-gemini-api-key

# MinIO (S3-compatible storage)
MINIO_ROOT_USER=minioadmin
MINIO_ROOT_PASSWORD=minioadmin123
MINIO_ENDPOINT=http://minio:9000
MINIO_BUCKET_NAME=saas-whatsapp-files

# Email Configuration
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=noreply@yourcompany.com

# Monitoring
PROMETHEUS_URL=http://prometheus:9090
GRAFANA_ADMIN_PASSWORD=admin123

# Environment
ENVIRONMENT=production
DEBUG=false
LOG_LEVEL=INFO
```

### تشغيل المشروع

```bash
# الانتقال لمجلد backend
cd backend

# بناء وتشغيل جميع الخدمات
docker compose up -d --build

# التحقق من حالة الخدمات
docker compose ps

# عرض السجلات
docker compose logs -f
```

### إعداد Frontend Billing

```bash
# في terminal جديد
cd ~/projects/"SaaS AI Whatsapp"/frontend-billing

# تثبيت التبعيات
npm install

# إنشاء ملف البيئة
cp .env.example .env.local
nano .env.local

# تشغيل Frontend في وضع الإنتاج
npm run build
npm run start

# أو استخدام PM2
pm2 start npm --name "frontend-billing" -- start
pm2 save
pm2 startup
```

## الخطوة 6: التحقق من التثبيت

### فحص الخدمات

```bash
# التحقق من Docker containers
docker compose ps

# فحص استخدام الموارد
docker stats

# فحص السجلات
docker compose logs backend
docker compose logs postgres
docker compose logs redis
```

### اختبار الاتصال

```bash
# اختبار Backend API
curl http://localhost:8000/health

# اختبار Frontend
curl http://localhost:3000

# اختبار قاعدة البيانات
docker compose exec postgres pg_isready

# اختبار Redis
docker compose exec redis redis-cli ping
```

### الوصول للوحات المراقبة

- **Frontend Billing**: http://VM_IP:3000
- **Backend API**: http://VM_IP:8000
- **Grafana**: http://VM_IP:3001 (admin/admin)
- **Prometheus**: http://VM_IP:9090
- **Kibana**: http://VM_IP:5601
- **MinIO Console**: http://VM_IP:9001
- **Flower**: http://VM_IP:5555
- **Adminer**: http://VM_IP:8080

## الخطوة 7: إعداد النسخ الاحتياطي

### إعداد النسخ الاحتياطي التلقائي

```bash
# إنشاء مجلد للنسخ الاحتياطي
sudo mkdir -p /backup/saas-whatsapp
sudo chown $USER:$USER /backup/saas-whatsapp

# إنشاء سكريبت النسخ الاحتياطي
cat > ~/backup.sh << 'EOF'
#!/bin/bash

# متغيرات
BACKUP_DIR="/backup/saas-whatsapp"
DATE=$(date +"%Y%m%d_%H%M%S")
PROJECT_DIR="$HOME/projects/SaaS AI Whatsapp"

# إنشاء مجلد النسخة الاحتياطية
mkdir -p "$BACKUP_DIR/$DATE"

# نسخ احتياطي لقاعدة البيانات
cd "$PROJECT_DIR/backend"
docker compose exec -T postgres pg_dump -U saas_user saas_whatsapp > "$BACKUP_DIR/$DATE/database.sql"

# نسخ احتياطي للملفات
tar -czf "$BACKUP_DIR/$DATE/project_files.tar.gz" -C "$HOME/projects" "SaaS AI Whatsapp"

# نسخ احتياطي لـ Docker volumes
docker run --rm -v saas-ai-whatsapp_postgres_data:/data -v "$BACKUP_DIR/$DATE":/backup alpine tar czf /backup/postgres_volume.tar.gz -C /data .
docker run --rm -v saas-ai-whatsapp_redis_data:/data -v "$BACKUP_DIR/$DATE":/backup alpine tar czf /backup/redis_volume.tar.gz -C /data .

# حذف النسخ الاحتياطية الأقدم من 7 أيام
find "$BACKUP_DIR" -type d -mtime +7 -exec rm -rf {} +

echo "Backup completed: $BACKUP_DIR/$DATE"
EOF

# جعل السكريبت قابل للتنفيذ
chmod +x ~/backup.sh

# إضافة مهمة cron للنسخ الاحتياطي اليومي
(crontab -l 2>/dev/null; echo "0 2 * * * $HOME/backup.sh") | crontab -
```

## الخطوة 8: مراقبة النظام

### إعداد مراقبة الموارد

```bash
# تثبيت htop للمراقبة
sudo apt install -y htop iotop nethogs

# مراقبة استخدام Docker
watch docker stats

# مراقبة مساحة القرص
df -h
du -sh ~/projects/"SaaS AI Whatsapp"
```

### إعداد التنبيهات

```bash
# إنشاء سكريبت مراقبة
cat > ~/monitor.sh << 'EOF'
#!/bin/bash

# فحص استخدام القرص
DISK_USAGE=$(df / | awk 'NR==2 {print $5}' | sed 's/%//')
if [ $DISK_USAGE -gt 80 ]; then
    echo "Warning: Disk usage is ${DISK_USAGE}%" | mail -s "Disk Space Alert" admin@yourcompany.com
fi

# فحص استخدام الذاكرة
MEM_USAGE=$(free | awk 'NR==2{printf "%.0f", $3*100/$2}')
if [ $MEM_USAGE -gt 90 ]; then
    echo "Warning: Memory usage is ${MEM_USAGE}%" | mail -s "Memory Alert" admin@yourcompany.com
fi

# فحص حالة Docker containers
cd "$HOME/projects/SaaS AI Whatsapp/backend"
FAILED_CONTAINERS=$(docker compose ps --filter "status=exited" --format "table {{.Service}}" | tail -n +2)
if [ ! -z "$FAILED_CONTAINERS" ]; then
    echo "Failed containers: $FAILED_CONTAINERS" | mail -s "Container Alert" admin@yourcompany.com
fi
EOF

chmod +x ~/monitor.sh

# إضافة مهمة cron للمراقبة كل 15 دقيقة
(crontab -l 2>/dev/null; echo "*/15 * * * * $HOME/monitor.sh") | crontab -
```

## الخطوة 9: الأمان والصيانة

### تحديثات الأمان

```bash
# إعداد التحديثات التلقائية
sudo apt install -y unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades

# تكوين التحديثات التلقائية
sudo nano /etc/apt/apt.conf.d/50unattended-upgrades
```

### إعداد SSL (اختياري)

```bash
# تثبيت Certbot
sudo apt install -y certbot

# الحصول على شهادة SSL (إذا كان لديك domain)
sudo certbot certonly --standalone -d yourdomain.com

# إعداد تجديد تلقائي
(crontab -l 2>/dev/null; echo "0 12 * * * /usr/bin/certbot renew --quiet") | crontab -
```

## استكشاف الأخطاء

### مشاكل شائعة وحلولها

#### 1. فشل في بدء الخدمات

```bash
# فحص السجلات
docker compose logs [service_name]

# إعادة تشغيل خدمة محددة
docker compose restart [service_name]

# إعادة بناء الخدمات
docker compose up -d --build --force-recreate
```

#### 2. مشاكل الذاكرة

```bash
# فحص استخدام الذاكرة
free -h
docker stats

# تنظيف Docker
docker system prune -a
docker volume prune
```

#### 3. مشاكل الشبكة

```bash
# فحص المنافذ
sudo netstat -tlnp
sudo ufw status

# اختبار الاتصال
telnet localhost 8000
curl -I http://localhost:8000/health
```

#### 4. مشاكل قاعدة البيانات

```bash
# الاتصال بقاعدة البيانات
docker compose exec postgres psql -U saas_user -d saas_whatsapp

# فحص حالة قاعدة البيانات
docker compose exec postgres pg_isready

# عرض العمليات النشطة
docker compose exec postgres psql -U saas_user -d saas_whatsapp -c "SELECT * FROM pg_stat_activity;"
```

## الصيانة الدورية

### مهام يومية
- مراقبة السجلات
- فحص استخدام الموارد
- التحقق من حالة الخدمات

### مهام أسبوعية
- تحديث النظام
- تنظيف Docker
- مراجعة النسخ الاحتياطية

### مهام شهرية
- تحديث التبعيات
- مراجعة الأمان
- تحليل الأداء

## الخلاصة

بعد اتباع هذا الدليل، ستحصل على:

✅ منصة SaaS WhatsApp AI مُثبتة بالكامل على VMware Ubuntu 22.04
✅ جميع الخدمات تعمل في حاويات Docker
✅ نظام مراقبة شامل
✅ نسخ احتياطي تلقائي
✅ إعدادات أمان أساسية
✅ مراقبة وتنبيهات

**ملاحظة مهمة**: تأكد من تغيير جميع كلمات المرور الافتراضية وإعداد شهادات SSL قبل النشر في بيئة الإنتاج.

## الدعم

للحصول على المساعدة:
- راجع ملف README.md الرئيسي
- تحقق من السجلات: `docker compose logs -f`
- تواصل مع فريق الدعم

---

**تم إنشاء هذا الدليل خصيصاً لنشر المشروع على VMware Ubuntu 22.04**