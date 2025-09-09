# نظام المراقبة الشامل - SaaS AI WhatsApp

نظام مراقبة متكامل يوفر مراقبة شاملة لتطبيق SaaS AI WhatsApp باستخدام أحدث التقنيات.

## 🏗️ المكونات الأساسية

### 1. Prometheus - جمع المقاييس
- **الوظيفة**: جمع وتخزين المقاييس من جميع مكونات النظام
- **البورت**: 9090
- **التكوين**: `prometheus/prometheus.yml`
- **القواعد**: `prometheus/rules/alerts.yml`

### 2. Grafana - لوحات المراقبة
- **الوظيفة**: عرض المقاييس والرسوم البيانية
- **البورت**: 3000
- **المستخدم الافتراضي**: admin / admin123
- **التكوين**: `grafana/grafana.ini`
- **اللوحات**: `grafana/dashboards/`

### 3. AlertManager - إدارة التنبيهات
- **الوظيفة**: إرسال التنبيهات عبر Email/Slack/Webhook
- **البورت**: 9093
- **التكوين**: `alertmanager/alertmanager.yml`

### 4. Loki - جمع السجلات
- **الوظيفة**: جمع وتخزين سجلات النظام
- **البورت**: 3100
- **التكوين**: `loki/loki.yml`

### 5. Promtail - وكيل السجلات
- **الوظيفة**: جمع السجلات من الحاويات والملفات
- **التكوين**: `promtail/promtail.yml`

### 6. Jaeger - تتبع التوزيع
- **الوظيفة**: تتبع الطلبات عبر الخدمات المختلفة
- **البورت**: 16686 (UI), 14268 (HTTP)

### 7. Node Exporter - مقاييس النظام
- **الوظيفة**: جمع مقاييس الخادم (CPU, Memory, Disk)
- **البورت**: 9100

### 8. Redis Exporter - مقاييس Redis
- **الوظيفة**: مراقبة أداء Redis
- **البورت**: 9121

### 9. PostgreSQL Exporter - مقاييس قاعدة البيانات
- **الوظيفة**: مراقبة أداء PostgreSQL
- **البورت**: 9187

### 10. cAdvisor - مقاييس الحاويات
- **الوظيفة**: مراقبة استخدام موارد Docker
- **البورت**: 8080

## 🚀 التشغيل السريع

### 1. تشغيل نظام المراقبة
```bash
# تشغيل جميع خدمات المراقبة
docker-compose -f docker-compose.monitoring.yml up -d

# التحقق من حالة الخدمات
docker-compose -f docker-compose.monitoring.yml ps

# عرض السجلات
docker-compose -f docker-compose.monitoring.yml logs -f
```

### 2. الوصول للخدمات
- **Grafana**: http://localhost:3000 (admin/admin123)
- **Prometheus**: http://localhost:9090
- **AlertManager**: http://localhost:9093
- **Jaeger**: http://localhost:16686
- **Loki**: http://localhost:3100

### 3. إيقاف النظام
```bash
docker-compose -f docker-compose.monitoring.yml down
```

## 📊 لوحات المراقبة

### اللوحة الرئيسية
- **الملف**: `grafana/dashboards/saas-whatsapp-dashboard.json`
- **المحتوى**:
  - صحة التطبيق
  - طلبات HTTP
  - أوقات الاستجابة
  - رموز الحالة
  - اتصالات قاعدة البيانات
  - موارد النظام
  - استخدام WhatsApp API
  - خدمات الذكاء الاصطناعي
  - أداء التخزين المؤقت
  - المقاييس التجارية
  - معدل الأخطاء
  - المستخدمين النشطين
  - تحديد المعدل
  - الأحداث الأمنية

## 🔔 التنبيهات

### أنواع التنبيهات
1. **تنبيهات التطبيق**:
   - انقطاع الخدمة
   - بطء الاستجابة
   - معدل أخطاء عالي
   - فشل فحوصات الصحة

2. **تنبيهات البنية التحتية**:
   - استخدام عالي للـ CPU
   - نفاد الذاكرة
   - امتلاء القرص الصلب
   - مشاكل الشبكة

3. **تنبيهات قاعدة البيانات**:
   - اتصالات كثيرة
   - استعلامات بطيئة
   - مساحة تخزين منخفضة

4. **تنبيهات الأمان**:
   - محاولات دخول مشبوهة
   - طلبات غير مصرح بها
   - أنشطة غير طبيعية

### تكوين التنبيهات
```yaml
# في alertmanager/alertmanager.yml
route:
  group_by: ['alertname', 'severity']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'default'
  routes:
    - match:
        severity: critical
      receiver: 'critical-alerts'
    - match:
        severity: warning
      receiver: 'warning-alerts'
```

## 📈 المقاييس المراقبة

