# دليل النسخ الاحتياطي والاستعادة - SaaS AI WhatsApp

## نظرة عامة

يوفر هذا النظام حلاً شاملاً للنسخ الاحتياطي والاستعادة لتطبيق SaaS AI WhatsApp، مما يضمن حماية البيانات والقدرة على الاستعادة السريعة في حالة الطوارئ.

## المكونات الرئيسية

### 1. Velero - نسخ احتياطي للكلستر
- **الغرض**: نسخ احتياطي شامل لموارد Kubernetes
- **التكرار**: يومي (2:00 صباحاً) وأسبوعي (1:00 صباحاً الأحد)
- **الاحتفاظ**: 30 يوم للنسخ اليومية، 90 يوم للنسخ الأسبوعية
- **التخزين**: AWS S3

### 2. نسخ احتياطي لقاعدة البيانات
- **الغرض**: نسخ احتياطي لبيانات PostgreSQL
- **التكرار**: كل 6 ساعات
- **النوع**: Full dump + WAL files للاستعادة المتزايدة
- **الضغط**: gzip لتوفير المساحة
- **التحقق**: اختبار سلامة النسخة الاحتياطية

### 3. نسخ احتياطي لـ Redis
- **الغرض**: نسخ احتياطي لبيانات التخزين المؤقت
- **التكرار**: كل 4 ساعات
- **النوع**: RDB snapshots
- **الضغط**: gzip

### 4. نسخ احتياطي لبيانات التطبيق
- **الغرض**: الملفات المرفوعة، السجلات، الإعدادات
- **التكرار**: يومي (3:00 صباحاً)
- **النوع**: tar.gz archives

## البنية التحتية

```
Backup System Architecture
├── Velero (Cluster Backup)
│   ├── Daily Backups (30 days retention)
│   ├── Weekly Full Backups (90 days retention)
│   └── Volume Snapshots
├── Database Backups
│   ├── PostgreSQL Dumps (every 6 hours)
│   ├── WAL Files (continuous)
│   └── Integrity Verification
├── Redis Backups
│   ├── RDB Snapshots (every 4 hours)
│   └── Compressed Storage
├── Application Data
│   ├── Uploaded Files
│   ├── Log Files
│   └── Configuration Files
└── Monitoring & Alerting
    ├── Backup Status Monitoring
    ├── Storage Usage Alerts
    └── Failure Notifications
```

## التثبيت والإعداد

### 1. متطلبات النظام

```bash
# تثبيت الأدوات المطلوبة
# Velero CLI
curl -fsSL -o velero-v1.12.0-linux-amd64.tar.gz https://github.com/vmware-tanzu/velero/releases/download/v1.12.0/velero-v1.12.0-linux-amd64.tar.gz
tar -xvf velero-v1.12.0-linux-amd64.tar.gz
sudo mv velero-v1.12.0-linux-amd64/velero /usr/local/bin/

# AWS CLI
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o "awscliv2.zip"
unzip awscliv2.zip
sudo ./aws/install

# kubectl (إذا لم يكن مثبتاً)
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
```

### 2. إعداد AWS S3

```bash
# إنشاء S3 bucket للنسخ الاحتياطية
aws s3 mb s3://saas-ai-whatsapp-backups --region us-west-2

# إعداد IAM policy
cat > velero-policy.json <<EOF
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "ec2:DescribeVolumes",
                "ec2:DescribeSnapshots",
                "ec2:CreateTags",
                "ec2:CreateVolume",
                "ec2:CreateSnapshot",
                "ec2:DeleteSnapshot"
            ],
            "Resource": "*"
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:DeleteObject",
                "s3:PutObject",
                "s3:AbortMultipartUpload",
                "s3:ListMultipartUploadParts"
            ],
            "Resource": [
                "arn:aws:s3:::saas-ai-whatsapp-backups/*"
            ]
        },
        {
            "Effect": "Allow",
            "Action": [
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::saas-ai-whatsapp-backups"
            ]
        }
    ]
}
EOF

# إنشاء IAM policy
aws iam create-policy \
    --policy-name VeleroBackupPolicy \
    --policy-document file://velero-policy.json

# إنشاء IAM user
aws iam create-user --user-name velero

# ربط policy بالمستخدم
aws iam attach-user-policy \
    --user-name velero \
    --policy-arn arn:aws:iam::ACCOUNT-ID:policy/VeleroBackupPolicy

# إنشاء access keys
aws iam create-access-key --user-name velero
```

### 3. تطبيق النظام

