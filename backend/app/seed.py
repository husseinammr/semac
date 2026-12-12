"""Fake demo data only. No real people."""
import random
from datetime import timedelta
from sqlalchemy.orm import Session
from .models import User, Patient, Setting, AuditLog, EmergencySession, EmergencyReview
from .security import hash_password
from .audit import compute_hash, GENESIS
from .util import utcnow
from .db import DATA_VERSION

DEMO_PASSWORD = "demo1234"

USERS = [
    # username, full name, role, department  (the first 7 keep their original order/ids)
    ("dr.ahmed", "د. أحمد كريم الجبوري", "doctor", "الباطنية"),
    ("dr.zainab", "د. زينب علي الموسوي", "doctor", "القلبية"),
    ("dr.mustafa", "د. مصطفى حسن العبيدي", "doctor", "الأطفال"),
    ("dr.sara", "د. سارة محمد التميمي", "emergency_doctor", "الطوارئ"),
    ("dr.ali", "د. علي حيدر الكعبي", "emergency_doctor", "الطوارئ"),
    ("admin", "م. هدى صالح الربيعي", "admin", ""),
    ("auditor", "أ. قاسم نوري الحمداني", "auditor", ""),
    ("dr.omar", "د. عمر خالد السامرائي", "doctor", "الباطنية"),
    ("dr.hassan", "د. حسن جواد الطائي", "doctor", "القلبية"),
    ("dr.layla", "د. ليلى كاظم الجنابي", "doctor", "الأطفال"),
    ("dr.karim", "د. كريم رشيد العاني", "doctor", "الجراحة"),
    ("dr.rana", "د. رنا عدنان الصافي", "emergency_doctor", "الطوارئ"),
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


PATIENTS += [
    # ---- الباطنية (dr.omar)
    ("P-1013", "سلمى ناصر الفتلاوي", 52, "أنثى", "B+", ["البنسلين (Penicillin)"], ["ميتفورمين 500 ملغ (Metformin)", "غليبنكلاميد 5 ملغ (Glibenclamide)"], ["السكري النوع 2 (Type 2 Diabetes)", "السمنة (Obesity)"], ["حساسية البنسلين — تجنّب الأموكسيسيلين أيضاً"],
     [V("2026-02-08", "مراجعة السكري", "HbA1c 8.4%، نصح بتعديل النظام الغذائي."), L("2026-02-08", "Lipid Profile", "كوليسترول كلي 238 mg/dL.")], "dr.omar"),
    ("P-1014", "علاء حسين الكناني", 63, "ذكر", "O+", [], ["أملوديبين 10 ملغ (Amlodipine)", "لوسارتان 50 ملغ (Losartan)", "روزوفاستاتين 10 ملغ"], ["ارتفاع ضغط الدم (Hypertension)", "ارتفاع الدهون (Hyperlipidemia)", "النقرس (Gout)"], ["تجنّب مدرّات الثيازيد — يرفع حمض اليوريك"],
     [V("2026-01-19", "مراجعة الضغط", "ضغط 138/86، استقرار نسبي."), L("2026-01-19", "Uric Acid", "7.8 mg/dL.")], "dr.omar"),
    ("P-1015", "إيمان جابر السعدي", 29, "أنثى", "A+", [], ["أوميبرازول 20 ملغ (Omeprazole)", "حديد فموي (Ferrous sulfate)"], ["الارتجاع المعدي المريئي (GERD)", "فقر الدم بنقص الحديد (Iron Deficiency Anemia)"], ["تجنّب مضادات الالتهاب غير الستيرويدية"],
     [V("2026-03-02", "ألم أعلى البطن", "تنظير: التهاب معدة سطحي."), L("2026-03-02", "CBC", "Hb 10.2 g/dL.")], "dr.omar"),
    ("P-1016", "ثامر صبحي القيسي", 70, "ذكر", "AB+", ["السلفا (Sulfonamides)"], ["إنسولين مختلط (Mixtard)", "فوروسيميد 40 ملغ (Furosemide)"], ["السكري النوع 2 (Type 2 Diabetes)", "اعتلال الكلية السكري (Diabetic Nephropathy)"], ["حساسية السلفا", "تعديل جرعات الأدوية حسب وظائف الكلى"],
     [V("2026-02-25", "مراجعة الكلى", "eGFR 48."), L("2026-02-25", "Urine Albumin", "ألبومين مرتفع."), S("2020-09-12", "استئصال إعتام عدسة العين (Cataract)", "ناجح.")], "dr.omar"),
    # ---- القلبية (dr.hassan)
    ("P-1017", "منذر كامل الحسناوي", 59, "ذكر", "A+", [], ["أسبرين 75 ملغ", "ميتوبرولول 50 ملغ (Metoprolol)", "نيتروغليسرين تحت اللسان (Nitroglycerin)"], ["الذبحة الصدرية المستقرة (Stable Angina)", "ارتفاع ضغط الدم"], ["يُمنع تناول مثبطات PDE5 (مثل سيلدينافيل) مع النيترات"],
     [V("2026-01-30", "مراجعة القلب", "ألم صدري عند الجهد الشديد فقط."), L("2026-01-30", "Troponin", "ضمن الطبيعي."), L("2026-01-30", "Stress Test", "إيجابي جزئياً.")], "dr.hassan"),
    ("P-1018", "سوسن هاشم الجليلي", 66, "أنثى", "O-", ["اللاتكس (Latex)"], ["ريفاروكسابان 20 ملغ (Rivaroxaban)", "ديلتيازيم (Diltiazem)"], ["الرجفان الأذيني (Atrial Fibrillation)"], ["مضاد تخثر — خطر نزيف", "حساسية اللاتكس"],
     [V("2026-02-17", "مراجعة القلب", "معدل ضربات 78 منتظم نسبياً."), L("2026-02-17", "ECG", "رجفان أذيني بمعدل مضبوط.")], "dr.hassan"),
    ("P-1019", "فاضل عبود الخزرجي", 74, "ذكر", "B+", ["البنسلين (Penicillin)"], ["ساكوبيتريل/فالسارتان (Sacubitril/Valsartan)", "سبيرونولاكتون (Spironolactone)", "كارفيديلول (Carvedilol)"], ["قصور القلب EF 30% (Heart Failure)", "السكري النوع 2"], ["جهاز مزيل رجفان مزروع (ICD)", "حساسية البنسلين"],
     [V("2026-03-12", "مراجعة قصور القلب", "وذمة خفيفة بالساقين."), S("2023-05-04", "زرع جهاز ICD", "بدون مضاعفات."), L("2026-03-12", "BNP", "مرتفع.")], "dr.hassan"),
    ("P-1020", "رشا ماجد العبدلي", 48, "أنثى", "A-", [], ["أتورفاستاتين 40 ملغ (Atorvastatin)", "بيسوبرولول 5 ملغ (Bisoprolol)", "كلوبيدوغريل 75 ملغ (Clopidogrel)"], ["بعد احتشاء عضلة القلب (Post-MI)", "ارتفاع الدهون"], ["يتناول مضادات صفيحات — خطر نزيف"],
     [V("2026-01-06", "متابعة بعد الاحتشاء", "تحمّل جهد جيد."), S("2025-10-02", "قسطرة علاجية مع دعامة (PCI + Stent)", "في الشريان الأيمن.")], "dr.hassan"),
    # ---- الأطفال (dr.layla)
    ("P-1021", "يوسف مازن الغزالي", 5, "ذكر", "O+", ["الحليب البقري (Cow's milk)"], ["سالبيوتامول بخاخ (Salbutamol)", "بوديزونايد استنشاق (Budesonide)"], ["الربو الطفولي (Childhood Asthma)"], ["حساسية الحليب البقري", "جرعات الأدوية حسب الوزن"],
     [V("2026-01-12", "نوبة ربو", "عولج بالبخاخ، لا حاجة للتنويم."), V("2025-06-20", "التطعيمات", "مكتملة حسب الجدول.")], "dr.layla"),
    ("P-1022", "زينة وسام الكبيسي", 2, "أنثى", "A+", ["البيض (Egg)"], [], ["الأكزيما (Atopic Eczema)"], ["حساسية البيض — استشر الطبيب قبل بعض اللقاحات"],
     [V("2026-02-04", "التهاب جلدي", "كريم مرطب وكورتيزون موضعي خفيف."), V("2025-12-15", "اللقاحات", "جرعة 18 شهراً.")], "dr.layla"),
    ("P-1023", "محمد أمير البدري", 11, "ذكر", "B+", [], ["إنسولين سريع المفعول (Insulin Aspart)", "إنسولين قاعدي (Insulin Glargine)"], ["السكري النوع 1 (Type 1 Diabetes)"], ["خطر هبوط السكر — تحقق من الغلوكوز أولاً عند فقدان الوعي"],
     [V("2026-02-27", "مراجعة السكري", "HbA1c 7.6%."), L("2026-02-27", "HbA1c", "7.6%."), V("2025-08-18", "نوبة هبوط سكر", "عولجت بالعصير ثم الغلوكاجون.")], "dr.layla"),
    ("P-1024", "حنين رعد الزهيري", 14, "أنثى", "AB+", ["البنسلين (Penicillin)"], ["ليفيتيراسيتام 500 ملغ (Levetiracetam)"], ["الصرع (Epilepsy)"], ["حساسية البنسلين", "لا توقف الدواء فجأة"],
     [V("2026-01-21", "متابعة الأعصاب", "آخر نوبة قبل سنة."), L("2026-01-21", "EEG", "طبيعي.")], "dr.layla"),
    # ---- الجراحة (dr.karim)
    ("P-1025", "صباح نعمة المياحي", 55, "ذكر", "O+", ["الكودايين (Codeine)"], ["باراسيتامول 500 ملغ (Paracetamol)", "أوميبرازول 20 ملغ"], ["الفتق الجداري (Ventral Hernia)"], ["تجنّب الكودايين — استخدم مسكناً بديلاً"],
     [V("2026-02-10", "استشارة جراحية", "فتق جداري بعد عملية سابقة."), S("2024-03-14", "استئصال الزائدة الدودية (Appendectomy)", "مفتوحة، بدون مضاعفات.")], "dr.karim"),
    ("P-1026", "دعاء خضير الأمين", 38, "أنثى", "A+", [], ["إنوكسابارين وقائي (Enoxaparin)", "أوميبرازول 20 ملغ"], ["حصى المرارة (Gallstones)"], ["عملية استئصال المرارة بالمنظار مجدولة"],
     [V("2026-03-04", "تقييم قبل العملية", "فحوصات ما قبل الجراحة سليمة."), L("2026-03-04", "Abdominal US", "حصى متعددة، التهاب خفيف.")], "dr.karim"),
    ("P-1027", "أنور فرحان الدوري", 68, "ذكر", "B-", ["البنسلين (Penicillin)"], ["كلوبيدوغريل 75 ملغ (Clopidogrel)", "ميتفورمين 500 ملغ", "تامسولوسين 0.4 ملغ"], ["سرطان القولون بعد الجراحة (Colon Cancer, post-op)", "السكري النوع 2"], ["إيقاف كلوبيدوغريل قبل أي جراحة بإشراف الطبيب", "فصيلة دم نادرة B-"],
     [S("2025-11-09", "استئصال جزء من القولون (Hemicolectomy)", "تم بنجاح، الحواف سليمة."), V("2026-02-16", "متابعة ما بعد الجراحة", "التئام جيد."), L("2026-02-16", "CEA", "ضمن الطبيعي.")], "dr.karim"),
    # ---- الطوارئ (dr.rana)
    ("P-1028", "كاظم جبار الحسيني", 45, "ذكر", "A+", ["الأسبرين (Aspirin)"], ["سالبيوتامول بخاخ", "بوديزونايد/فورموتيرول (Budesonide/Formoterol)"], ["الانسداد الرئوي المزمن (COPD)", "الربو الحساس للأسبرين"], ["تجنّب الأسبرين ومضادات الالتهاب — خطر تشنج قصبي"],
     [V("2026-02-02", "نوبة تنفسية", "عولج بالبخاخات والأكسجين."), L("2026-02-02", "Spirometry", "FEV1 62%.")], "dr.rana"),
    ("P-1029", "شهد عبد الله العكيلي", 31, "أنثى", "O+", ["لسعة النحل (Bee sting)", "المكسرات (Tree nuts)"], ["حاقن إبينفرين تلقائي (Epinephrine auto-injector)"], ["الحساسية المفرطة (Anaphylaxis risk)"], ["خطر صدمة تحسسية — إبينفرين فوري"],
     [V("2025-09-14", "صدمة تحسسية", "بعد لسعة نحل، أُسعفت بالإبينفرين."), L("2025-10-01", "IgE نوعي", "مرتفع لسم النحل.")], "dr.rana"),
    ("P-1030", "طارق نزار الحمزاوي", 80, "ذكر", "AB-", [], ["وارفارين 3 ملغ (Warfarin)", "أملوديبين 5 ملغ", "ميتفورمين 500 ملغ"], ["الخرف البسيط (Mild Dementia)", "الرجفان الأذيني", "السكري النوع 2"], ["مضاد تخثر — خطر نزيف", "قد لا يستطيع التواصل — تحقق من الأدوية مع ذويه"],
     [V("2026-01-27", "مراجعة كبار السن", "ذاكرة قصيرة المدى ضعيفة."), L("2026-01-27", "INR", "2.4 — ضمن المدى العلاجي.")], "dr.rana"),
]


def _episode(ev, t, doc, code, label, text="", extended=False):
    ev.append((t, "emergency_activated", doc, code, f"السبب: {label} {text}".rstrip() + " — مدة 10 دقائق"))
    ev.append((t + timedelta(minutes=1), "emergency_access", doc, code, "عرض الأقسام الطارئة فقط"))
    if extended:
        ev.append((t + timedelta(minutes=8), "emergency_extended", doc, code, "تمديد رقم 1: المريض ما زال بحاجة لتقييم مستمر"))
    ev.append((t + timedelta(minutes=20 if extended else 10), "emergency_expired", doc, code, "انتهت صلاحية الوصول الطارئ تلقائياً"))


def _history(users, patients, now):
    """A realistic week of past audit events (all fake). Includes one suspicious pattern."""
    rng = random.Random(2026)
    docs = [u for u in users.values() if u.role in ("doctor", "emergency_doctor")]
    own = {}
    for p in patients:
        own.setdefault(p.doctor_id, []).append(p.code)
    ev = []
    for day in range(7, 0, -1):
        base = (now - timedelta(days=day)).replace(hour=8, minute=0, second=0, microsecond=0)
        for d in rng.sample(docs, 6):
            t = base + timedelta(minutes=rng.randint(0, 150))
            ev.append((t, "login", d, "", "تسجيل دخول ناجح"))
            for code in rng.sample(own[d.id], min(len(own[d.id]), rng.randint(1, 2))):
                ev.append((t + timedelta(minutes=rng.randint(3, 45)), "access_granted", d, code, "فتح سجل مريض مسند"))
    U = users
    at = lambda day, h, m: (now - timedelta(days=day)).replace(hour=h, minute=m, second=0, microsecond=0)
    # denied attempts (normal doctors, one per day at most)
    for day, doc, code in [(6, "dr.mustafa", "P-1001"), (5, "dr.omar", "P-1017"), (3, "dr.layla", "P-1005"), (2, "dr.karim", "P-1013"), (1, "dr.hassan", "P-1021")]:
        ev.append((at(day, 11, 20), "access_denied", U[doc], code, "محاولة وصول لمريض غير مسند / بدون إذن"))
    ev.append((at(4, 9, 5), "login_failed", None, "", "محاولة دخول فاشلة للمستخدم: dr.zeyad"))
    # normal emergency episodes
    _episode(ev, at(6, 2, 14), U["dr.sara"], "P-1003", "حادث مروري")
    _episode(ev, at(5, 22, 40), U["dr.ali"], "P-1016", "فاقد للوعي", extended=True)
    _episode(ev, at(3, 4, 30), U["dr.sara"], "P-1019", "حالة حرجة")
    _episode(ev, at(2, 16, 10), U["dr.rana"], "P-1007", "نزيف حاد")
    ev.append((at(4, 14, 0), "emergency_activated", U["dr.ali"], "P-1005", "السبب: أخرى مريض مجهول الهوية في الاستقبال — مدة 10 دقائق"))
    ev.append((at(4, 14, 1), "emergency_access", U["dr.ali"], "P-1005", "عرض الأقسام الطارئة فقط"))
    ev.append((at(4, 14, 4), "emergency_revoked", U["admin"], "P-1005", "إلغاء فوري لجلسة " + U["dr.ali"].full_name))
    # admin / auditor activity
    ev.append((at(6, 9, 0), "login", U["admin"], "", "تسجيل دخول ناجح"))
    ev.append((at(6, 9, 10), "settings_changed", U["admin"], "", "مدة الطوارئ: 10 ← 10 دقيقة (تأكيد الإعداد)"))
    ev.append((at(4, 10, 30), "settings_changed", U["admin"], "P-1025", "إسناد المريض: د. كريم رشيد العاني ← د. كريم رشيد العاني (تأكيد)"))
    ev.append((at(2, 9, 0), "login", U["auditor"], "", "تسجيل دخول ناجح"))
    # SUSPICIOUS: dr.rana activates emergency 5 times within one hour (yesterday)
    r, t0 = U["dr.rana"], at(1, 15, 0)
    for i, (code, label, text) in enumerate([("P-1002", "فاقد للوعي", ""), ("P-1006", "حالة حرجة", ""), ("P-1009", "أخرى", "طلب من أحد الأقارب"),
                                             ("P-1011", "حادث مروري", ""), ("P-1012", "أخرى", "للاطمئنان على المريض")]):
        _episode(ev, t0 + timedelta(minutes=9 * i), r, code, label, text)
    ev.sort(key=lambda e: e[0])
    return ev


def seed(db: Session):
    if db.query(User).count():
        return
    pw = hash_password(DEMO_PASSWORD)
    users = {}
    for username, name, role, dept in USERS:
        u = User(username=username, password_hash=pw, full_name=name, role=role, department=dept)
        db.add(u)
        users[username] = u
    db.flush()
    patients = []
    for code, name, age, gender, blood, allergies, meds, chronic, warnings, history, doc in PATIENTS:
        p = Patient(code=code, name=name, age=age, gender=gender, blood_type=blood, allergies=allergies,
                    medications=meds, chronic=chronic, warnings=warnings, history=history, doctor_id=users[doc].id)
        db.add(p)
        patients.append(p)
    db.add(Setting(key="emergency_minutes", value="10"))
    db.add(Setting(key="data_version", value=DATA_VERSION))
    db.flush()

    # past audit history, chained with SHA-256 and inserted in ONE commit (fast on remote DBs)
    prev = GENESIS
    for t, event, actor, code, details in _history(users, patients, utcnow()):
        ts = t.isoformat() + "Z"
        aid = actor.id if actor else None
        aname = actor.full_name if actor else "dr.zeyad"
        h = compute_hash(prev, ts, aid, aname, code, event, details)
        db.add(AuditLog(ts=ts, actor_id=aid, actor_name=aname, patient_code=code, event=event, details=details, prev_hash=prev, hash=h))
        prev = h

    by_code = {p.code: p for p in patients}
    now = utcnow()
    def ended(doc, code, days, hour, rtype):
        start = (now - timedelta(days=days)).replace(hour=hour, minute=0, second=0, microsecond=0)
        s = EmergencySession(doctor_id=users[doc].id, patient_id=by_code[code].id, reason_type=rtype, reason="",
                             started_at=start, expires_at=start + timedelta(minutes=10), status="expired")
        db.add(s)
        db.flush()
        return s
    a = ended("dr.sara", "P-1003", 6, 2, "accident")
    b = ended("dr.ali", "P-1016", 5, 22, "unconscious")
    ended("dr.rana", "P-1012", 1, 15, "other")  # no justification yet
    db.add(EmergencyReview(session_id=a.id, submitted_at=a.expires_at, status="approved", reviewed_at=a.expires_at,
                           justification="مصاب بحادث مروري ويتناول الوارفارين، احتجت معرفة الأدوية قبل أي تدخل."))
    db.add(EmergencyReview(session_id=b.id, submitted_at=b.expires_at, status="submitted",
                           justification="وصل فاقداً للوعي، راجعت أدوية السكري والحساسية لاستبعاد هبوط السكر."))
    db.commit()
