"""Fake demo data only. No real people."""
from datetime import timedelta
from sqlalchemy.orm import Session
from .models import User, Patient, Setting
from .security import hash_password
from .audit import log_event
from .util import utcnow

DEMO_PASSWORD = "demo1234"

USERS = [
    ("dr.ahmed", "د. أحمد كريم الجبوري", "doctor"),
    ("dr.zainab", "د. زينب علي الموسوي", "doctor"),
    ("dr.mustafa", "د. مصطفى حسن العبيدي", "doctor"),
    ("dr.sara", "د. سارة محمد التميمي", "emergency_doctor"),
    ("dr.ali", "د. علي حيدر الكعبي", "emergency_doctor"),
    ("admin", "م. هدى صالح الربيعي", "admin"),
    ("auditor", "أ. قاسم نوري الحمداني", "auditor"),
]


def V(date, title, details): return {"date": date, "type": "visit", "title": title, "details": details}
def L(date, title, details): return {"date": date, "type": "lab", "title": title, "details": details}
def S(date, title, details): return {"date": date, "type": "surgery", "title": title, "details": details}


# code, name, age, gender, blood, allergies, meds, chronic, warnings, history, doctor username
PATIENTS = [
    ("P-1001", "حيدر جاسم النجفي", 58, "ذكر", "A+", ["البنسلين (Penicillin)"], ["ميتفورمين 1000 ملغ (Metformin)", "أملوديبين 5 ملغ (Amlodipine)"], ["السكري النوع 2 (Type 2 Diabetes)", "ارتفاع ضغط الدم (Hypertension)"], ["تجنّب البنسلين — حساسية شديدة"],
     [V("2026-01-14", "مراجعة دورية", "ضغط 145/90، تعديل جرعة أملوديبين."), L("2026-01-14", "HbA1c", "7.9% — أعلى من الهدف."), S("2019-06-02", "استئصال المرارة (Cholecystectomy)", "بالمنظار، بدون مضاعفات.")], "dr.ahmed"),
    ("P-1002", "نور الهدى سلمان الزبيدي", 34, "أنثى", "O+", ["السلفا (Sulfonamides)"], ["ليفوثيروكسين 75 مكغ (Levothyroxine)"], ["قصور الغدة الدرقية (Hypothyroidism)"], ["حساسية السلفا — طفح جلدي شديد"],
     [V("2026-02-03", "متابعة الغدة الدرقية", "الأعراض مستقرة."), L("2026-02-03", "TSH", "3.1 mIU/L — ضمن الطبيعي.")], "dr.ahmed"),
    ("P-1003", "كرار عبد الأمير الساعدي", 67, "ذكر", "B-", [], ["وارفارين 5 ملغ (Warfarin)", "بيسوبرولول 5 ملغ (Bisoprolol)"], ["الرجفان الأذيني (Atrial Fibrillation)", "قصور القلب (Heart Failure)"], ["يتناول مميّعاً للدم (Warfarin) — خطر نزيف", "فصيلة دم نادرة B-"],
     [V("2026-03-10", "مراجعة القلبية", "EF 40%، استقرار نسبي."), L("2026-03-10", "INR", "2.6 — ضمن المدى العلاجي."), S("2022-11-20", "قسطرة قلبية (Cardiac Catheterization)", "لا انسداد حرج.")], "dr.ahmed"),
    ("P-1004", "مريم فاضل العزاوي", 27, "أنثى", "AB+", ["اللاتكس (Latex)", "الأسبرين (Aspirin)"], ["سالبيوتامول بخاخ (Salbutamol)"], ["الربو القصبي (Asthma)"], ["حساسية اللاتكس — استخدم قفازات خالية منه", "تجنّب مضادات الالتهاب غير الستيرويدية"],
     [V("2025-12-12", "نوبة ربو", "عولجت بالبخاخ وكورتيزون فموي قصير."), L("2025-12-12", "Spirometry", "FEV1 78% من المتوقع.")], "dr.zainab"),
    ("P-1005", "عمر ياسين الدليمي", 72, "ذكر", "O-", ["الإيودين (Iodine contrast)"], ["أتورفاستاتين 40 ملغ (Atorvastatin)", "كلوبيدوغريل 75 ملغ (Clopidogrel)", "أسبرين 81 ملغ"], ["مرض الشريان التاجي (CAD)", "ارتفاع الدهون (Hyperlipidemia)"], ["حساسية الصبغة الظليلة", "يتناول مضادات صفيحات مزدوجة"],
     [V("2026-01-28", "مراجعة القلب", "لا ألم صدري، تحمّل جهد جيد."), S("2024-04-15", "رأب الأوعية التاجية مع دعامة (PCI + Stent)", "دعامة في الشريان الأمامي النازل."), L("2026-01-28", "LDL", "82 mg/dL.")], "dr.zainab"),
    ("P-1006", "رقية طالب الشمري", 45, "أنثى", "A-", [], ["إنسولين (Insulin Glargine)", "ميتفورمين"], ["السكري النوع 1 (Type 1 Diabetes)"], ["خطر هبوط السكر — تحقق من الغلوكوز أولاً عند فقدان الوعي"],
     [V("2026-02-20", "مراجعة السكري", "تعديل جرعة الإنسولين القاعدي."), L("2026-02-20", "HbA1c", "7.2%."), V("2025-09-05", "قدم سكرية", "فحص خالٍ من القرحات.")], "dr.zainab"),
    ("P-1007", "ليث سعدون الراوي", 8, "ذكر", "B+", ["الفول السوداني (Peanuts)"], ["حاقن إبينفرين تلقائي (Epinephrine auto-injector)"], ["الحساسية المفرطة (Anaphylaxis risk)"], ["خطر صدمة تحسسية — إبينفرين فوري"],
     [V("2025-11-18", "نوبة تحسس", "تناول غير مقصود، عولج بالإبينفرين."), L("2025-11-30", "IgE نوعي", "مرتفع للفول السوداني.")], "dr.mustafa"),
    ("P-1008", "هدى قاسم المالكي", 61, "أنثى", "A+", ["الكودايين (Codeine)"], ["ليسينوبريل 10 ملغ (Lisinopril)", "ألبيندرونات (Alendronate)"], ["هشاشة العظام (Osteoporosis)", "ارتفاع ضغط الدم"], ["تجنّب الكودايين"],
     [V("2026-03-01", "مراجعة العظام", "DEXA: T-score -2.8."), S("2023-08-09", "تثبيت كسر في الورك (Hip fixation)", "التئام جيد.")], "dr.mustafa"),
    ("P-1009", "باسم رعد الخفاجي", 50, "ذكر", "AB-", [], ["أملوديبين", "سيرترالين 50 ملغ (Sertraline)"], ["الاكتئاب (Depression)", "ارتفاع ضغط الدم"], ["تداخل دوائي محتمل مع مضادات الاكتئاب — راجع الصيدلي"],
     [V("2026-01-09", "متابعة نفسية", "تحسّن تدريجي."), L("2026-01-09", "وظائف الكبد", "ضمن الطبيعي.")], "dr.mustafa"),
    ("P-1010", "آية صباح الحيدري", 39, "أنثى", "O+", ["الكلاريثروميسين (Clarithromycin)"], ["ميثوتريكسات 15 ملغ أسبوعياً (Methotrexate)", "حمض الفوليك"], ["التهاب المفاصل الروماتويدي (Rheumatoid Arthritis)"], ["مثبّط مناعة — خطر عدوى", "تجنّب مضادات الالتهاب مع الميثوتريكسات"],
     [V("2026-02-11", "مراجعة المفاصل", "DAS28 منخفض."), L("2026-02-11", "CBC", "كريات بيض 4.2.")], "dr.sara"),
    ("P-1011", "جعفر مهدي الأسدي", 76, "ذكر", "B+", ["الإيبوبروفين (Ibuprofen)"], ["تامسولوسين (Tamsulosin)", "فوروسيميد 40 ملغ (Furosemide)", "ديجوكسين (Digoxin)"], ["قصور الكلى المزمن (CKD stage 3)", "تضخم البروستات (BPH)"], ["تجنّب الأدوية السامة للكلى (NSAIDs)", "جرعات الأدوية تحتاج تعديلاً حسب وظائف الكلى"],
     [V("2026-03-05", "مراجعة الكلى", "eGFR 42."), L("2026-03-05", "Creatinine", "1.8 mg/dL."), S("2021-02-14", "استئصال البروستات عبر الإحليل (TURP)", "بدون مضاعفات.")], "dr.ali"),
    ("P-1012", "سجى وليد البياتي", 22, "أنثى", "A+", [], ["أكسيكاربازيبين 600 ملغ (Oxcarbazepine)"], ["الصرع (Epilepsy)"], ["مريضة صرع — قد تحدث نوبة؛ لا توقف الدواء فجأة"],
     [V("2026-01-22", "متابعة الأعصاب", "آخر نوبة قبل 8 أشهر."), L("2026-01-22", "EEG", "نشاط طبيعي بين النوبات.")], "dr.ali"),
]


