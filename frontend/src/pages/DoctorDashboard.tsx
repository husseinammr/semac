import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Users, Siren, Search, FolderOpen, Activity } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth";
import { Notifications, MyReviews } from "../components/Reviews";

export default function DoctorDashboard() {
  const { user } = useAuth();
  const nav = useNavigate();
  const [q, setQ] = useState("");
  const [patients, setPatients] = useState<any[]>([]);
  const [stats, setStats] = useState<any>(null);

  useEffect(() => { api("/stats").then(setStats); }, []);
  useEffect(() => { api("/patients?q=" + encodeURIComponent(q)).then(setPatients); }, [q]);

  const exact = /^p-\d+$/i.test(q.trim()) && !patients.some((p) => p.code.toLowerCase() === q.trim().toLowerCase());

  return (
    <div className="p-4 md:p-8 max-w-6xl">
      <h1 className="text-2xl font-extrabold">أهلاً، {user?.full_name}</h1>
      <p className="text-slate-500 mb-6 flex flex-wrap items-center gap-2">لوحة الطبيب — المرضى المسندون إليك فقط {user?.department && <span className="bg-brand-50 text-brand-700 font-bold rounded-full px-3 py-0.5 text-sm">قسم {user.department}</span>}</p>
      <div className="grid sm:grid-cols-3 gap-4 mb-8">
        <Stat icon={Users} label="عدد مرضاي" value={stats?.my_patients} cls="bg-brand-50 text-brand-600" />
        <Stat icon={Siren} label="الجلسات الطارئة اليوم" value={stats?.emergency_today} cls="bg-red-50 text-red-600" />
        <Stat icon={Activity} label="جلسات طارئة نشطة" value={stats?.active_emergency} cls="bg-orange-50 text-orange-600" />
      </div>
      <Notifications />
      {user?.role === "emergency_doctor" && <MyReviews />}
      <div className="card">
        <div className="flex flex-wrap items-center gap-3 mb-4">
          <h2 className="font-extrabold text-lg">مرضاي</h2>
          <div className="relative flex-1 min-w-[220px] max-w-md mr-auto">
            <Search size={18} className="absolute top-2.5 right-3 text-slate-400" />
            <input className="input !pr-10" placeholder="بحث ذكي: رقم، اسم، مرض، حساسية أو دواء (مثال: سكري)" value={q} onChange={(e) => setQ(e.target.value)} />
          </div>
        </div>
        {exact && (
          <div className="mb-4 rounded-xl bg-slate-50 border border-dashed p-3 flex items-center justify-between">
            <span className="text-sm text-slate-600">المريض <b dir="ltr">{q.trim().toUpperCase()}</b> ليس ضمن مرضاك.</span>
            <button className="btn-ghost" onClick={() => nav("/patients/" + q.trim().toUpperCase())}><FolderOpen size={16} /> محاولة فتح السجل</button>
          </div>
        )}
        <div className="overflow-x-auto rounded-xl border border-slate-100">
          <table className="w-full">
            <thead><tr><th className="th">رقم المريض</th><th className="th">الاسم</th><th className="th">العمر</th><th className="th">الجنس</th><th className="th">فصيلة الدم</th><th className="th">أمراض مزمنة</th><th className="th">الحساسية</th><th className="th"></th></tr></thead>
            <tbody>
              {patients.map((p) => (
                <tr key={p.code} className="hover:bg-slate-50 transition">
                  <td className="td font-bold text-brand-700" dir="ltr">{p.code}</td>
                  <td className="td">{p.name}</td><td className="td">{p.age}</td><td className="td">{p.gender}</td>
                  <td className="td"><span className="bg-red-50 text-red-700 font-bold rounded-lg px-2 py-0.5" dir="ltr">{p.blood_type}</span></td>
                  <td className="td"><Chips items={p.chronic} q={q} cls="bg-brand-50 text-brand-700" /></td>
                  <td className="td"><Chips items={p.allergies} q={q} cls="bg-orange-50 text-orange-700" /></td>
                  <td className="td text-left"><button className="btn-primary !py-1 !px-3" onClick={() => nav("/patients/" + p.code)}>فتح السجل</button></td>
                </tr>
              ))}
              {!patients.length && <tr><td className="td text-center text-slate-400" colSpan={8}>لا توجد نتائج</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function Stat({ icon: I, label, value, cls }: any) {
  return (
    <div className="card flex items-center gap-4">
      <div className={`rounded-2xl p-3 ${cls}`}><I size={26} /></div>
      <div><div className="text-3xl font-extrabold">{value ?? "—"}</div><div className="text-sm text-slate-500">{label}</div></div>
    </div>
  );
}

function Chips({ items, q, cls }: { items: string[]; q: string; cls: string }) {
  if (!items?.length) return <span className="text-slate-300">—</span>;
  const toks = q.trim().toLowerCase().split(/\s+/).filter(Boolean);
  return (
    <div className="flex flex-wrap gap-1 max-w-[260px]">
      {items.slice(0, 3).map((x) => {
        const hit = toks.some((t) => x.toLowerCase().includes(t));
        return <span key={x} className={`rounded-md px-1.5 py-0.5 text-[11px] font-semibold ${cls} ${hit ? "ring-2 ring-amber-400" : ""}`}>{x.split("(")[0].trim()}</span>;
      })}
      {items.length > 3 && <span className="text-[11px] text-slate-400">+{items.length - 3}</span>}
    </div>
  );
}
