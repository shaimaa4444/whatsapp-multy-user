#!/bin/bash

# سكريبت النشر التلقائي لتطبيق WhatsApp SaaS
# Deploy Script for WhatsApp SaaS Application

set -e  # إيقاف السكريبت عند حدوث خطأ

# الألوان للرسائل
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# دالة طباعة الرسائل الملونة
print_message() {
    echo -e "${2}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

print_success() {
    print_message "✅ $1" "$GREEN"
}

print_error() {
    print_message "❌ $1" "$RED"
}

print_warning() {
    print_message "⚠️  $1" "$YELLOW"
}

print_info() {
    print_message "ℹ️  $1" "$BLUE"
}

# التحقق من وجود Docker
check_docker() {
    if ! command -v docker &> /dev/null; then
        print_error "Docker غير مثبت. يرجى تثبيت Docker أولاً."
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose غير مثبت. يرجى تثبيت Docker Compose أولاً."
        exit 1
    fi
    
    print_success "Docker و Docker Compose متوفران"
}

# التحقق من ملف البيئة
check_env_file() {
    if [ ! -f ".env.production" ]; then
        print_error "ملف .env.production غير موجود"
        print_info "يرجى إنشاء ملف .env.production وتعبئة المتغيرات المطلوبة"
        exit 1
    fi
    
    print_success "ملف البيئة موجود"
}

# إنشاء النسخة الاحتياطية
create_backup() {
    print_info "إنشاء نسخة احتياطية من قاعدة البيانات..."
    
    BACKUP_DIR="./backups/$(date +'%Y%m%d_%H%M%S')"
    mkdir -p "$BACKUP_DIR"
    
    # نسخ احتياطية من قاعدة البيانات
    if docker-compose -f docker-compose.prod.yml ps db | grep -q "Up"; then
        docker-compose -f docker-compose.prod.yml exec -T db pg_dump -U whatsapp_user whatsapp_saas_prod > "$BACKUP_DIR/database.sql"
        print_success "تم إنشاء النسخة الاحتياطية في $BACKUP_DIR"
    else
        print_warning "قاعدة البيانات غير متاحة للنسخ الاحتياطي"
    fi
}

# بناء الصور
build_images() {
    print_info "بناء صور Docker..."
    
    docker-compose -f docker-compose.prod.yml build --no-cache
    
    print_success "تم بناء الصور بنجاح"
}

# تشغيل الاختبارات
run_tests() {
    print_info "تشغيل الاختبارات..."
    
    # تشغيل الاختبارات في حاوية مؤقتة
    docker-compose -f docker-compose.yml run --rm web python -m pytest tests/ -v
    
    if [ $? -eq 0 ]; then
        print_success "جميع الاختبارات نجحت"
    else
        print_error "فشلت بعض الاختبارات"
        exit 1
    fi
}

# نشر التطبيق
deploy_application() {
    print_info "نشر التطبيق..."
    
    # إيقاف الخدمات القديمة
    docker-compose -f docker-compose.prod.yml down
    
    # تشغيل الخدمات الجديدة
    docker-compose -f docker-compose.prod.yml up -d
    
    # انتظار تشغيل الخدمات
    print_info "انتظار تشغيل الخدمات..."
    sleep 30
    
    # التحقق من حالة الخدمات
    if docker-compose -f docker-compose.prod.yml ps | grep -q "Up"; then
        print_success "تم نشر التطبيق بنجاح"
    else
        print_error "فشل في نشر التطبيق"
        docker-compose -f docker-compose.prod.yml logs
        exit 1
    fi
}

# تشغيل migrations قاعدة البيانات
run_migrations() {
    print_info "تشغيل migrations قاعدة البيانات..."
    
    docker-compose -f docker-compose.prod.yml exec web python manage.py migrate
    
    print_success "تم تشغيل migrations بنجاح"
}

# جمع الملفات الثابتة
collect_static() {
    print_info "جمع الملفات الثابتة..."
    
    docker-compose -f docker-compose.prod.yml exec web python manage.py collectstatic --noinput
    
    print_success "تم جمع الملفات الثابتة بنجاح"
}

# فحص صحة التطبيق
health_check() {
    print_info "فحص صحة التطبيق..."
    
    # انتظار تشغيل التطبيق
    sleep 10
    
    # فحص endpoint الصحة
    if curl -f http://localhost/health > /dev/null 2>&1; then
        print_success "التطبيق يعمل بشكل صحيح"
    else
        print_error "التطبيق لا يستجيب"
        docker-compose -f docker-compose.prod.yml logs web
        exit 1
    fi
}

# تنظيف الصور القديمة
cleanup() {
    print_info "تنظيف الصور القديمة..."
    
    docker image prune -f
    docker volume prune -f
    
    print_success "تم التنظيف بنجاح"
}

# الدالة الرئيسية
main() {
    print_info "بدء عملية النشر..."
    
    check_docker
    check_env_file
    
    # إنشاء نسخة احتياطية إذا كان التطبيق يعمل
    if docker-compose -f docker-compose.prod.yml ps | grep -q "Up"; then
        create_backup
    fi
    
    build_images
    run_tests
    deploy_application
    run_migrations
    collect_static
    health_check
    cleanup
    
    print_success "تم النشر بنجاح! 🎉"
    print_info "يمكنك الوصول للتطبيق على: http://localhost"
    print_info "لوحة المراقبة Grafana: http://localhost:3000"
    print_info "Prometheus: http://localhost:9090"
}

# تشغيل السكريبت
if [ "$1" = "--help" ] || [ "$1" = "-h" ]; then
    echo "استخدام: ./deploy.sh [OPTIONS]"
    echo "OPTIONS:"
    echo "  --help, -h     عرض هذه الرسالة"
    echo "  --no-tests     تخطي الاختبارات"
    echo "  --no-backup    تخطي النسخة الاحتياطية"
    exit 0
fi

# تشغيل الدالة الرئيسية
main "$@"