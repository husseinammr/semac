"""Renders report diagrams (Arabic-safe) to PNG using Chromium."""
from playwright.sync_api import sync_playwright

CSS = """
body{margin:0;background:#fff;font-family:'Segoe UI',Tahoma,Arial,sans-serif;direction:rtl}
.wrap{padding:24px;width:1100px}
.box{border-radius:14px;padding:14px 18px;text-align:center;font-weight:700;font-size:20px;border:2px solid}
.blue{background:#eff6ff;border-color:#2563eb;color:#1e3a8a}.red{background:#fef2f2;border-color:#dc2626;color:#991b1b}
.orange{background:#fff7ed;border-color:#f97316;color:#9a3412}.green{background:#f0fdf4;border-color:#16a34a;color:#166534}
.purple{background:#faf5ff;border-color:#9333ea;color:#6b21a8}.gray{background:#f1f5f9;border-color:#64748b;color:#334155}
.sub{font-weight:400;font-size:15px;margin-top:4px}
.row{display:flex;align-items:center;gap:14px;justify-content:center}
.arrow{font-size:34px;color:#64748b}
.h{font-size:15px;color:#64748b;text-align:center;margin:6px 0}
"""

ARCH = f"""<style>{CSS}</style><div class="wrap" id="d">
<div class="row">
 <div class="box blue" style="width:300px">المتصفح — الواجهة<div class="sub">React + TypeScript + Tailwind</div></div>
 <div class="arrow">⇄</div>
 <div class="box purple" style="width:230px">REST API + JWT<div class="sub">HTTPS / JSON</div></div>
 <div class="arrow">⇄</div>
 <div class="box green" style="width:330px">الخادم (Backend)<div class="sub">FastAPI + SQLAlchemy</div></div>
</div>
<div class="h">طبقة الخادم — كل فحص للصلاحيات يتم هنا</div>
<div class="row">
 <div class="box gray" style="width:230px">المصادقة<div class="sub">bcrypt + JWT + قفل الحساب</div></div>
 <div class="box orange" style="width:230px">RBAC + الوصول الطارئ<div class="sub">فحص expires_at لكل طلب</div></div>
 <div class="box red" style="width:230px">مرشِّح الأقسام<div class="sub">يُرجع الحرِج فقط</div></div>
 <div class="box purple" style="width:230px">سجل التدقيق<div class="sub">HMAC-SHA256 Chain</div></div>
</div>
<div class="h">⇩</div>
<div class="row"><div class="box gray" style="width:520px">قاعدة البيانات — SQLite محلياً / PostgreSQL (Neon) عند النشر<div class="sub">users · patients · emergency_sessions · emergency_reviews · audit_log · settings</div></div></div>
</div>"""

FLOW = f"""<style>{CSS}</style><div class="wrap" id="d">
<div class="row">
 <div class="box gray" style="width:190px">مريض فاقد للوعي<div class="sub">غير مسند للطبيب</div></div><div class="arrow">⇦</div>
 <div class="box blue" style="width:190px">طلب فتح السجل<div class="sub">GET /patients/{{id}}</div></div><div class="arrow">⇦</div>
 <div class="box red" style="width:190px">رفض 403<div class="sub">+ تسجيل «وصول مرفوض»</div></div>
</div>
<div class="h">⇩ طبيب الطوارئ فقط</div>
<div class="row">
 <div class="box orange" style="width:190px">نافذة السبب<div class="sub">سبب إلزامي</div></div><div class="arrow">⇦</div>
 <div class="box orange" style="width:190px">تفعيل الإذن<div class="sub">يُخزَّن مع وقت انتهاء</div></div><div class="arrow">⇦</div>
 <div class="box purple" style="width:190px">تسجيل الحدث<div class="sub">Hash مرتبط بالسابق</div></div>
</div>
<div class="h">⇩</div>
<div class="row">
 <div class="box green" style="width:290px">عرض الأقسام الطارئة فقط<div class="sub">دم · حساسية · أدوية · مزمنة · تحذيرات</div></div><div class="arrow">⇦</div>
 <div class="box orange" style="width:230px">عدّاد تنازلي<div class="sub">تمديد حتى مرتين بسبب</div></div><div class="arrow">⇦</div>
 <div class="box gray" style="width:230px">انتهاء أو إلغاء المدير<div class="sub">يُغلق السجل فوراً</div></div>
</div>
<div class="h">⇩ المساءلة اللاحقة</div>
<div class="row">
 <div class="box blue" style="width:290px">الطبيب يكتب المبرر<div class="sub">ويُشعَر الطبيب المسؤول</div></div><div class="arrow">⇦</div>
 <div class="box purple" style="width:290px">المدقق يعتمد أو يرفض<div class="sub">القرار يُسجَّل في السلسلة</div></div>
</div></div>"""

CHAIN = f"""<style>{CSS}</style><div class="wrap" id="d">
<div class="row" style="gap:10px">
 <div class="box blue" style="width:300px;font-size:16px">سجل 3<div class="sub">prev = H2</div><div class="sub">H3 = HMAC(K, H2 + بيانات 3)</div></div><div class="arrow">⇦</div>
 <div class="box red" style="width:300px;font-size:16px">سجل 2 ❌ (عُدِّل)<div class="sub">prev = H1</div><div class="sub">H2 لم يعد يطابق البيانات</div></div><div class="arrow">⇦</div>
 <div class="box blue" style="width:300px;font-size:16px">سجل 1<div class="sub">prev = 000…0</div><div class="sub">H1 = HMAC(K, 0 + بيانات 1)</div></div>
</div>
<div class="h">أي تعديل في سجل قديم يغيّر هاشه، فتنكسر السلسلة عند ذلك السجل ويكشفها «فحص السلامة»، ومن لا يملك المفتاح السري K لا يستطيع إعادة حساب السلسلة</div></div>"""

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(device_scale_factor=2)
    for name, html in [("arch", ARCH), ("flow", FLOW), ("chain", CHAIN)]:
        pg.set_content(html)
        pg.locator("#d").screenshot(path=f"screenshots/diagram_{name}.png")
        print("ok", name)
    b.close()
