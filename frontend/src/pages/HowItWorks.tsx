import { ArrowDown, ArrowLeft, ClipboardCheck, KeyRound, UserX, Siren, ListChecks, Timer, EyeOff, Link2, Gavel, ShieldCheck } from "lucide-react";

const STEPS = [
  { i: UserX, t: "1. مريض فاقد للوعي", d: "يصل مريض لا يتبع طبيباً حاضراً، والمعلومات الحرجة (الحساسية، فصيلة الدم) قد تنقذ حياته.", c: "bg-slate-100 text-slate-700" },
  { i: Siren, t: "2. محاولة الوصول", d: "طبيب الطوارئ يفتح السجل فيرفضه الخادم (RBAC) ويُسجَّل الرفض.", c: "bg-red-100 text-red-700" },
  { i: ListChecks, t: "3. كسر الزجاج (Break-Glass)", d: "يختار سبب الطوارئ (إلزامي) ويؤكد. لا موافقة مسبقة، لكن المساءلة لاحقاً.", c: "bg-orange-100 text-orange-700" },
  { i: Timer, t: "4. إذن مؤقت", d: "يُخزَّن الإذن في قاعدة البيانات بوقت انتهاء، ويُفحص مع كل طلب. تمديد حتى مرتين بسبب.", c: "bg-amber-100 text-amber-700" },
  { i: EyeOff, t: "5. الحد الأدنى من البيانات", d: "الخادم يُرجع فقط: فصيلة الدم، الحساسية، الأدوية، الأمراض المزمنة، التحذيرات. التاريخ الكامل لا يُرسَل.", c: "bg-brand-100 text-brand-700" },
  { i: Gavel, t: "6. رقابة المدير", d: "يرى المدير الجلسات النشطة ويستطيع إلغاءها فوراً أو ضبط المدة.", c: "bg-teal-100 text-teal-700" },
  { i: Link2, t: "7. سجل تدقيق مترابط", d: "كل حدث يحمل SHA-256 للسجل السابق؛ أي تعديل لاحق يكسر السلسلة.", c: "bg-purple-100 text-purple-700" },
  { i: ShieldCheck, t: "8. مراجعة المدقق", d: "المدقق يفحص السلامة ويراجع التنبيهات المشبوهة (إفراط في الطوارئ، رفض متكرر).", c: "bg-green-100 text-green-700" },
  { i: ClipboardCheck, t: "9. المبرر والمراجعة اللاحقة", d: "بعد الجلسة يكتب الطبيب مبرره فيعتمده المدقق أو يرفضه، ويُشعَر الطبيب المسؤول عن المريض.", c: "bg-brand-100 text-brand-700" },
  { i: KeyRound, t: "10. حماية الحسابات", d: "كلمات مرور bcrypt، وقفل مؤقت بعد 5 محاولات دخول فاشلة، وسلسلة تدقيق بمفتاح سري (HMAC).", c: "bg-slate-100 text-slate-700" },
];

export default function HowItWorks() {
  return (
    <div className="p-4 md:p-8 max-w-5xl">
      <h1 className="text-2xl font-extrabold">كيف يعمل النظام؟</h1>
      <p className="text-slate-500 mt-1 mb-6">المشكلة: السرعة في الطوارئ تتعارض مع خصوصية المريض. الحل: وصول طارئ <b>محدود وموقّت ومُراقَب</b>.</p>
      <div className="card bg-gradient-to-l from-brand-50 to-white mb-8">
        <div className="grid sm:grid-cols-3 gap-4 text-center">
          {[["الأمان", "صلاحيات تُفرض في الخادم"], ["السرعة", "وصول طارئ بنقرتين"], ["المساءلة", "كل شيء مُسجَّل ومحمي من التلاعب"]].map(([a, b]) => (
            <div key={a}><div className="text-xl font-extrabold text-brand-700">{a}</div><div className="text-sm text-slate-600">{b}</div></div>))}
        </div>
      </div>
      <div className="grid md:grid-cols-2 gap-x-6 gap-y-3">
        {STEPS.map((s, i) => (
          <div key={s.t} className="relative">
            <div className="card pop h-full flex gap-4">
              <div className={`rounded-2xl p-3 h-fit ${s.c}`}><s.i size={26} /></div>
              <div><div className="font-extrabold">{s.t}</div><div className="text-sm text-slate-600 mt-1">{s.d}</div></div>
            </div>
            {i < STEPS.length - 1 && <div className="flex justify-center text-slate-300 my-1 md:hidden"><ArrowDown size={22} /></div>}
            {i < STEPS.length - 1 && <div className={`hidden md:block absolute top-1/2 -translate-y-1/2 text-slate-300 ${i % 2 === 0 ? "-left-5" : "hidden"}`}><ArrowLeft size={22} /></div>}
          </div>
        ))}
      </div>
      <p className="text-xs text-slate-400 mt-8">هذا المشروع نموذج تعليمي يستخدم بيانات وهمية، وليس نظاماً حقيقياً للمستشفيات.</p>
    </div>
  );
}
