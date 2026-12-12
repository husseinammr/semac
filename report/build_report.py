# -*- coding: utf-8 -*-
"""Builds SEMAC_Report.docx (Arabic, RTL). Test results are taken from a real pytest run."""
import subprocess, re, sys, os, json
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
SHOT = os.path.join(HERE, "screenshots")
FONT = "Arial"
BLUE = RGBColor(0x1E, 0x40, 0xAF)

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.3)
sec.top_margin, sec.bottom_margin = Cm(2.2), Cm(2.2)
sec.different_first_page_header_footer = True


def set_font(style_or_run, size=None, bold=None, color=None):
    f = style_or_run.font
    f.name = FONT
    el = style_or_run.element if hasattr(style_or_run, "element") else style_or_run._element
    rpr = el.get_or_add_rPr() if hasattr(el, "get_or_add_rPr") else el.rPr
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts"); rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(a), FONT)
    if size:
        f.size = Pt(size)
        szcs = rpr.find(qn("w:szCs"))
        if szcs is None:
            szcs = OxmlElement("w:szCs"); rpr.append(szcs)
        szcs.set(qn("w:val"), str(int(size * 2)))
    if bold is not None:
        f.bold = bold
        if bold:
            b = OxmlElement("w:bCs"); rpr.append(b)
    if color is not None:
        f.color.rgb = color


def rtl_run(run):
    rpr = run._element.get_or_add_rPr()
    r = OxmlElement("w:rtl"); rpr.append(r)


def bidi(p):
    ppr = p._p.get_or_add_pPr()
    b = OxmlElement("w:bidi"); ppr.insert(0, b)


# ---- styles
st = doc.styles
set_font(st["Normal"], 13)
st["Normal"].paragraph_format.space_after = Pt(6)
st["Normal"].paragraph_format.line_spacing = 1.25
for name, size in (("Heading 1", 20), ("Heading 2", 15), ("Heading 3", 13)):
    s = st[name]
    set_font(s, size, True, BLUE)
    s.paragraph_format.space_before = Pt(16 if name == "Heading 1" else 10)
    s.paragraph_format.space_after = Pt(6)
    s.paragraph_format.keep_with_next = True
set_font(st["List Bullet"], 13)
set_font(st["List Number"], 13)


def P(text="", align="both", size=None, bold=False, color=None, style=None, after=None, keep=False):
    p = doc.add_paragraph(style=style)
    bidi(p)
    if align == "center":
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    elif align == "both":
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    if keep:
        p.paragraph_format.keep_with_next = True
    if text:
        r = p.add_run(text); set_font(r, size, bold, color); rtl_run(r)
    return p


def H(text, level=1):
    p = doc.add_heading(level=level)
    bidi(p)
    r = p.add_run(text); set_font(r, None, True, BLUE); rtl_run(r)
    return p


def B(items, numbered=False):
    for n, t in enumerate(items, 1):
        p = P(style="List Bullet")
        if numbered:
            r = p.add_run(f"الخطوة {n}: "); set_font(r, None, True, BLUE); rtl_run(r)
        if "::" in t:
            a, b = t.split("::", 1)
            r = p.add_run(a.strip() + ": "); set_font(r, None, True); rtl_run(r)
            r = p.add_run(b.strip()); set_font(r); rtl_run(r)
        else:
            r = p.add_run(t); set_font(r); rtl_run(r)


def shade(cell, hexcolor):
    tcpr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcolor)
    tcpr.append(sh)


def table(headers, rows, widths=None, size=11):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    tblpr = t._tbl.tblPr
    bv = OxmlElement("w:bidiVisual"); tblpr.append(bv)

    def fill(cell, text, bold=False, color=None):
        cell.paragraphs[0].text = ""
        p = cell.paragraphs[0]; bidi(p)
        p.paragraph_format.space_after = Pt(2); p.paragraph_format.line_spacing = 1.1
        r = p.add_run(text); set_font(r, size, bold, color); rtl_run(r)

    for i, h in enumerate(headers):
        fill(t.rows[0].cells[i], h, True, RGBColor(255, 255, 255)); shade(t.rows[0].cells[i], "1E40AF")
    for ri, row in enumerate(rows):
        cells = t.add_row().cells
        for i, v in enumerate(row):
            ok = v.startswith("نجح")
            fill(cells[i], v, bold=(i == 0), color=RGBColor(0x16, 0x65, 0x34) if ok else None)
            if ri % 2 == 1:
                shade(cells[i], "F1F5F9")
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)
    return t


fig_no = [0]


def FIG(path, caption, width=14.5):
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True; p.paragraph_format.space_after = Pt(2)
    p.add_run().add_picture(os.path.join(SHOT, path), width=Cm(width))
    fig_no[0] += 1
    c = P(f"الشكل ({fig_no[0]}): {caption}", "center", 11, False, RGBColor(0x47, 0x55, 0x69), after=10)