```bash
# تطبيق ملفات النسخ الاحتياطي
kubectl apply -f k8s/backup-recovery.yml

# التحقق من حالة التثبيت
kubectl get pods -n velero
kubectl get pods -n production | grep backup

# تشغيل سكريبت الإدارة
chmod +x scripts/backup-management.sh
./scripts/backup-management.sh install
```

## استخدام النظام

### 1. إنشاء نسخة احتياطية يدوية

```bash
# نسخة احتياطية شاملة
./scripts/backup-management.sh backup

# نسخة احتياطية لقاعدة البيانات فقط
./scripts/backup-management.sh backup-db

# نسخة احتياطية لـ Redis فقط
./scripts/backup-management.sh backup-redis
```

### 2. عرض النسخ الاحتياطية المتاحة

```bash
# عرض جميع النسخ الاحتياطية
./scripts/backup-management.sh list

# عرض حالة النظام
./scripts/backup-management.sh status
```

### 3. استعادة البيانات

```bash
# استعادة من نسخة احتياطية محددة
./scripts/backup-management.sh restore daily-backup-20240115-020000

# اختبار سلامة النسخة الاحتياطية
./scripts/backup-management.sh test weekly-full-backup-20240114-010000
```

### 4. الاستعادة في حالات الطوارئ

```bash
# استعادة كاملة للنظام (حالات الطوارئ فقط)
./scripts/backup-management.sh disaster-recovery
```

## المراقبة والتنبيهات

### 1. مراقبة حالة النسخ الاحتياطية

```bash
# فحص دوري كل ساعتين
kubectl get cronjob backup-monitoring -n production

# عرض سجلات المراقبة
kubectl logs -l job-name=backup-monitoring -n production
```

### 2. التنبيهات

يتم إرسال تنبيهات في الحالات التالية:
- عدم وجود نسخة احتياطية لأكثر من 25 ساعة
- امتلاء مساحة التخزين (أكثر من 1TB)
- فشل في عملية النسخ الاحتياطي
- مشاكل في الاتصال بـ S3

### 3. إعداد Slack للتنبيهات

```bash
# تحديث webhook URL في ConfigMap
kubectl patch configmap backup-monitoring -n production --patch='{
  "data": {
    "WEBHOOK_URL": "https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK"
  }
}'
```

## سياسات الاحتفاظ

| نوع النسخة الاحتياطية | التكرار | مدة الاحتفاظ | الحجم المتوقع |
|----------------------|---------|-------------|---------------|
| Velero Daily | يومي | 30 يوم | 50-100 GB |
| Velero Weekly | أسبوعي | 90 يوم | 50-100 GB |
| Database | كل 6 ساعات | 30 يوم | 10-50 GB |
| Redis | كل 4 ساعات | 7 أيام | 1-5 GB |
| Application Data | يومي | 30 يوم | 20-100 GB |

## استراتيجيات الاستعادة

### 1. استعادة جزئية (Partial Recovery)

```bash
# استعادة namespace محدد فقط
velero restore create partial-restore \
    --from-backup daily-backup-20240115-020000 \
    --include-namespaces production

# استعادة موارد محددة
velero restore create selective-restore \
    --from-backup daily-backup-20240115-020000 \
    --include-resources deployments,services,configmaps
```

### 2. استعادة قاعدة البيانات فقط

```bash
# تحميل أحدث نسخة احتياطية
aws s3 cp s3://saas-ai-whatsapp-backups/database/postgres_20240115_020000.sql.gz /tmp/

# فك الضغط والاستعادة
gunzip /tmp/postgres_20240115_020000.sql.gz
kubectl exec -it postgres-master-0 -n production -- psql -U postgres -d saas_ai_whatsapp < /tmp/postgres_20240115_020000.sql
```

### 3. استعادة Redis

```bash
# تحميل نسخة Redis الاحتياطية
aws s3 cp s3://saas-ai-whatsapp-backups/redis/redis_20240115_020000.rdb.gz /tmp/

# فك الضغط والاستعادة
gunzip /tmp/redis_20240115_020000.rdb.gz
kubectl cp /tmp/redis_20240115_020000.rdb production/redis-master-0:/data/dump.rdb
kubectl exec -it redis-master-0 -n production -- redis-cli DEBUG RESTART
```

## اختبار النظام

### 1. اختبار النسخ الاحتياطية

```bash
# اختبار شهري للنسخ الاحتياطية
#!/bin/bash
BACKUP_NAME="weekly-full-backup-$(date -d 'last sunday' +%Y%m%d)-010000"

# إنشاء namespace للاختبار
kubectl create namespace backup-test

# استعادة في namespace الاختبار
velero restore create test-restore-$(date +%Y%m%d) \
    --from-backup $BACKUP_NAME \
    --namespace-mappings production:backup-test

# التحقق من النتائج
kubectl get all -n backup-test

# تنظيف
kubectl delete namespace backup-test
```

