import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldPlus, Stethoscope, Siren, Settings2, ScrollText, LogIn } from "lucide-react";
import { useAuth, homeFor } from "../auth";
import { useToast } from "../components/Toast";

const QUICK = [
  { u: "dr.ahmed", label: "طبيب (Doctor)", sub: "د. أحمد الجبوري", icon: Stethoscope, cls: "bg-brand-50 text-brand-700 hover:bg-brand-100" },
  { u: "dr.sara", label: "طبيب طوارئ", sub: "د. سارة التميمي", icon: Siren, cls: "bg-red-50 text-red-700 hover:bg-red-100" },
  { u: "admin", label: "مدير النظام", sub: "م. هدى الربيعي", icon: Settings2, cls: "bg-teal-50 text-teal-700 hover:bg-teal-100" },
  { u: "auditor", label: "مدقق أمني", sub: "أ. قاسم الحمداني", icon: ScrollText, cls: "bg-purple-50 text-purple-700 hover:bg-purple-100" },
];

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const toast = useToast();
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
    <div className="bg-amber-100 text-amber-900 text-center text-xs font-bold py-1 px-3 border-b border-amber-200">نسخة تجريبية تعليمية – جميع البيانات وهمية</div>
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
      <div className="flex items-center justify-center p-6">
        <div className="w-full max-w-md pop">
          <div className="lg:hidden text-center mb-6"><h1 className="text-4xl font-extrabold text-brand-700">SEMAC</h1></div>
          <h2 className="text-2xl font-extrabold">تسجيل الدخول</h2>
          <p className="text-slate-500 mb-6 text-sm">نموذج تعليمي — جميع البيانات وهمية</p>
          <form onSubmit={submit} className="card space-y-3">
            <input className="input" placeholder="اسم المستخدم" value={username} onChange={(e) => setU(e.target.value)} autoComplete="username" />
            <input className="input" type="password" placeholder="كلمة المرور" value={password} onChange={(e) => setP(e.target.value)} autoComplete="current-password" />
            <button className="btn-primary w-full" disabled={busy || !username || !password}><LogIn size={18} /> دخول</button>
          </form>
          <div className="mt-6">
            <div className="text-sm font-bold text-slate-600 mb-2">دخول سريع للعرض</div>
            <div className="grid grid-cols-2 gap-3">
              {QUICK.map((q) => (
                <button key={q.u} disabled={busy} onClick={() => go(q.u, "demo1234")}
                  className={`rounded-2xl p-3 text-right transition ${q.cls} disabled:opacity-50`}>
                  <q.icon size={22} />
                  <div className="font-bold mt-1">{q.label}</div>
                  <div className="text-xs opacity-80">{q.sub}</div>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
    </div>
  );
}
