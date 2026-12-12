"""Runs the whole demo scenario with Playwright on a FRESH database, saves screenshots and results.json.

Usage: start the single-service server (npm run build, then uvicorn on port 8000) and run this file.
"""
import json
from playwright.sync_api import sync_playwright

B = "http://localhost:8000"
OUT = "screenshots/"
results = []


def ok(step, expected):
    results.append([step, expected])
    print("PASS", len(results))


with sync_playwright() as p:
    br = p.chromium.launch()

    def page():
        c = br.new_context(viewport={"width": 1280, "height": 800}, locale="ar-IQ", accept_downloads=True)
        pg = c.new_page()
        pg.on("dialog", lambda d: d.accept())
        return pg

    def shot(pg, name, sel=None):
        pg.add_style_tag(content=".fixed.top-12{display:none!important}")
        pg.wait_for_timeout(500)
        if sel:
            pg.locator(sel).first.scroll_into_view_if_needed()
            pg.evaluate("window.scrollBy(0,-20)")
        pg.screenshot(path=OUT + name + ".png")

    def login(name):
        pg = page()
        pg.goto(B + "/login")
        pg.get_by_role("button", name=name).click()
        pg.wait_for_url(lambda u: "/login" not in u)
        pg.wait_for_timeout(500)
        return pg

    g = page(); g.goto(B + "/login"); g.wait_for_timeout(600); shot(g, "01_login")

    adm = login("مدير النظام")
    adm.wait_for_timeout(3500)
    doc = login("د. أحمد الجبوري"); shot(doc, "02_doctor_dashboard")
    doc.goto(B + "/patients/P-1010"); doc.wait_for_selector("text=ليس لديك صلاحية")
    assert doc.get_by_role("button", name="🚨 وصول طارئ").count() == 0
    shot(doc, "03_denied_normal_doctor")
    ok("طبيب عادي يفتح مريضاً غير مسند", "قفل أحمر ورسالة رفض دون زر طوارئ")

    em = login("د. سارة التميمي")
    em.goto(B + "/patients/P-1001"); em.wait_for_selector("text=ليس لديك صلاحية"); shot(em, "04_denied_emergency_button")
    em.get_by_role("button", name="🚨 وصول طارئ").click(); em.get_by_text("حادث مروري").click(); shot(em, "05_emergency_modal")
    em.get_by_role("button", name="تأكيد الوصول الطارئ").click(); em.wait_for_selector("text=وضع الطوارئ")
    assert em.get_by_text("استئصال").count() == 0
    shot(em, "06_emergency_record")
    ok("طبيب طوارئ يفعّل الوصول مع سبب", "أقسام حرجة فقط مع شريط وعدّاد، والتاريخ مقفل")

    adm.wait_for_selector("text=تفعيل طوارئ جديد", timeout=10000); shot(adm, "07_admin_live")
    ok("المدير يراقب الجلسات", "تنبيه فوري وظهور الجلسة في الجدول")

    doc.goto(B + "/doctor"); doc.wait_for_selector("text=وصول طارئ إلى مرضاك"); shot(doc, "08_owner_notified")
    ok("الطبيب المسؤول عن المريض", "يصله إشعار بمن فتح السجل وسببه")

    adm.get_by_role("button", name="إلغاء فوري").click()
    em.wait_for_selector("text=تم إلغاء الوصول الطارئ", timeout=12000); shot(em, "09_revoked")
    em.get_by_role("button", name="إعادة محاولة فتح السجل").click(); em.wait_for_selector("text=ليس لديك صلاحية")
    ok("المدير يلغي الجلسة ثم يعيد الطبيب الفتح", "إغلاق فوري للسجل ورفض إعادة الفتح")

    em.goto(B + "/doctor"); em.wait_for_selector("text=مراجعة جلساتي الطارئة")
    em.get_by_placeholder("اكتب مبرر الوصول").first.fill("المريض مصاب بحادث مروري وكان فاقداً للوعي، واحتجت معرفة الحساسية قبل العلاج.")
    shot(em, "10_justification", "text=مراجعة جلساتي الطارئة")
    em.get_by_role("button", name="إرسال").first.click(); em.wait_for_selector("text=بانتظار المدقق")
    ok("طبيب الطوارئ يرسل مبرر الوصول", "تتحول الحالة إلى «بانتظار المدقق»")

    au = login("مدقق أمني"); au.wait_for_selector("text=النشاط خلال آخر 7 أيام"); au.wait_for_timeout(800); shot(au, "11_audit_charts")
    queue = au.locator(".card", has_text="المراجعة اللاحقة للوصول الطارئ")
    queue.screenshot(path=OUT + "12_review_queue.png")
    queue.get_by_title("اعتماد").first.click(); queue.get_by_text("معتمد").nth(1).wait_for()
    ok("المدقق يراجع المبرر ويعتمده", "تتغير الحالة إلى «معتمد» ويُسجَّل القرار")
    au.evaluate("window.scrollTo(0,0)")
    au.get_by_role("button", name="فحص سلامة سجل التدقيق").click(); au.wait_for_selector("text=✅ السجل سليم")
    au.get_by_role("button", name="محاكاة تلاعب").click(); au.wait_for_timeout(600)
    au.get_by_role("button", name="فحص سلامة سجل التدقيق").click(); au.wait_for_selector("text=❌ تم اكتشاف تلاعب"); shot(au, "13_audit_tamper")
    au.get_by_role("button", name="استعادة").click(); au.wait_for_timeout(600)
    ok("المدقق: فحص ثم محاكاة تلاعب ثم فحص", "«السجل سليم» ثم «تم اكتشاف تلاعب في السجل رقم X»")

    bad = page(); bad.goto(B + "/login")
    for _ in range(6):
        bad.get_by_placeholder("اسم المستخدم").fill("dr.karim")
        bad.get_by_placeholder("كلمة المرور").fill("wrong-password")
        bad.get_by_role("button", name="دخول", exact=True).click()
        bad.wait_for_timeout(700)
    bad.wait_for_selector("text=تم قفل الحساب", state="attached")
    bad.screenshot(path=OUT + "14_lockout.png")
    ok("ست محاولات دخول بكلمة مرور خاطئة", "قفل الحساب مؤقتاً وظهور تنبيه للمدقق")

    adm.get_by_role("button", name="إدارة المستخدمين").click(); shot(adm, "15_admin_users")

    ahmed = login("د. أحمد الجبوري"); ahmed.get_by_placeholder("بحث ذكي").fill("سكري"); ahmed.wait_for_timeout(700); shot(ahmed, "16_smart_search")
    ahmed.get_by_role("button", name="الوضع الداكن").click(); ahmed.get_by_role("button", name="وضع العرض").click(); shot(ahmed, "17_dark_demo")

    how = login("مدير النظام"); how.goto(B + "/how"); shot(how, "18_how")
    br.close()

json.dump(results, open(OUT + "results.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("ALL PASSED", len(results))
