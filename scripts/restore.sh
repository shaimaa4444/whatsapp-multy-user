#!/bin/bash

# سكريبت استعادة النسخ الاحتياطية
# Backup Restore Script for WhatsApp SaaS

set -e

# المتغيرات
BACKUP_DIR="/backup"
RESTORE_DIR="/tmp/restore"

# الألوان
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

log() {
    echo -e "${GREEN}[$(date +'%Y-%m-%d %H:%M:%S')] $1${NC}"
}

log_error() {
    echo -e "${RED}[$(date +'%Y-%m-%d %H:%M:%S')] ERROR: $1${NC}"
}

log_warning() {
    echo -e "${YELLOW}[$(date +'%Y-%m-%d %H:%M:%S')] WARNING: $1${NC}"
}

log_info() {
    echo -e "${BLUE}[$(date +'%Y-%m-%d %H:%M:%S')] INFO: $1${NC}"
}

# دالة عرض المساعدة
show_help() {
    echo "استخدام: $0 [OPTIONS] BACKUP_FILE"
    echo ""
    echo "OPTIONS:"
    echo "  -h, --help          عرض هذه الرسالة"
    echo "  -l, --list          عرض قائمة النسخ الاحتياطية المتاحة"
    echo "  -f, --force         فرض الاستعادة بدون تأكيد"
    echo "  -d, --database-only استعادة قاعدة البيانات فقط"
    echo "  -r, --redis-only    استعادة Redis فقط"
    echo ""
    echo "أمثلة:"
    echo "  $0 whatsapp_saas_backup_20231201_120000.tar.gz"
    echo "  $0 -l"
    echo "  $0 -d backup.tar.gz"
}