def seed(db: Session):
    if db.query(User).count():
        return
    pw = hash_password(DEMO_PASSWORD)
    users = {}
    for username, name, role in USERS:
        u = User(username=username, password_hash=pw, full_name=name, role=role)
        db.add(u)
        users[username] = u
    db.flush()
    for code, name, age, gender, blood, allergies, meds, chronic, warnings, history, doc in PATIENTS:
        db.add(Patient(code=code, name=name, age=age, gender=gender, blood_type=blood, allergies=allergies,
                       medications=meds, chronic=chronic, warnings=warnings, history=history, doctor_id=users[doc].id))
    db.add(Setting(key="emergency_minutes", value="10"))
    db.commit()

    # a little realistic audit history (older timestamps) so the auditor page is not empty
    now = utcnow()
    def t(hours_ago): return (now - timedelta(hours=hours_ago)).isoformat() + "Z"
    A, Z, M, S_ = users["dr.ahmed"], users["dr.zainab"], users["dr.mustafa"], users["dr.sara"]
    hist = [
        (30, "login", A, "", "تسجيل دخول ناجح"),
        (29.5, "access_granted", A, "P-1001", "فتح سجل مريض مسند"),
        (28, "login", Z, "", "تسجيل دخول ناجح"),
        (27.5, "access_granted", Z, "P-1005", "فتح سجل مريض مسند"),
        (26, "access_denied", M, "P-1001", "محاولة وصول لمريض غير مسند"),
        (25, "login", S_, "", "تسجيل دخول ناجح"),
        (24.5, "emergency_activated", S_, "P-1003", "السبب: حادث مروري — مدة 10 دقائق"),
        (24.4, "emergency_access", S_, "P-1003", "عرض الأقسام الطارئة فقط"),
        (24.3, "emergency_expired", S_, "P-1003", "انتهت صلاحية الوصول الطارئ تلقائياً"),
        (20, "settings_changed", users["admin"], "", "إعداد مدة الطوارئ: 10 دقائق"),
        (6, "login", M, "", "تسجيل دخول ناجح"),
        (5.5, "access_granted", M, "P-1007", "فتح سجل مريض مسند"),
    ]
    for h, ev, actor, pc, det in hist:
        log_event(db, ev, actor, pc, det, ts=t(h))