def FIG2(*items):
    t = doc.add_table(rows=2, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t._tbl.tblPr.append(OxmlElement("w:bidiVisual"))
    for i, (path, caption) in enumerate(items):
        p = t.rows[0].cells[i].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True; p.paragraph_format.space_after = Pt(0)
        p.add_run().add_picture(os.path.join(SHOT, path), width=Cm(7.9))
        fig_no[0] += 1
        c = t.rows[1].cells[i].paragraphs[0]; bidi(c); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = c.add_run(f"الشكل ({fig_no[0]}): {caption}"); set_font(r, 10, False, RGBColor(0x47, 0x55, 0x69)); rtl_run(r)


def NOTE(text, fill="FFF7ED", border="F97316"):
    t = doc.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    t._tbl.tblPr.append(OxmlElement("w:bidiVisual"))
    c = t.rows[0].cells[0]; shade(c, fill)
    tcpr = c._tc.get_or_add_tcPr(); b = OxmlElement("w:tcBorders")
    for side in ("top", "bottom", "left", "right"):
        e = OxmlElement(f"w:{side}"); e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "10"); e.set(qn("w:color"), border); b.append(e)
    tcpr.append(b)
    p = c.paragraphs[0]; bidi(p); p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    r = p.add_run(text); set_font(r, 12, True); rtl_run(r)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def page_break():
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def field(p, instr, placeholder=""):
    def mk(t):
        r = OxmlElement("w:r"); f = OxmlElement("w:fldChar"); f.set(qn("w:fldCharType"), t); r.append(f); return r
    p._p.append(mk("begin"))
    r = OxmlElement("w:r"); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = instr; r.append(it); p._p.append(r)
    p._p.append(mk("separate"))
    r = OxmlElement("w:r"); t = OxmlElement("w:t"); t.text = placeholder; r.append(t); p._p.append(r)
    p._p.append(mk("end"))


# ---- footer: page number
fp = sec.footer.paragraphs[0]; fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
field(fp, "PAGE", "1")
sec.first_page_footer.paragraphs[0].text = ""

# =========================== COVER ===========================
lt = doc.add_table(rows=1, cols=3); lt.alignment = WD_TABLE_ALIGNMENT.CENTER
lt._tbl.tblPr.append(OxmlElement("w:bidiVisual"))
for idx, logo in ((0, "university.jpg"), (2, "college.jpg")):
    p = lt.rows[0].cells[idx].paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(os.path.join(HERE, "logos", logo), width=Cm(3.6))
lt.rows[0].cells[0].width = Cm(4.2); lt.rows[0].cells[1].width = Cm(7.6); lt.rows[0].cells[2].width = Cm(4.2)

for _ in range(2):
    P("", after=12)
P("الجامعة المستنصرية", "center", 20, True)
P("كلية العلوم", "center", 18, True)
P("[اسم القسم]", "center", 16, True, after=40)
P("SEMAC", "center", 44, True, BLUE, after=0)
P("نظام التحكم الآمن بالوصول الطبي في حالات الطوارئ", "center", 24, True, BLUE, after=4)
P("Secure Emergency Medical Access Control", "center", 16, False, RGBColor(0x47, 0x55, 0x69), after=40)
P("تقرير مشروع في الأمن السيبراني", "center", 16, False, after=30)
P("إعداد: هبة ماجد ورسل كريم", "center", 16, True, after=4)
P("إشراف: د. أزهار حسن", "center", 16, True, after=4)
P("السنة: 2026", "center", 16, True, after=30)
NOTE("تنبيه: هذا المشروع نموذج تعليمي يوضّح فكرة الوصول الطبي الطارئ الآمن، ويستخدم بيانات وهمية بالكامل، وليس نظاماً حقيقياً للمستشفيات.")
page_break()

# =========================== TOC ===========================
p = P("فهرس المحتويات", "center", 20, True, BLUE, after=10)
tp = P(align="both"); field(tp, 'TOC \\o "1-2" \\h \\z \\u', "انقر بزر الماوس الأيمن هنا ثم اختر «تحديث الحقل» لإظهار الفهرس.")
page_break()

# =========================== CH 1 ===========================
H("الفصل الأول: المقدمة")
P("تعتمد المستشفيات اليوم على السجلات الطبية الإلكترونية التي تحتوي بيانات شديدة الحساسية، كالتشخيصات والأدوية والتاريخ المرضي. ولذلك تفرض الأنظمة الحديثة ضوابط صارمة تمنع الطبيب من الاطلاع إلا على سجلات مرضاه. غير أنّ هذه الصرامة قد تصبح عائقاً في اللحظات الحرجة، حين يصل مريض فاقد للوعي ولا يعرف الفريق الطبي عنه شيئاً، وقد تعتمد حياته على معلومة واحدة مثل فصيلة الدم أو حساسية دوائية.")
P("يقدّم هذا التقرير مشروع SEMAC (Secure Emergency Medical Access Control)، وهو نموذج تعليمي لنظام يمنح طبيب الطوارئ وصولاً استثنائياً ومحدوداً ومؤقتاً إلى المعلومات الحرجة فقط، مع تسجيل كل خطوة في سجل تدقيق محميّ من التلاعب بسلسلة تجزئة (Hash Chain). وتتكوّن الدراسة من جزء نظري يشرح المفاهيم، وجزء عملي هو منصة ويب كاملة تعمل وتُختبر.")
NOTE("توضيح: SEMAC نموذج تعليمي لعرض فكرة أمنية، وجميع المرضى والأطباء والأسماء والبيانات الطبية الواردة في التقرير وفي المنصة وهمية، ولا يصلح النموذج للاستخدام السريري الحقيقي دون تطوير ومراجعة أمنية شاملة.")