# دالة عرض النسخ الاحتياطية المتاحة
list_backups() {
    log_info "النسخ الاحتياطية المتاحة:"
    echo ""
    
    if [ -d "$BACKUP_DIR" ]; then
        ls -la "$BACKUP_DIR"/*.tar.gz 2>/dev/null | while read -r line; do
            filename=$(echo "$line" | awk '{print $9}')
            size=$(echo "$line" | awk '{print $5}')
            date=$(echo "$line" | awk '{print $6" "$7" "$8}')
            
            if [ -n "$filename" ]; then
                basename_file=$(basename "$filename")
                echo "📁 $basename_file"
                echo "   📊 الحجم: $(numfmt --to=iec $size)"
                echo "   📅 التاريخ: $date"
                
                # عرض معلومات إضافية إذا وجدت
                info_file="${filename%.tar.gz}.info"
                if [ -f "$info_file" ]; then
                    echo "   ℹ️  معلومات إضافية متاحة"
                fi
                echo ""
            fi
        done
    else
        log_warning "مجلد النسخ الاحتياطية غير موجود: $BACKUP_DIR"
    fi
    
    # عرض النسخ من S3 إذا كان متاحاً
    if [ -n "${AWS_ACCESS_KEY_ID}" ] && [ -n "${BACKUP_S3_BUCKET}" ]; then
        log_info "النسخ الاحتياطية في S3:"
        aws s3 ls "s3://${BACKUP_S3_BUCKET}/backups/" --human-readable || log_warning "فشل في الوصول إلى S3"
    fi
}

# دالة التحقق من صحة النسخة الاحتياطية
validate_backup() {
    local backup_file="$1"
    
    log_info "التحقق من صحة النسخة الاحتياطية..."
    
    if [ ! -f "$backup_file" ]; then
        log_error "ملف النسخة الاحتياطية غير موجود: $backup_file"
        return 1
    fi
    
    # التحقق من صحة ملف tar
    if ! tar -tzf "$backup_file" >/dev/null 2>&1; then
        log_error "ملف النسخة الاحتياطية تالف أو غير صالح"
        return 1
    fi
    
    log "النسخة الاحتياطية صالحة"
    return 0
}

# دالة استخراج النسخة الاحتياطية
extract_backup() {
    local backup_file="$1"
    
    log_info "استخراج النسخة الاحتياطية..."
    
    # إنشاء مجلد الاستعادة
    rm -rf "$RESTORE_DIR"
    mkdir -p "$RESTORE_DIR"
    
    # استخراج الملفات
    if tar -xzf "$backup_file" -C "$RESTORE_DIR"; then
        log "تم استخراج النسخة الاحتياطية بنجاح"
        return 0
    else
        log_error "فشل في استخراج النسخة الاحتياطية"
        return 1
    fi
}

# دالة استعادة قاعدة البيانات
restore_database() {
    local backup_dir="$1"
    local db_file="$backup_dir/database.sql"
    
    if [ ! -f "$db_file" ]; then
        log_warning "ملف قاعدة البيانات غير موجود في النسخة الاحتياطية"
        return 1
    fi
    
    log_info "استعادة قاعدة البيانات..."
    
    # إنشاء نسخة احتياطية من قاعدة البيانات الحالية
    log_info "إنشاء نسخة احتياطية من قاعدة البيانات الحالية..."
    pg_dump -h db -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" > "/tmp/current_db_backup_$(date +%Y%m%d_%H%M%S).sql" || log_warning "فشل في إنشاء نسخة احتياطية من قاعدة البيانات الحالية"
    
    # حذف قاعدة البيانات الحالية وإعادة إنشائها
    log_info "إعادة إنشاء قاعدة البيانات..."
    dropdb -h db -U "${POSTGRES_USER}" "${POSTGRES_DB}" || log_warning "فشل في حذف قاعدة البيانات"
    createdb -h db -U "${POSTGRES_USER}" "${POSTGRES_DB}" || {
        log_error "فشل في إنشاء قاعدة البيانات"
        return 1
    }
    
    # استعادة البيانات
    if psql -h db -U "${POSTGRES_USER}" -d "${POSTGRES_DB}" < "$db_file"; then
        log "تم استعادة قاعدة البيانات بنجاح"
        return 0
    else
        log_error "فشل في استعادة قاعدة البيانات"
        return 1
    fi
}

# دالة استعادة Redis
restore_redis() {
    local backup_dir="$1"
    local redis_file="$backup_dir/redis.rdb"
    
    if [ ! -f "$redis_file" ]; then
        log_warning "ملف Redis غير موجود في النسخة الاحتياطية"
        return 1
    fi
    
    log_info "استعادة Redis..."
    
    # إيقاف Redis مؤقتاً
    redis-cli -h redis SHUTDOWN NOSAVE || log_warning "فشل في إيقاف Redis"
    
    # نسخ ملف RDB
    if docker cp "$redis_file" redis:/data/dump.rdb; then
        log "تم نسخ ملف Redis بنجاح"
    else
        log_error "فشل في نسخ ملف Redis"
        return 1
    fi
    
    # إعادة تشغيل Redis
    docker-compose -f docker-compose.prod.yml restart redis
    
    # انتظار تشغيل Redis
    sleep 5
    
    if redis-cli -h redis ping | grep -q PONG; then
        log "تم استعادة Redis بنجاح"
        return 0
    else
        log_error "فشل في استعادة Redis"
        return 1
    fi
}

# دالة استعادة الملفات
restore_files() {
    local backup_dir="$1"
    
    # استعادة ملفات الوسائط
    if [ -d "$backup_dir/media" ]; then
        log_info "استعادة ملفات الوسائط..."
        rm -rf /app/media
        cp -r "$backup_dir/media" /app/
        log "تم استعادة ملفات الوسائط بنجاح"
    fi
    
    # استعادة ملفات التكوين
    if [ -d "$backup_dir/config" ]; then
        log_info "استعادة ملفات التكوين..."
        cp "$backup_dir/config/.env.production" /app/ 2>/dev/null || log_warning "ملف .env.production غير موجود في النسخة الاحتياطية"
        log "تم استعادة ملفات التكوين"
    fi
}

# الدالة الرئيسية للاستعادة
restore_backup() {
    local backup_file="$1"
    local database_only="$2"
    local redis_only="$3"
    local force="$4"
    
    # التحقق من صحة النسخة الاحتياطية
    if ! validate_backup "$backup_file"; then
        exit 1
    fi
    
    # طلب التأكيد إذا لم يتم استخدام --force
    if [ "$force" != "true" ]; then
        echo -n "هل أنت متأكد من استعادة النسخة الاحتياطية؟ (y/N): "
        read -r confirmation
        if [ "$confirmation" != "y" ] && [ "$confirmation" != "Y" ]; then
            log_info "تم إلغاء عملية الاستعادة"
            exit 0
        fi
    fi
    
    # استخراج النسخة الاحتياطية
    if ! extract_backup "$backup_file"; then
        exit 1
    fi
    
    # العثور على مجلد النسخة الاحتياطية المستخرجة
    backup_extracted_dir=$(find "$RESTORE_DIR" -maxdepth 1 -type d -name "whatsapp_saas_backup_*" | head -1)
    
    if [ -z "$backup_extracted_dir" ]; then
        log_error "لم يتم العثور على مجلد النسخة الاحتياطية المستخرجة"
        exit 1
    fi
    
    log_info "بدء عملية الاستعادة من: $backup_extracted_dir"
    
    # الاستعادة حسب الخيارات
    if [ "$database_only" = "true" ]; then
        restore_database "$backup_extracted_dir"
    elif [ "$redis_only" = "true" ]; then
        restore_redis "$backup_extracted_dir"
    else
        # استعادة شاملة
        restore_database "$backup_extracted_dir"
        restore_redis "$backup_extracted_dir"
        restore_files "$backup_extracted_dir"
    fi
    
    # تنظيف الملفات المؤقتة
    rm -rf "$RESTORE_DIR"
    
    log "تم إنهاء عملية الاستعادة بنجاح! 🎉"
    log_info "يرجى إعادة تشغيل التطبيق للتأكد من تطبيق التغييرات"
}

# معالجة المعاملات
DATABASE_ONLY=false
REDIS_ONLY=false
FORCE=false
BACKUP_FILE=""

while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -l|--list)
            list_backups
            exit 0
            ;;
        -d|--database-only)
            DATABASE_ONLY=true
            shift
            ;;
        -r|--redis-only)
            REDIS_ONLY=true
            shift
            ;;
        -f|--force)
            FORCE=true
            shift
            ;;
        -*)
            log_error "خيار غير معروف: $1"
            show_help
            exit 1
            ;;
        *)
            BACKUP_FILE="$1"
            shift
            ;;
    esac
done

# التحقق من وجود ملف النسخة الاحتياطية
if [ -z "$BACKUP_FILE" ]; then
    log_error "يرجى تحديد ملف النسخة الاحتياطية"
    show_help
    exit 1
fi

# إضافة المسار الكامل إذا لم يكن موجوداً
if [[ "$BACKUP_FILE" != /* ]]; then
    BACKUP_FILE="$BACKUP_DIR/$BACKUP_FILE"
fi

# تشغيل عملية الاستعادة
restore_backup "$BACKUP_FILE" "$DATABASE_ONLY" "$REDIS_ONLY" "$FORCE"