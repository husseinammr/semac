"""Drives the demo scenario with Playwright and saves screenshots for the report."""
import time, json, urllib.request
from playwright.sync_api import sync_playwright, expect

BASE = "http://localhost:5173"
OUT = "screenshots/"


def quick(page, label):
    page.goto(BASE + "/login")
    page.get_by_role("button", name=label).click()
    page.wait_for_url(lambda u: "/login" not in u)
    page.wait_for_timeout(600)


def shot(page, name):
    page.wait_for_timeout(500)
    page.screenshot(path=OUT + name + ".png")
    print("saved", name)


def api(method, path, token, body=None):
    req = urllib.request.Request("http://localhost:8000/api" + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"})
    return json.load(urllib.request.urlopen(req))


with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = lambda: b.new_context(viewport={"width": 1400, "height": 860}, locale="ar-IQ")
    # ---- login page
    c0 = ctx(); pg = c0.new_page(); pg.goto(BASE + "/login"); shot(pg, "01_login")

    # ---- admin sets 1 minute for demo
    ca = ctx(); adm = ca.new_page(); quick(adm, "مدير النظام")
    adm.get_by_role("button", name="الإعدادات").click()
    adm.get_by_role("button", name="دقيقة واحدة (للعرض)").click(); adm.wait_for_timeout(500)
    shot(adm, "08_admin_settings")

    # ---- normal doctor
    cd = ctx(); doc = cd.new_page(); quick(doc, "طبيب (Doctor)")
    shot(doc, "02_doctor_dashboard")
    doc.get_by_role("button", name="فتح السجل").first.click()
    doc.wait_for_selector("text=سجل كامل"); shot(doc, "03_record_full")
    doc.goto(BASE + "/patients/P-1010"); doc.wait_for_selector("text=ليس لديك صلاحية")
    assert doc.get_by_text("وصول طارئ").count() == 0 or not doc.get_by_role("button", name="🚨 وصول طارئ").count()
    shot(doc, "04_denied_normal_doctor")

    # ---- emergency doctor
    ce = ctx(); em = ce.new_page(); quick(em, "طبيب طوارئ")
    em.goto(BASE + "/patients/P-1001"); em.wait_for_selector("text=ليس لديك صلاحية")
    shot(em, "05_denied_emergency_button")
    em.get_by_role("button", name="🚨 وصول طارئ").click()
    em.get_by_text("حادث مروري").click(); shot(em, "06_emergency_modal")
    em.get_by_role("button", name="تأكيد الوصول الطارئ").click()
    em.wait_for_selector("text=وضع الطوارئ"); em.wait_for_timeout(1500)
    assert em.get_by_text("استئصال").count() == 0  # no history in emergency mode
    shot(em, "07_emergency_record")
    em.get_by_role("button", name="طلب تمديد").click()
    em.get_by_placeholder("سبب التمديد").fill("المريض لا يزال فاقداً للوعي وبحاجة لمزيد من الوقت")
    shot(em, "07b_extend_modal")
    em.get_by_role("button", name="تأكيد التمديد").click(); em.wait_for_timeout(800)

    # ---- admin sees the session
    adm.get_by_role("button", name="الجلسات الطارئة النشطة").click(); adm.wait_for_timeout(3500)
    shot(adm, "09_admin_sessions")
    adm.get_by_role("button", name="إدارة المستخدمين").click(); shot(adm, "10_admin_users")

    # ---- auditor (extra activations for alert demo, via API)
    tok = em.evaluate("localStorage.getItem('semac_token')")
    for code in ["P-1002", "P-1003", "P-1004"]:
        api("POST", "/emergency/activate", tok, {"patient_code": code, "reason_type": "critical", "reason_text": ""})
    cu = ctx(); au = cu.new_page(); quick(au, "مدقق أمني")
    au.get_by_role("button", name="فحص سلامة سجل التدقيق").click(); au.wait_for_selector("text=السجل سليم")
    shot(au, "11_audit_ok")
    au.get_by_role("button", name="محاكاة تلاعب").click(); au.wait_for_timeout(500)
    au.get_by_role("button", name="فحص سلامة سجل التدقيق").click(); au.wait_for_selector("text=تم اكتشاف تلاعب")
    shot(au, "12_audit_tamper")
    au.get_by_role("button", name="استعادة").click(); au.wait_for_timeout(500)
    au.get_by_role("button", name="فحص سلامة سجل التدقيق").click(); au.wait_for_selector("text=السجل سليم")

    # ---- wait for expiry (1 minute + 1 extension = ~2 min) on the emergency page
    em.wait_for_selector("text=انتهت صلاحية الوصول الطارئ", timeout=180000)
    shot(em, "13_expired")
    em.get_by_role("button", name="إعادة محاولة فتح السجل").click()
    em.wait_for_selector("text=ليس لديك صلاحية"); shot(em, "14_reopen_denied")

    au.reload(); au.wait_for_timeout(1200); shot(au, "15_audit_full")
    pg = c0.new_page(); quick(pg, "مدير النظام"); pg.goto(BASE + "/how"); shot(pg, "16_how")
    adm.get_by_role("button", name="الإعدادات").click()
    adm.get_by_label if False else None
    adm.locator("input[type=number]").fill("10"); adm.get_by_role("button", name="حفظ").click()
    b.close()
