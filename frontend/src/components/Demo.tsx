import { createContext, ReactNode, useContext, useState } from "react";
import { useNavigate } from "react-router-dom";
import { PlayCircle, ChevronRight, ChevronLeft, X, Play } from "lucide-react";
import { useAuth } from "../auth";
import { api } from "../api";
import { useToast } from "./Toast";

const STEPS = [
  { title: "التحضير", text: "يضبط مدة الطوارئ على دقيقة واحدة ليظهر الانتهاء بسرعة أثناء العرض.", user: "admin", go: "/admin", prep: true },
  { title: "1) طبيب عادي ← رفض", text: "يفتح مريضاً غير مسند (P-1010): قفل أحمر ورسالة رفض، ولا يظهر زر الطوارئ.", user: "dr.ahmed", go: "/patients/P-1010" },
  { title: "2) طبيب طوارئ ← وصول طارئ", text: "اضغط «🚨 وصول طارئ»، اختر السبب وأكّد. لاحظ الشريط البرتقالي والعدّاد، والتاريخ الطبي المقفل. جرّب «طلب تمديد».", user: "dr.sara", go: "/patients/P-1001" },
  { title: "3) المدير يراقب", text: "الجلسة تظهر في الجدول مع تنبيه صوتي مباشر. اضغط «إلغاء فوري» أو انتظر الانتهاء.", user: "admin", go: "/admin" },
  { title: "4) إعادة الفتح بعد الانتهاء", text: "افتح P-1001 مجدداً: مرفوض حتى يُفعَّل وصول طارئ جديد.", user: "dr.sara", go: "/patients/P-1001" },
  { title: "5) المبرر والإشعار", text: "بعد انتهاء الجلسة اكتب مبرر الوصول في «مراجعة جلساتي الطارئة».", user: "dr.sara", go: "/doctor" },
  { title: "6) الطبيب المسؤول", text: "د. أحمد يرى إشعاراً بمن فتح سجل مريضه ولماذا.", user: "dr.ahmed", go: "/doctor" },
  { title: "7) المدقق", text: "راجع الرسوم والتنبيه المشبوه (د. رنا)، اضغط «فحص السلامة» ثم «محاكاة تلاعب» ثم افحص ثانية، ثم «استعادة». واعتمد المبرر أو ارفضه.", user: "auditor", go: "/audit" },
  { title: "8) إعادة التهيئة", text: "من الإعدادات اضغط «إعادة التعيين» لإرجاع البيانات الأصلية قبل العرض التالي.", user: "admin", go: "/admin" },
];

interface Ctx { on: boolean; toggle: () => void }
const DemoCtx = createContext<Ctx>({ on: false, toggle: () => {} });
export const useDemo = () => useContext(DemoCtx);

export function DemoProvider({ children }: { children: ReactNode }) {
  const [on, setOn] = useState(localStorage.getItem("semac_demo") === "1");
  const toggle = () => setOn((v) => { localStorage.setItem("semac_demo", v ? "0" : "1"); return !v; });
  return <DemoCtx.Provider value={{ on, toggle }}>{children}</DemoCtx.Provider>;
}

export function DemoGuide() {
  const { on, toggle } = useDemo();
  const { user, login } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const [i, setI] = useState(Number(localStorage.getItem("semac_demo_step") || 0));
  const [busy, setBusy] = useState(false);
  if (!on) return null;
  const s = STEPS[i];

  const run = async (n: number) => {
    const st = STEPS[n];
    setI(n); localStorage.setItem("semac_demo_step", String(n));
    setBusy(true);
    try {
      if (user?.username !== st.user) await login(st.user, "demo1234");
      if (st.prep) { await api("/admin/settings", { method: "PUT", body: { emergency_minutes: 1 } }); toast("تم ضبط مدة الطوارئ: دقيقة واحدة", "success"); }
      nav(st.go);
    } catch (e: any) { toast(e.message, "error"); } finally { setBusy(false); }
  };

  return (
    <div className="no-print fixed bottom-5 left-5 z-[90] w-80 max-w-[calc(100vw-2.5rem)] bg-white rounded-2xl shadow-2xl border border-brand-100 pop overflow-hidden">
      <div className="bg-brand-600 text-white px-4 py-2 flex items-center gap-2">
        <PlayCircle size={18} /> <span className="font-bold text-sm">وضع العرض — الخطوة {i + 1} من {STEPS.length}</span>
        <button onClick={toggle} className="mr-auto p-1 rounded hover:bg-white/20" title="إغلاق"><X size={16} /></button>
      </div>
      <div className="p-4">
        <div className="font-extrabold mb-1">{s.title}</div>
        <p className="text-sm text-slate-600 mb-3">{s.text}</p>
        <div className="text-xs text-slate-400 mb-3">الحساب: <b dir="ltr">{s.user}</b></div>
        <div className="flex items-center gap-2">
          <button className="btn-ghost !px-2" disabled={busy || i === 0} onClick={() => run(i - 1)} title="السابق"><ChevronRight size={18} /></button>
          <button className="btn-primary flex-1 !py-1.5" disabled={busy} onClick={() => run(i)}><Play size={15} /> تنفيذ الخطوة</button>
          <button className="btn-ghost !px-2" disabled={busy || i === STEPS.length - 1} onClick={() => run(i + 1)} title="التالي"><ChevronLeft size={18} /></button>
        </div>
      </div>
    </div>
  );
}