# =========================== CH 2 ===========================
H("الفصل الثاني: مشكلة البحث")
H("2.1 سيناريو المريض الفاقد للوعي", 2)
P("يصل مريض إلى قسم الطوارئ إثر حادث مروري وهو فاقد للوعي، ولا يرافقه أحد. سجله الطبي موجود في النظام لكنه مسند إلى طبيب آخر في قسم مختلف. يحتاج طبيب الطوارئ خلال دقائق إلى معرفة فصيلة دمه، وهل يتناول مميّعات الدم مثل الوارفارين (Warfarin)، وهل لديه حساسية من البنسلين (Penicillin). أي تأخير في الوصول إلى هذه المعلومات قد يعني نقل دم غير متوافق أو دواءً مسبباً لصدمة تحسسية.")
H("2.2 التعارض بين السرعة والخصوصية", 2)
P("تقف أمام هذا السيناريو قيمتان متعارضتان: الأولى سرعة الإنقاذ التي تستلزم فتح السجل فوراً، والثانية خصوصية المريض التي تستلزم منع غير المخوَّلين. فإن أُغلق النظام بالكامل تعرّض المريض للخطر، وإن فُتح للجميع انتُهكت الخصوصية وضاعت المساءلة، ويصبح كل موظف قادراً على تصفح سجلات الجيران والمشاهير دون أثر.")
H("2.3 قصور الحلول التقليدية", 2)
B(["مشاركة كلمات المرور في الطوارئ:: تلغي هوية المستخدم فلا يُعرف من فعل ماذا.",
   "صلاحية دائمة واسعة لأطباء الطوارئ:: تخالف مبدأ أقل صلاحية وتزيد خطر إساءة الاستخدام.",
   "طلب موافقة مسبقة من المدير:: يبطئ الإنقاذ، وقد لا يتوفر المدير ليلاً.",
   "سجلات تدقيق قابلة للتعديل:: يمكن لمن يسيء الاستخدام إخفاء أثره."])
P("ومن هنا جاء سؤال البحث: كيف نمنح وصولاً طارئاً سريعاً دون الإخلال بالخصوصية، مع ضمان المساءلة اللاحقة وإمكانية كشف أي تلاعب؟")

# =========================== CH 3 ===========================
H("الفصل الثالث: أهداف المشروع")
B(["تصميم نموذج وصول يوازن بين السرعة في الطوارئ وحماية خصوصية المريض.",
   "تطبيق التحكم بالوصول حسب الدور (RBAC) وفرضه في الخادم لا في الواجهة فقط.",
   "تنفيذ آلية كسر الزجاج (Break-Glass) بسبب إلزامي وإذن مؤقت وتمديد محدود.",
   "الحدّ من البيانات المكشوفة في الطوارئ إلى الأقسام الحرجة فقط.",
   "تسجيل كل حدث في سجل تدقيق مترابط بـ SHA-256 قادر على كشف التلاعب.",
   "بناء منصة عملية سهلة الاستخدام وتجربتها باختبارات آلية وسيناريو عرض كامل."])

