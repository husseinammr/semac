import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldPlus, Siren, Settings2, ScrollText, LogIn, Stethoscope, PlayCircle } from "lucide-react";
import { useAuth, homeFor } from "../auth";
import { useToast } from "../components/Toast";
import { useDemo } from "../components/Demo";
import ThemeToggle from "../components/ThemeToggle";

const STAFF = [
  { u: "admin", label: "مدير النظام", sub: "م. هدى الربيعي", icon: Settings2, cls: "bg-teal-50 text-teal-700 hover:bg-teal-100" },
  { u: "auditor", label: "مدقق أمني", sub: "أ. قاسم الحمداني", icon: ScrollText, cls: "bg-purple-50 text-purple-700 hover:bg-purple-100" },
];
const DEPTS: { name: string; emergency?: boolean; docs: [string, string][] }[] = [
  { name: "الطوارئ", emergency: true, docs: [["dr.sara", "د. سارة التميمي"], ["dr.ali", "د. علي الكعبي"], ["dr.rana", "د. رنا الصافي"]] },
  { name: "الباطنية", docs: [["dr.ahmed", "د. أحمد الجبوري"], ["dr.omar", "د. عمر السامرائي"]] },
  { name: "القلبية", docs: [["dr.zainab", "د. زينب الموسوي"], ["dr.hassan", "د. حسن الطائي"]] },
  { name: "الأطفال", docs: [["dr.mustafa", "د. مصطفى العبيدي"], ["dr.layla", "د. ليلى الجنابي"]] },
  { name: "الجراحة", docs: [["dr.karim", "د. كريم العاني"]] },
];

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
  const demo = useDemo();
  const [username, setU] = useState("");
  const [password, setP] = useState("");
  const [busy, setBusy] = useState(false);

  const go = async (u: string, p: string) => {
    setBusy(true);
    try {
      const user = await login(u, p);
      toast(`مرحباً ${user.full_name}`, "success");
      nav(homeFor(user.role));
    } catch (e: any) {
      toast(e.message, "error");
    } finally { setBusy(false); }
  };
  const submit = (e: FormEvent) => { e.preventDefault(); go(username, password); };

  return (
    <div className="min-h-screen flex flex-col">
      <div className="banner bg-amber-100 text-amber-900 text-center text-xs font-bold py-1 px-3 border-b border-amber-200">نسخة تجريبية تعليمية – جميع البيانات وهمية</div>
      <div className="flex-1 grid lg:grid-cols-2">
        <div className="hidden lg:flex flex-col justify-center items-center bg-gradient-to-br from-brand-900 via-brand-700 to-brand-500 text-white p-12">
          <div className="bg-white/15 rounded-3xl p-5 mb-6"><ShieldPlus size={72} /></div>
          <h1 className="text-6xl font-extrabold tracking-widest">SEMAC</h1>
          <p className="mt-3 text-xl text-blue-100 text-center">نظام التحكم الآمن بالوصول الطبي في حالات الطوارئ</p>
          <p className="text-sm text-blue-200 mt-1">Secure Emergency Medical Access Control</p>
          <div className="mt-10 grid grid-cols-3 gap-4 text-center text-sm">
            {["أقل صلاحية", "وصول مؤقت", "تدقيق غير قابل للتلاعب"].map((t) => (
              <div key={t} className="bg-white/10 rounded-xl px-3 py-4 font-semibold">{t}</div>
            ))}
          </div>
        </div>
        <div className="flex items-center justify-center p-4 md:p-6">
          <div className="w-full max-w-md pop">
            <div className="lg:hidden text-center mb-4"><h1 className="text-4xl font-extrabold text-brand-700">SEMAC</h1></div>
            <div className="flex items-center gap-2 mb-1">
              <h2 className="text-2xl font-extrabold">تسجيل الدخول</h2>
              <ThemeToggle className="mr-auto !bg-slate-100 !text-slate-700 hover:!bg-slate-200 !py-1 text-sm" />
            </div>
            <p className="text-slate-500 mb-4 text-sm">نموذج تعليمي — جميع البيانات وهمية</p>
            <form onSubmit={submit} className="card space-y-3">
              <input className="input" placeholder="اسم المستخدم" value={username} onChange={(e) => setU(e.target.value)} autoComplete="username" />
              <input className="input" type="password" placeholder="كلمة المرور" value={password} onChange={(e) => setP(e.target.value)} autoComplete="current-password" />
              <button className="btn-primary w-full" disabled={busy || !username || !password}><LogIn size={18} /> دخول</button>
            </form>
            <div className="mt-5">
              <div className="text-sm font-bold text-slate-600 mb-2">دخول سريع للعرض</div>
              <div className="grid grid-cols-2 gap-3 mb-3">
                {STAFF.map((q) => (
                  <button key={q.u} disabled={busy} onClick={() => go(q.u, "demo1234")} className={`rounded-2xl p-3 text-right transition ${q.cls} disabled:opacity-50`}>
                    <q.icon size={20} /><div className="font-bold mt-1">{q.label}</div><div className="text-xs opacity-80">{q.sub}</div>
                  </button>
                ))}
              </div>
              <div className="card !p-3 space-y-2">
                {DEPTS.map((d) => (
                  <div key={d.name} className="flex flex-wrap items-center gap-2">
                    <span className={`w-20 shrink-0 text-xs font-extrabold flex items-center gap-1 ${d.emergency ? "text-red-600" : "text-brand-700"}`}>
                      {d.emergency ? <Siren size={14} /> : <Stethoscope size={14} />} {d.name}
                    </span>
                    {d.docs.map(([u, n]) => (
                      <button key={u} disabled={busy} onClick={() => go(u, "demo1234")}
                        className={`rounded-lg px-2.5 py-1 text-xs font-semibold transition disabled:opacity-50 ${d.emergency ? "bg-red-50 text-red-700 hover:bg-red-100" : "bg-brand-50 text-brand-700 hover:bg-brand-100"}`}>{n}</button>
                    ))}
                  </div>
                ))}
              </div>
              <button onClick={demo.toggle} className={`mt-3 w-full btn ${demo.on ? "bg-amber-400 text-amber-950" : "btn-ghost"}`}><PlayCircle size={17} /> وضع العرض الإرشادي {demo.on ? "(مفعّل)" : ""}</button>
              <div className="text-center text-sm text-slate-500 mt-4">إعداد: هبه ماجد ورسل كريم — إشراف: د. أزهار حسن</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