### مقاييس التطبيق
- `http_requests_total`: إجمالي طلبات HTTP
- `http_request_duration_seconds`: مدة طلبات HTTP
- `http_requests_in_flight`: الطلبات الجارية
- `database_connections_active`: اتصالات قاعدة البيانات النشطة
- `cache_hits_total`: نجاحات التخزين المؤقت
- `whatsapp_api_calls_total`: استدعاءات WhatsApp API
- `ai_service_requests_total`: طلبات خدمة الذكاء الاصطناعي

### مقاييس النظام
- `node_cpu_seconds_total`: استخدام المعالج
- `node_memory_MemAvailable_bytes`: الذاكرة المتاحة
- `node_filesystem_avail_bytes`: مساحة القرص المتاحة
- `node_network_receive_bytes_total`: البيانات المستلمة
- `node_network_transmit_bytes_total`: البيانات المرسلة

### مقاييس الحاويات
- `container_cpu_usage_seconds_total`: استخدام المعالج للحاوية
- `container_memory_usage_bytes`: استخدام الذاكرة للحاوية
- `container_network_receive_bytes_total`: شبكة الحاوية

## 🔧 التكوين المتقدم

### 1. تخصيص Prometheus
```yaml
# في prometheus/prometheus.yml
scrape_configs:
  - job_name: 'custom-app'
    static_configs:
      - targets: ['app:8000']
    scrape_interval: 15s
    metrics_path: '/metrics'
```

### 2. إضافة مصادر بيانات جديدة لـ Grafana
```yaml
# في grafana/datasources/datasources.yml
datasources:
  - name: Custom Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: false
```

### 3. تكوين تنبيهات مخصصة
```yaml
# في prometheus/rules/alerts.yml
groups:
  - name: custom_alerts
    rules:
      - alert: CustomMetricHigh
        expr: custom_metric > 100
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Custom metric is high"
```

## 🛠️ استكشاف الأخطاء

### مشاكل شائعة وحلولها

#### 1. Prometheus لا يجمع المقاييس
```bash
# التحقق من حالة الأهداف
curl http://localhost:9090/api/v1/targets

# التحقق من تكوين Prometheus
docker-compose -f docker-compose.monitoring.yml logs prometheus
```

#### 2. Grafana لا يعرض البيانات
```bash
# التحقق من مصادر البيانات
curl -u admin:admin123 http://localhost:3000/api/datasources

# إعادة تشغيل Grafana
docker-compose -f docker-compose.monitoring.yml restart grafana
```

#### 3. التنبيهات لا تعمل
```bash
# التحقق من حالة AlertManager
curl http://localhost:9093/api/v1/status

# التحقق من القواعد
curl http://localhost:9090/api/v1/rules
```

### سجلات مفيدة
```bash
# عرض سجلات خدمة معينة
docker-compose -f docker-compose.monitoring.yml logs -f prometheus
docker-compose -f docker-compose.monitoring.yml logs -f grafana
docker-compose -f docker-compose.monitoring.yml logs -f alertmanager

# عرض استخدام الموارد
docker stats
```

## 🔒 الأمان

### أفضل الممارسات
1. **تغيير كلمات المرور الافتراضية**
2. **استخدام HTTPS في الإنتاج**
3. **تقييد الوصول للشبكة**
4. **تشفير البيانات الحساسة**
5. **مراجعة السجلات بانتظام**

### تكوين HTTPS
```yaml
# في grafana/grafana.ini
[server]
protocol = https
cert_file = /etc/ssl/certs/grafana.crt
cert_key = /etc/ssl/private/grafana.key
```

## 📚 الموارد الإضافية

### الوثائق الرسمية
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [AlertManager Documentation](https://prometheus.io/docs/alerting/latest/alertmanager/)
- [Loki Documentation](https://grafana.com/docs/loki/)
- [Jaeger Documentation](https://www.jaegertracing.io/docs/)

### أمثلة مفيدة
- [Prometheus Query Examples](https://prometheus.io/docs/prometheus/latest/querying/examples/)
- [Grafana Dashboard Examples](https://grafana.com/grafana/dashboards/)
- [AlertManager Configuration Examples](https://prometheus.io/docs/alerting/latest/configuration/)

## 🤝 المساهمة

لتحسين نظام المراقبة:
1. إضافة مقاييس جديدة
2. تحسين لوحات المراقبة
3. إضافة تنبيهات ذكية
4. تحسين الأداء
5. تحديث الوثائق

## 📞 الدعم

للحصول على المساعدة:
- مراجعة السجلات
- فحص حالة الخدمات
- التحقق من التكوين
- مراجعة الوثائق

---

**ملاحظة**: تأكد من تحديث كلمات المرور والمفاتيح السرية قبل النشر في الإنتاج.