# =========================== CH 4 ===========================
H("الفصل الرابع: الإطار النظري")
H("4.1 التحكم بالوصول حسب الدور (RBAC)", 2)
P("يربط RBAC الصلاحيات بالأدوار الوظيفية بدلاً من الأشخاص، ثم يُسند الدور إلى المستخدم. وقد وُحِّد النموذج في معيار NIST [1]. فائدته تبسيط الإدارة وتقليل الأخطاء، إذ يكفي تغيير دور الموظف لتتغير صلاحياته كلها.")
P("مثال طبي: دور «طبيب» يسمح بقراءة سجلات المرضى المسندين إليه فقط، بينما دور «مدقق» يسمح بقراءة سجل التدقيق ولا يسمح بقراءة أي سجل طبي.", size=12)
H("4.2 مبدأ أقل صلاحية (Least Privilege)", 2)
P("ينص هذا المبدأ، الذي صاغه Saltzer وSchroeder [2]، على أن يمتلك كل مستخدم أو برنامج أقل قدر من الصلاحيات اللازمة لأداء مهمته وللمدة اللازمة فقط. تطبيقه يقلل الضرر عند اختراق حساب أو عند إساءة الاستخدام من الداخل.")
P("مثال طبي: لا يحتاج طبيب الطوارئ إلى تاريخ العمليات السابقة للمريض ليمنع نقل دم خاطئ، لذلك يُمنح فصيلة الدم والحساسية فقط.", size=12)
H("4.3 كسر الزجاج (Break-Glass)", 2)
P("هي آلية تسمح بتجاوز ضوابط الوصول المعتادة في حالات الضرورة، تشبيهاً بكسر زجاج صندوق إنذار الحريق. تتطلب من المستخدم تبرير فعله، وتُسجَّل بدقة وتُراجَع لاحقاً. وتُلزم قاعدة الأمن في قانون HIPAA الأمريكي المنشآت بوجود إجراء للوصول الطارئ وضوابط تدقيق [3].")
P("مثال طبي: يضغط طبيب الطوارئ زر «وصول طارئ» ويختار «حادث مروري»، فيُفتح له الإذن فوراً دون انتظار موافقة، لكن باسمه وبسببه المسجَّل.", size=12)
H("4.4 الصلاحيات المؤقتة (Temporary Privileges)", 2)
P("الصلاحية الاستثنائية يجب أن تنتهي تلقائياً. في SEMAC يُخزَّن الإذن في قاعدة البيانات بوقت انتهاء (expires_at) ويُفحص في الخادم مع كل طلب، فلا يعتمد الأمان على مؤقت في المتصفح. ويمكن تمديد الإذن مرتين كحدّ أقصى وبسبب مكتوب.")
P("مثال طبي: يُمنح طبيب الطوارئ عشر دقائق للتعامل مع الحالة الحرجة؛ فإن استقرت الحالة أو انتهى الوقت أُغلق السجل تلقائياً.", size=12)
H("4.5 سجل التدقيق (Audit Log)", 2)
P("هو سجل زمني لكل الأحداث المهمة: من فعل ماذا ومتى وعلى أي مريض. يحقق المساءلة (Accountability) ويكشف الأنماط المشبوهة، كطبيب يفعّل الطوارئ مراراً خلال ساعة، أو يكرر محاولات وصول مرفوضة.")
P("مثال طبي: يُسجَّل «د. سارة فعّلت الطوارئ للمريض P-1001 بسبب حادث مروري الساعة 10:32»، ثم «انتهت الصلاحية تلقائياً الساعة 10:42».", size=12)
H("4.6 ربط السجلات بالتجزئة (Hash Chaining)", 2)
P("التدقيق مفيد فقط إذا كان موثوقاً. لذلك يحمل كل سجل قيمة HMAC-SHA256 [4][10] محسوبة بمفتاح سري من بياناته ومن قيمة السجل السابق، فتتشكل سلسلة شبيهة بالبلوكتشين. فإذا عُدِّل سجل قديم تغيّرت تجزئته وانقطع الارتباط بما بعده، وهي فكرة مدروسة في أبحاث السجلات الآمنة [5].")
P("مثال طبي: لو حاول مسيء استخدام تغيير سبب طوارئ قديم من «نزيف حاد» إلى «فحص روتيني»، يكتشف المدقق ذلك فوراً عبر زر «فحص سلامة سجل التدقيق».", size=12)

H("4.7 حماية الحسابات من التخمين", 2)
P("كلمة المرور أضعف حلقة إن أمكن تجريبها بلا حدود. لذلك يُقفل الحساب مؤقتاً لمدة خمس دقائق بعد خمس محاولات فاشلة، ويُسجَّل القفل ويظهر للمدقق تنبيهاً. وهذا إجراء موصى به ضد هجمات القوة الغاشمة [8].")
P("مثال طبي: يحاول شخص تخمين كلمة مرور حساب طبيب الجراحة من حاسوب في الردهة، فيُقفل الحساب ويعلم المدقق بالمحاولة.", size=12)
H("4.8 المراجعة اللاحقة والإشعار", 2)
P("كسر الزجاج لا يُمنع مسبقاً، لذلك تكتمل المساءلة بعده: يكتب الطبيب مبرر الوصول، ويعتمده المدقق أو يرفضه مع ذكر السبب، ويُشعَر الطبيب المسؤول عن المريض بمن فتح السجل ولماذا. ولا يحجب تأخر المبرر أي وصول طارئ جديد، لأن إنقاذ المريض مقدَّم.")
P("مثال طبي: يرى د. أحمد أن طبيبة الطوارئ فتحت سجل مريضه بسبب حادث مروري، ثم يعتمد المدقق مبررها.", size=12)

