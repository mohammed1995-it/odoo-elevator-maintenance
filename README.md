# Odoo Elevator Maintenance & Monitoring

A custom Odoo module for elevator companies: elevators send their status to Odoo through a REST API, a fault automatically opens a maintenance request, and AI (Claude) suggests the likely cause to the technician.

**Stack:** Odoo 18 · Python · PostgreSQL · XML views · REST API · Claude API

---

## شنو يسوي المشروع

1. كل مصعد يرسل حالته (شغال / عاطل / مطفي + الطابق + كود العطل) إلى API بـOdoo.
2. إذا وصل عطل: يتسجل بسجل الأعطال، ويتفتح طلب صيانة تلقائياً بتطبيق Maintenance (إذا ماكو طلب مفتوح لنفس المصعد).
3. الذكاء الاصطناعي يقرأ كود العطل وآخر 5 أعطال للمصعد، ويكتب بالعربي السبب المحتمل وشنو يفحص الفني أول. التشخيص ينحفظ بسجل العطل وينكتب بمحادثة طلب الصيانة.
4. لوحة Kanban تعرض كل المصاعد بلون حالتها.
5. API ثاني (GET) تقدر الأنظمة الثانية تقرأ منه حالة أي مصعد.

## التنصيب (Docker)

تحتاج Docker Desktop منصّب على جهازك.

```bash
docker compose up -d
```

1. افتح http://localhost:8069 وسوّي قاعدة بيانات جديدة.
2. من **Apps** اضغط **Update Apps List** (لازم تفعّل Developer Mode من Settings أول).
3. ابحث عن **Elevator Maintenance** واضغط **Activate**. راح ينصّب تطبيق Maintenance وياه تلقائياً.
4. راح تلكى قائمة **Elevators** وبيها 3 مصاعد تجريبية (E-001 و E-002 و E-003).

## تشغيل المصعد الوهمي

```bash
cd simulator
pip install requests
python simulator.py --url http://localhost:8069 --key demo-key-change-me
```

راقب لوحة المصاعد بـOdoo: الحالات تتغير، والأعطال تفتح طلبات صيانة.

## تجربة الـAPI يدوياً

```bash
curl -X POST http://localhost:8069/api/elevator/status \
  -H "Content-Type: application/json" \
  -H "X-API-Key: demo-key-change-me" \
  -d '{"elevator_code": "E-001", "status": "fault", "floor": 4, "fault_code": "E02", "message": "Motor overheating"}'

curl http://localhost:8069/api/elevator/E-001 -H "X-API-Key: demo-key-change-me"
```

## تفعيل الذكاء الاصطناعي (اختياري)

من **Settings > Technical > System Parameters** أضف:

| Key | Value |
|---|---|
| `elevator.anthropic_api_key` | مفتاح Claude API مالتك |
| `elevator.anthropic_model` | موجود افتراضياً (`claude-haiku-5-5`) |

بدون مفتاح، كل شي يشتغل عادي بس بدون تشخيص.

غيّر أيضاً `elevator.api_key` من القيمة التجريبية لقيمة سرية.

## هيكل الكود

```
addons/elevator_maintenance/
├── __manifest__.py
├── models/
│   ├── elevator.py             # موديل المصعد + منطق استقبال الحالة
│   ├── fault_log.py            # سجل الأعطال + فتح طلب الصيانة + تشخيص AI
│   └── maintenance_request.py  # _inherit: إضافة حقل المصعد لطلب الصيانة
├── controllers/api.py          # REST API (POST status, GET elevator)
├── views/                      # list, form, kanban, search + view inheritance (xpath)
├── security/ir.model.access.csv
└── data/config_data.xml        # إعدادات + 3 مصاعد تجريبية
simulator/simulator.py          # مصاعد وهمية ترسل بيانات
```

## مفاهيم Odoo المستخدمة

- **ORM:** حقول Many2one / One2many / Selection، و `search` و `create` و `write`
- **Computed field** بـ `@api.depends`، و **constraint** بـ `@api.constrains` و `_sql_constraints`
- **Model inheritance** (`_inherit` على `maintenance.request`) و **mail.thread** للتتبع
- **View inheritance** بـ `inherit_id` و `xpath`
- **HTTP controller** بمصادقة API key وردود JSON
- **Smart button** و statusbar و kanban card
- **ir.config_parameter** للإعدادات