### 2. محاكاة كارثة

```bash
# محاكاة فقدان البيانات (للاختبار فقط)
kubectl delete namespace production

# استعادة كاملة
./scripts/backup-management.sh disaster-recovery

# التحقق من الاستعادة
kubectl get pods -n production
kubectl exec -it postgres-master-0 -n production -- psql -U postgres -c "\dt"
```

## الأمان

### 1. تشفير النسخ الاحتياطية

```yaml
# إضافة تشفير S3
apiVersion: v1
kind: Secret
metadata:
  name: velero-encryption
  namespace: velero
type: Opaque
data:
  encryption-key: <base64-encoded-key>
```

### 2. التحكم في الوصول

```bash
# إنشاء RBAC للنسخ الاحتياطية
kubectl create clusterrole backup-operator \
    --verb=get,list,create,delete \
    --resource=backups,restores,schedules

kubectl create clusterrolebinding backup-operator-binding \
    --clusterrole=backup-operator \
    --user=backup-user
```

### 3. مراجعة الأمان

```bash
# فحص أذونات S3
aws s3api get-bucket-policy --bucket saas-ai-whatsapp-backups

# فحص تشفير البيانات
aws s3api get-bucket-encryption --bucket saas-ai-whatsapp-backups

# مراجعة access logs
aws s3api get-bucket-logging --bucket saas-ai-whatsapp-backups
```

## استكشاف الأخطاء

### 1. مشاكل شائعة

#### فشل النسخ الاحتياطي
```bash
# فحص سجلات Velero
kubectl logs deployment/velero -n velero

# فحص حالة BackupStorageLocation
kubectl get backupstoragelocation -n velero

# اختبار الاتصال بـ S3
aws s3 ls s3://saas-ai-whatsapp-backups
```

#### مشاكل الاستعادة
```bash
# فحص تفاصيل الاستعادة
velero restore describe <restore-name>

# فحص الأحداث
kubectl get events --sort-by=.metadata.creationTimestamp

# فحص حالة الـ pods
kubectl get pods -n production -o wide
```

#### مشاكل قاعدة البيانات
```bash
# فحص اتصال قاعدة البيانات
kubectl exec -it postgres-master-0 -n production -- pg_isready

# فحص سجلات PostgreSQL
kubectl logs postgres-master-0 -n production

# فحص مساحة القرص
kubectl exec -it postgres-master-0 -n production -- df -h
```

### 2. إجراءات الطوارئ

#### في حالة فشل النسخ الاحتياطي التلقائي
```bash
# إنشاء نسخة احتياطية يدوية فورية
./scripts/backup-management.sh backup

# فحص المساحة المتاحة
df -h
aws s3 ls s3://saas-ai-whatsapp-backups --recursive --human-readable --summarize

# تنظيف النسخ القديمة إذا لزم الأمر
./scripts/backup-management.sh cleanup
```

#### في حالة فقدان البيانات
```bash
# تحديد آخر نسخة احتياطية صالحة
./scripts/backup-management.sh list

# اختبار النسخة الاحتياطية قبل الاستعادة
./scripts/backup-management.sh test <backup-name>

# تنفيذ الاستعادة
./scripts/backup-management.sh restore <backup-name>
```

## الصيانة الدورية

### 1. مهام شهرية
- اختبار استعادة كاملة في بيئة منفصلة
- مراجعة سياسات الاحتفاظ
- فحص استخدام مساحة التخزين
- تحديث أوراق اعتماد AWS

### 2. مهام ربع سنوية
- مراجعة وتحديث خطة الاستعادة من الكوارث
- اختبار سيناريوهات الطوارئ المختلفة
- تدريب الفريق على إجراءات الاستعادة
- مراجعة وتحديث الوثائق

### 3. مهام سنوية
- مراجعة شاملة لاستراتيجية النسخ الاحتياطي
- تقييم أدوات وتقنيات جديدة
- تحديث خطة استمرارية الأعمال
- مراجعة متطلبات الامتثال والأمان

## الخلاصة

يوفر نظام النسخ الاحتياطي والاستعادة حماية شاملة لتطبيق SaaS AI WhatsApp مع:

✅ **نسخ احتياطية تلقائية متعددة المستويات**
✅ **استعادة سريعة ومرنة**
✅ **مراقبة وتنبيهات في الوقت الفعلي**
✅ **اختبار دوري لضمان الموثوقية**
✅ **أمان وتشفير متقدم**
✅ **إدارة سهلة عبر سكريبت موحد**

هذا النظام يضمن استمرارية الخدمة وحماية البيانات في جميع الظروف.