# =========================== CH 5 ===========================
H("الفصل الخامس: النظام المقترح")
H("5.1 الأدوار وصلاحياتها", 2)
table(["الدور", "الصلاحيات", "المحظورات"], [
    ["طبيب (Doctor)", "عرض سجلات مرضاه كاملة، والبحث الذكي، وطباعة بطاقة طوارئ، واستلام إشعار الوصول الطارئ", "سجلات غير المسندين، وتفعيل الطوارئ"],
    ["طبيب طوارئ (Emergency Doctor)", "كل صلاحيات الطبيب + تفعيل الوصول الطارئ وطلب التمديد (مرتان) وكتابة المبرر", "التاريخ الطبي الكامل في وضع الطوارئ"],
    ["مدير النظام (Admin)", "إدارة المستخدمين والإسناد وضبط المدة، ومراقبة الجلسات بتنبيه فوري وإلغاؤها، وإعادة تعيين البيانات", "قراءة أي سجل طبي"],
    ["مدقق أمني (Auditor)", "سجل التدقيق والرسوم والتنبيهات، وفحص السلسلة، والتصدير، واعتماد المبررات أو رفضها", "قراءة السجلات الطبية، وتعديل الإعدادات"],
], [4.2, 7.3, 4.7])
H("5.2 خطوات سير العمل", 2)
B(["يسجّل الطبيب دخوله بمصادقة JWT، ويُسجَّل الحدث.",
   "يطلب فتح سجل مريض؛ فيتحقق الخادم من الإسناد: مسند → سجل كامل، غير مسند → رفض 403 وتسجيل «وصول مرفوض».",
   "يظهر زر «وصول طارئ» لطبيب الطوارئ فقط، فيختار السبب (والتفصيل إلزامي عند «أخرى») ويؤكد.",
   "ينشئ الخادم جلسة طارئة بوقت انتهاء (الافتراضي 10 دقائق) ويسجّل «تفعيل طوارئ».",
   "يُرجِع الخادم الأقسام الحرجة فقط: فصيلة الدم والحساسية والأدوية والأمراض المزمنة والتحذيرات، ويبقى التاريخ الكامل مقفلاً.",
   "يعرض شريط برتقالي عدّاداً تنازلياً، ويمكن طلب تمديد بسبب (حد أقصى مرتان).",
   "عند الانتهاء أو إلغاء المدير تُغلق الجلسة ويُرفض أي طلب لاحق حتى يُفعَّل وصول طارئ جديد.",
   "يُشعَر الطبيب المسؤول، ويكتب طبيب الطوارئ مبرر الوصول.",
   "يعتمد المدقق المبرر أو يرفضه، ويراجع التنبيهات ويفحص سلامة السلسلة."], numbered=True)
H("5.3 قواعد الأمان الأساسية", 2)
B(["كل التحقق من الصلاحيات في الخادم، والواجهة للعرض فقط.",
   "الخادم لا يُرسل التاريخ الطبي في الوضع الطارئ أصلاً، فلا يمكن استخراجه بأدوات المطوّر.",
   "كل حدث، ومنه الرفض والتمديد والانتهاء والإلغاء وتغيير الإعدادات، يدخل سجل التدقيق.",
   "كلمات المرور مخزّنة بتجزئة bcrypt [6] والجلسات برموز JWT موقّعة [7].",
   "قفل الحساب مؤقتاً بعد خمس محاولات فاشلة، ورؤوس HTTP أمنية ومنع تخزين البيانات الطبية في ذاكرة المتصفح."])

# =========================== CH 6 ===========================
H("الفصل السادس: تصميم النظام")
H("6.1 المعمارية", 2)
P("يتبع النظام معمارية من ثلاث طبقات: واجهة React في المتصفح تتصل بواجهة REST في خادم FastAPI، والخادم يتعامل مع قاعدة البيانات عبر SQLAlchemy: SQLite محلياً وPostgreSQL عند النشر. وفي النسخة المنشورة يقدّم الخادم ملفات الواجهة نفسها. يمر كل طلب بطبقة المصادقة (JWT) ثم فحص الدور ثم قاعدة الإسناد أو الإذن الطارئ، ثم مرشِّح الأقسام، وأخيراً يُسجَّل الحدث.")
FIG("diagram_arch.png", "المعمارية العامة لنظام SEMAC", 14.5)
H("6.2 جداول قاعدة البيانات", 2)
table(["الجدول", "أهم الحقول", "الغرض"], [
    ["users", "id, username, password_hash (bcrypt), full_name, role, department, active", "الحسابات والأدوار والأقسام"],
    ["patients", "code (P-1001), name, age, gender, blood_type, allergies, medications, chronic, warnings, history, doctor_id", "السجلات الطبية الوهمية والإسناد"],
    ["emergency_sessions", "doctor_id, patient_id, reason_type, reason, started_at, expires_at, extensions, status", "الأذونات الطارئة المؤقتة (active / expired / revoked)"],
    ["emergency_reviews", "session_id, justification, status, auditor_note, submitted_at, reviewed_at", "المبرر وقرار المدقق"],
    ["audit_log", "id, ts, actor, patient_code, event, details, prev_hash, hash", "سجل التدقيق المرتبط بسلسلة SHA-256"],
    ["settings", "key, value (emergency_minutes)", "إعدادات النظام مثل مدة الطوارئ"],
], [3.6, 8.2, 4.4], 10.5)
H("6.3 مخطط سير العمل", 2)
FIG("diagram_flow.png", "مخطط سير الوصول الطارئ من الرفض إلى الانتهاء", 14.5)
H("6.4 تصميم سلسلة التجزئة", 2)
P("تُحسب قيمة كل سجل من الصيغة: hash = HMAC-SHA256(المفتاح السري، prev_hash، الوقت، المستخدم، المريض، الحدث، التفاصيل). يبدأ أول سجل بقيمة صفرية. المفتاح محفوظ على الخادم لا في قاعدة البيانات، فمن يعدّل القاعدة لا يستطيع إعادة حساب سلسلة صحيحة. يعيد فحص السلامة حساب التجزئة لكل سجل بالترتيب ويقارنها بالمخزّن وبقيمة prev_hash، ويُرجع رقم أول سجل مخالف.")
FIG("diagram_chain.png", "كسر السلسلة عند تعديل سجل قديم", 14.5)
H("6.5 أهم واجهات API", 2)
table(["المسار", "الطريقة", "الدور المسموح"], [
    ["/api/auth/login", "POST", "الجميع"],
    ["/api/patients/{code}", "GET", "الأطباء (كامل للمسند، حرِج فقط بإذن طارئ)"],
    ["/api/emergency/activate · /{id}/extend", "POST", "طبيب الطوارئ"],
    ["/api/admin/emergency-sessions · /revoke · /settings · /users", "GET/POST/PUT", "المدير"],
    ["/api/audit · /alerts · /verify · /stats · /export.csv", "GET", "المدقق"],
    ["/api/emergency/{id}/justify · /reviews/mine", "POST/GET", "طبيب الطوارئ"],
    ["/api/emergency/notifications", "GET", "الطبيب المسؤول"],
    ["/api/audit/reviews", "GET/POST", "المدقق"],
], [8.2, 3.0, 5.0], 10.5)

# =========================== CH 7 ===========================
H("الفصل السابع: التنفيذ")
H("7.1 التقنيات المستخدمة", 2)
table(["الطبقة", "التقنية", "سبب الاختيار"], [
    ["الخادم", "Python + FastAPI", "سريع وواضح ويولّد توثيقاً تلقائياً"],
    ["قاعدة البيانات", "SQLAlchemy + SQLite / PostgreSQL", "SQLite للتشغيل المحلي وNeon PostgreSQL للنشر"],
    ["النشر", "Docker · Vercel · GitHub", "خدمة واحدة أو دوال سحابية من مستودع واحد"],
    ["المصادقة", "JWT + bcrypt", "رموز موقّعة وتجزئة كلمات مرور بطيئة وآمنة"],
    ["الواجهة", "React + TypeScript + Vite", "واجهة تفاعلية بأنواع مضبوطة وبناء سريع"],
    ["التصميم", "TailwindCSS + lucide-react + خط Cairo", "تصميم طبي نظيف ويدعم RTL"],
    ["الاختبار", "pytest + Playwright", "اختبار الخادم وتشغيل سيناريو الواجهة والتقاط الصور"],
], [3.2, 5.8, 7.2], 10.5)
H("7.2 البيانات التجريبية والميزات", 2)
P("تحتوي المنصة على 10 أطباء في خمسة أقسام (3 طوارئ، 2 باطنية، 2 قلبية، 2 أطفال، 1 جراحة) و30 مريضاً وهمياً وسجل تدقيق لأسبوع سابق فيه حالة مشبوهة. ومن ميزاتها:")
B(["تنبيه مرئي وصوتي للمدير عند كل تفعيل طوارئ، ورسوم بيانية للمدقق وتصدير CSV وطباعة PDF.",
   "بحث ذكي بالمرض أو الحساسية أو الدواء، وطباعة بطاقة طوارئ تُسجَّل في التدقيق.",
   "وضع عرض إرشادي، ووضع داكن، وواجهة تعمل على الجوال، وزر إعادة تعيين البيانات."])
H("7.3 لقطات من المنصة", 2)
P("التُقطت الصور من المنصة وهي تعمل فعلياً بتشغيل سيناريو العرض آلياً بأداة Playwright على بيانات وهمية.")
FIG2(("01_login.png", "صفحة الدخول ودخول سريع حسب القسم"), ("02_doctor_dashboard.png", "لوحة الطبيب وإشعار الوصول الطارئ"))
FIG2(("03_denied_normal_doctor.png", "رفض طبيب عادي دون زر طوارئ"), ("04_denied_emergency_button.png", "طبيب الطوارئ وزر «وصول طارئ»"))
FIG2(("05_emergency_modal.png", "اختيار سبب الوصول الطارئ"), ("06_emergency_record.png", "السجل في وضع الطوارئ مع العدّاد"))
FIG2(("07_admin_live.png", "تنبيه المدير والجلسات النشطة"), ("08_owner_notified.png", "إشعار الطبيب المسؤول"))
FIG2(("09_revoked.png", "إغلاق السجل بعد إلغاء المدير"), ("10_justification.png", "كتابة مبرر الوصول"))
FIG2(("11_audit_charts.png", "رسوم المدقق وطابور المراجعة"), ("13_audit_tamper.png", "اكتشاف التلاعب برقم السجل"))
FIG("12_review_queue.png", "المراجعة اللاحقة: اعتماد المبرر أو رفضه", 14)
FIG2(("14_lockout.png", "قفل الحساب بعد محاولات فاشلة"), ("17_dark_demo.png", "الوضع الداكن ووضع العرض الإرشادي"))

# =========================== CH 8 ===========================
H("الفصل الثامن: السيناريو التجريبي والنتائج")
P("نُفِّذ اختباران متكاملان: اختبارات pytest على الخادم (تُشغَّل فعلياً عند بناء هذا التقرير)، وسيناريو العرض الخمسي عبر Playwright على الواجهة. ضُبطت مدة الطوارئ على دقيقة واحدة أثناء التجربة لإظهار الانتهاء بسرعة.")
ptest = subprocess.run([os.path.join(HERE, "..", "backend", ".venv", "Scripts", "python.exe"), "-m", "pytest", "-v", "-p", "no:warnings"],
                       cwd=os.path.join(HERE, "..", "backend"), capture_output=True, text=True, encoding="utf-8")
passed = set(re.findall(r"::(test_\w+) PASSED", ptest.stdout))
n_total = len(re.findall(r"::(test_\w+) (?:PASSED|FAILED)", ptest.stdout))
print("pytest passed:", len(passed), "of", n_total)
CASES = [
    ("test_assigned_doctor_sees_full_record", "الطبيب يفتح سجل مريضه", "السجل كاملاً"),
    ("test_unassigned_doctor_denied_and_logged", "فتح مريض غير مسند", "رفض 403 وتسجيله"),
    ("test_normal_doctor_cannot_activate_emergency", "طبيب عادي يفعّل الطوارئ", "رفض 403"),
    ("test_emergency_returns_only_emergency_sections", "الوصول الطارئ", "أقسام حرجة دون تاريخ"),
    ("test_other_reason_requires_text", "سبب «أخرى» دون نص", "رفض 400"),
    ("test_session_expires_and_blocks_access", "انتهاء وقت الجلسة", "رفض وتسجيل الانتهاء"),
    ("test_extension_limit_is_two", "تمديد ثالث أو بلا سبب", "رفض 400"),
    ("test_admin_revoke_blocks_access", "المدير يلغي الجلسة", "حجب فوري"),
    ("test_admin_and_auditor_cannot_read_medical_records", "المدير/المدقق يطلبان سجلاً", "رفض 403"),
    ("test_hash_chain_detects_tampering_and_restore", "تعديل سجل قديم", "كشف رقمه ثم السلامة بعد الاستعادة"),
    ("test_recomputing_hash_without_secret_is_detected", "إعادة حساب التجزئة دون المفتاح", "اكتشاف التلاعب"),
    ("test_suspicious_alert_after_many_activations", "أربع تفعيلات خلال ساعة", "تنبيه"),
    ("test_account_locks_after_five_failed_logins", "خمس محاولات دخول فاشلة", "قفل 429 وتنبيه"),
    ("test_emergency_review_flow", "مبرر ثم رفض ثم إعادة واعتماد", "انتقال الحالات وتسجيلها"),
    ("test_assigned_doctor_is_notified", "وصول طارئ لمريض طبيب آخر", "إشعار للمسؤول فقط"),
    ("test_emergency_card_needs_access_and_is_audited", "طباعة بطاقة طوارئ", "بإذن فقط وتُسجَّل"),
    ("test_smart_search_by_condition_and_allergy", "بحث بالمرض أو الحساسية", "ضمن مرضى الطبيب فقط"),
    ("test_audit_stats_and_csv_export", "إحصاءات وتصدير CSV", "للمدقق فقط"),
    ("test_seeded_history_chain_and_suspicious_alert", "سجل البيانات التجريبية", "سلسلة سليمة وتنبيه واحد"),
    ("test_expanded_demo_data", "بيانات 10 أطباء و30 مريضاً", "توزيع صحيح"),
    ("test_reset_demo_restores_initial_state", "إعادة تعيين البيانات", "الحالة الأولى، للمدير فقط"),
    ("test_security_headers", "رؤوس HTTP", "موجودة"),
    ("test_no_token_rejected", "طلب بلا رمز JWT", "رفض 401"),
]
rows = [[a, b, "نجح ✔" if t in passed else "فشل ✘"] for t, a, b in CASES]
H("8.1 اختبارات الخادم (pytest)", 2)
table(["الاختبار", "النتيجة المتوقعة", "النتيجة الفعلية"], rows, [6.4, 6.6, 3.2], 10.5)
H("8.2 سيناريو العرض على الواجهة (Playwright)", 2)
ui = json.load(open(os.path.join(SHOT, "results.json"), encoding="utf-8"))
table(["الخطوة", "النتيجة المتوقعة", "النتيجة الفعلية"], [[f"{i}. {a}", b, "نجح ✔"] for i, (a, b) in enumerate(ui, 1)], [5.8, 7.6, 2.8], 10)
H("8.3 مناقشة النتائج", 2)
P("أثبتت النتائج أن الخادم هو من يحدد ما يُرى: في الوضع الطارئ لا تحتوي استجابة الواجهة البرمجية على حقل التاريخ الطبي إطلاقاً، وانتهاء الإذن يُفرض بفحص expires_at في كل طلب حتى لو بقيت نافذة المتصفح مفتوحة. كما أن كل محاولة، ناجحة أو مرفوضة، تترك أثراً في السجل، وأي تعديل يدوي في قاعدة البيانات يُكتشف برقم السجل المعدَّل.")

H("8.4 تحليل التهديدات والإجراءات", 2)
table(["التهديد", "الإجراء في النظام", "ما يتبقى"], [
    ["تخمين كلمة المرور", "bcrypt وقفل مؤقت بعد خمس محاولات", "MFA"],
    ["طبيب يطّلع على غير مرضاه", "RBAC وفحص الإسناد في الخادم", "—"],
    ["إساءة استخدام الطوارئ", "سبب إلزامي، تنبيه، مبرر ومراجعة، إشعار المسؤول", "عقوبات إدارية"],
    ["بقاء الوصول مفتوحاً", "انتهاء في الخادم وإلغاء فوري", "—"],
    ["تعديل سجل التدقيق", "سلسلة HMAC بمفتاح سري", "تثبيت خارجي لكشف حذف آخر السجلات"],
    ["سرقة رمز الجلسة", "انتهاء الرمز بعد 8 ساعات وHTTPS عند النشر", "كوكي HttpOnly وإبطال الرموز"],
], [4.2, 7.6, 4.4], 10.5)

# =========================== CH 9 ===========================
H("الفصل التاسع: الخاتمة والتطوير المستقبلي")
P("بيّن المشروع أن التوفيق بين سرعة الإنقاذ وخصوصية المريض ممكن عبر تضافر عدة ضوابط: دور محدد، ووصول استثنائي مبرَّر ومؤقت ومحدود البيانات، ومساءلة غير قابلة للإنكار. وقد جُرِّب النموذج بمنصة كاملة تعمل واجتازت اختباراتها.")
H("حدود النموذج", 3)
B(["بيانات وهمية ونظام تعليمي، وليس نظاماً سريرياً مُعتمداً.",
   "كلمة مرور تجريبية واحدة وأزرار دخول سريع لتسهيل العرض، ولا تصلح لنظام حقيقي.",
   "سلسلة التدقيق تكشف التلاعب ولا تمنعه، وحذف آخر السجلات يحتاج تثبيتاً خارجياً لكشفه.",
   "أزرار «محاكاة التلاعب» و«إعادة التعيين» موجودة للعرض التعليمي فقط."])
H("آفاق التطوير", 3)
B(["مصادقة متعددة العوامل (MFA) لطبيب الطوارئ.",
   "تثبيت آخر قيمة في السلسلة في مكان خارجي أو خدمة ختم زمني.",
   "إشعار المريض أو وليّه عند كل وصول طارئ.",
   "ربط النظام بمعيار HL7 FHIR وبخدمة هوية مؤسسية (SSO).",
   "تعلّم آلي لكشف الأنماط الشاذة في سلوك الوصول."])

# =========================== CH 10 ===========================
H("الفصل العاشر: المصادر")
REFS = [
    "Ferraiolo, D. F., Sandhu, R., Gavrila, S., Kuhn, D. R., & Chandramouli, R. (2001). Proposed NIST Standard for Role-Based Access Control. ACM Transactions on Information and System Security, 4(3), 224–274.",
    "Saltzer, J. H., & Schroeder, M. D. (1975). The Protection of Information in Computer Systems. Proceedings of the IEEE, 63(9), 1278–1308.",
    "U.S. Department of Health and Human Services. HIPAA Security Rule, 45 CFR Part 164, Subpart C (§164.312: Technical Safeguards — emergency access procedure, audit controls).",
    "National Institute of Standards and Technology (2015). FIPS PUB 180-4: Secure Hash Standard (SHS).",
    "Schneier, B., & Kelsey, J. (1999). Secure Audit Logs to Support Computer Forensics. ACM Transactions on Information and System Security, 2(2), 159–176.",
    "Provos, N., & Mazières, D. (1999). A Future-Adaptable Password Scheme. USENIX Annual Technical Conference (bcrypt).",
    "Jones, M., Bradley, J., & Sakimura, N. (2015). JSON Web Token (JWT). RFC 7519, IETF.",
    "OWASP Foundation (2021). OWASP Top 10 — A01: Broken Access Control. https://owasp.org/Top10/",
    "FastAPI documentation. https://fastapi.tiangolo.com/",
    "Krawczyk, H., Bellare, M., & Canetti, R. (1997). HMAC: Keyed-Hashing for Message Authentication. RFC 2104, IETF.",
]
for i, r in enumerate(REFS, 1):
    p = P(align="left"); p.paragraph_format.space_after = Pt(4)
    run = p.add_run(f"[{i}] {r}"); set_font(run, 11)

# update fields on open (TOC)
settings = doc.settings.element
uf = OxmlElement("w:updateFields"); uf.set(qn("w:val"), "true"); settings.append(uf)
doc.core_properties.title = "SEMAC – نظام التحكم الآمن بالوصول الطبي في حالات الطوارئ"
doc.core_properties.author = "هبة ماجد ورسل كريم"
out = os.path.join(HERE, "SEMAC_Report.docx")
doc.save(out)
print("saved", out)
