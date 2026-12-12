import { useCallback, useEffect, useRef, useState } from "react";
import { Siren, Settings2, Users, Link2, Ban, Timer, UserPlus, RotateCcw, Volume2, VolumeX, X } from "lucide-react";
import { api, fmtTime, ROLE_LABEL, Role } from "../api";
import { useToast } from "../components/Toast";

const TABS = [
  { k: "sessions", l: "الجلسات الطارئة النشطة", i: Siren },
  { k: "settings", l: "الإعدادات", i: Settings2 },
  { k: "users", l: "إدارة المستخدمين", i: Users },
  { k: "assign", l: "إسناد المرضى", i: Link2 },
];
const mmss = (s: number) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;

function beep() {
  try {
    const C = window.AudioContext || (window as any).webkitAudioContext;
    const c = new C();
    [880, 660, 880].forEach((f, i) => {
      const o = c.createOscillator(), g = c.createGain();
      o.frequency.value = f; g.gain.value = 0.08; o.connect(g); g.connect(c.destination);
      o.start(c.currentTime + i * 0.25); o.stop(c.currentTime + i * 0.25 + 0.18);
    });
  } catch { /* sound is optional */ }
}

export default function AdminDashboard() {
  const [tab, setTab] = useState("sessions");
  const toast = useToast();
  const [rows, setRows] = useState<any[]>([]);
  const [at, setAt] = useState(Date.now());
  const [fresh, setFresh] = useState<any | null>(null);
  const [mute, setMute] = useState(localStorage.getItem("semac_mute") === "1");
  const muteRef = useRef(mute);
  muteRef.current = mute;
  const seen = useRef<Set<number> | null>(null);
  const load = useCallback(async () => {
    try {
      const r = await api("/admin/emergency-sessions");
      setRows(r); setAt(Date.now());
      if (seen.current === null) { seen.current = new Set(r.map((x: any) => x.id)); return; }
      const added = r.filter((x: any) => !seen.current!.has(x.id));
      r.forEach((x: any) => seen.current!.add(x.id));
      if (added.length) {
        setFresh(added[0]);
        if (!muteRef.current) beep();
        toast(`تفعيل طوارئ جديد: ${added[0].doctor} ← ${added[0].patient_code}`, "warning");
      }
    } catch { /* ignore transient errors */ }
  }, []);
  useEffect(() => { load(); const t = setInterval(load, 3000); return () => clearInterval(t); }, [load]);
  const toggleMute = () => { const v = !mute; setMute(v); localStorage.setItem("semac_mute", v ? "1" : "0"); };
  return (
    <div className="p-4 md:p-8 max-w-6xl">
      <h1 className="text-2xl font-extrabold">لوحة مدير النظام</h1>
      <p className="text-slate-500 mb-5">مراقبة الوصول الطارئ وإدارة المستخدمين — دون الاطلاع على السجلات الطبية</p>
      {fresh && (
        <div className="pulse-red pop bg-red-600 text-white rounded-2xl px-4 py-3 mb-4 flex flex-wrap items-center gap-3">
          <Siren size={26} />
          <div className="flex-1 min-w-[200px]"><div className="font-extrabold">🚨 تفعيل طوارئ جديد</div>
            <div className="text-sm opacity-95">{fresh.doctor} ({fresh.doctor_department}) ← المريض <span dir="ltr">{fresh.patient_code}</span> — {fresh.reason}</div></div>
          <button className="btn bg-white/20 hover:bg-white/30 text-white !py-1" onClick={() => { setTab("sessions"); setFresh(null); }}>عرض الجلسة</button>
          <button className="p-1 rounded hover:bg-white/20" onClick={() => setFresh(null)}><X size={18} /></button>
        </div>
      )}
      <div className="flex items-center gap-3 mb-4">
        <div className={`rounded-2xl px-4 py-2 flex items-center gap-2 font-extrabold ${rows.length ? "bg-red-100 text-red-700" : "bg-green-100 text-green-700"}`}>
          <span className={`w-2.5 h-2.5 rounded-full ${rows.length ? "bg-red-600 animate-pulse" : "bg-green-600"}`} />
          جلسات طارئة نشطة الآن: <span className="text-2xl">{rows.length}</span>
        </div>
        <button className="btn-ghost !py-1.5 text-sm" onClick={toggleMute}>{mute ? <VolumeX size={16} /> : <Volume2 size={16} />} {mute ? "الصوت مكتوم" : "تنبيه صوتي"}</button>
      </div>
      <div className="flex flex-wrap gap-2 mb-5">
        {TABS.map((t) => (
          <button key={t.k} onClick={() => setTab(t.k)} className={`btn ${tab === t.k ? "bg-brand-500 text-white" : "bg-white border border-slate-200 text-slate-600 hover:bg-slate-50"}`}><t.i size={17} /> {t.l}</button>
        ))}
      </div>
      {tab === "sessions" && <Sessions rows={rows} at={at} reload={load} />}
      {tab === "settings" && <SettingsTab />}
      {tab === "users" && <UsersTab />}
      {tab === "assign" && <AssignTab />}
    </div>
  );
}

function Sessions({ rows, at, reload }: { rows: any[]; at: number; reload: () => void }) {
  const [, tick] = useState(0);
  const toast = useToast();
  useEffect(() => { const t = setInterval(() => tick((x) => x + 1), 1000); return () => clearInterval(t); }, []);
  const revoke = async (id: number) => {
    if (!confirm("سيتم إلغاء الوصول الطارئ فوراً وإغلاق السجل عند الطبيب. متابعة؟")) return;
    try { await api(`/admin/emergency-sessions/${id}/revoke`, { method: "POST" }); toast("تم إلغاء الجلسة فوراً", "success"); reload(); }
    catch (e: any) { toast(e.message, "error"); }
  };
  return (
    <div className="card">
      <div className="flex items-center gap-2 mb-3">
        <h2 className="font-extrabold text-lg">الجلسات الطارئة النشطة</h2>
        <span className="text-xs text-slate-400 flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-green-500 animate-pulse" /> تحديث تلقائي كل 3 ثوانٍ</span>
      </div>
      <div className="overflow-x-auto rounded-xl border border-slate-100">
        <table className="w-full">
          <thead><tr>{["الطبيب", "المريض", "السبب", "وقت البدء", "الوقت المتبقي", ""].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
          <tbody>
            {rows.map((s) => {
              const left = Math.max(0, s.remaining_seconds - Math.floor((Date.now() - at) / 1000));
              return (
                <tr key={s.id}>
                  <td className="td font-semibold">{s.doctor}<div className="text-xs font-normal text-slate-400">{s.doctor_department}</div></td>
                  <td className="td"><span dir="ltr" className="font-bold text-brand-700">{s.patient_code}</span> {s.patient_name}</td>
                  <td className="td">{s.reason}</td>
                  <td className="td text-xs">{fmtTime(s.started_at)}</td>
                  <td className="td"><span className={`font-mono font-bold rounded-lg px-2 py-0.5 ${left <= 60 ? "bg-red-100 text-red-700" : "bg-orange-100 text-orange-700"}`} dir="ltr">{mmss(left)}</span></td>
                  <td className="td text-left"><button className="btn-danger !py-1 !px-3" onClick={() => revoke(s.id)}><Ban size={15} /> إلغاء فوري</button></td>
                </tr>
              );
            })}
            {!rows.length && <tr><td colSpan={6} className="td text-center text-slate-400 py-8">لا توجد جلسات طارئة نشطة حالياً</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function ResetCard() {
  const toast = useToast();
  const [busy, setBusy] = useState(false);
  const reset = async () => {
    if (!confirm("سيتم حذف كل التغييرات والجلسات وسجل التدقيق وإعادة البيانات التجريبية لحالتها الأولى. متابعة؟")) return;
    setBusy(true);
    try { await api("/admin/reset-demo", { method: "POST" }); toast("تمت إعادة تعيين البيانات التجريبية", "success"); setTimeout(() => location.reload(), 800); }
    catch (e: any) { toast(e.message, "error"); setBusy(false); }
  };
  return (
    <div className="card max-w-xl mt-5 border-red-100">
      <h2 className="font-extrabold text-lg flex items-center gap-2 mb-1 text-red-700"><RotateCcw size={20} /> إعادة تعيين البيانات التجريبية</h2>
      <p className="text-sm text-slate-500 mb-4">يعيد كل شيء لحالته الأولى: المستخدمون والمرضى والإسناد والجلسات الطارئة وسجل التدقيق والإعدادات (للعرض فقط).</p>
      <button className="btn-danger" disabled={busy} onClick={reset}><RotateCcw size={17} /> إعادة التعيين</button>
    </div>
  );
}

function SettingsTab() {
  const [m, setM] = useState(10);
  const toast = useToast();
  useEffect(() => { api("/admin/settings").then((s) => setM(s.emergency_minutes)); }, []);
  const save = async (v: number) => {
    try { await api("/admin/settings", { method: "PUT", body: { emergency_minutes: v } }); setM(v); toast(`تم ضبط مدة الطوارئ: ${v} دقيقة`, "success"); }
    catch (e: any) { toast(e.message, "error"); }
  };
  return (
    <>
    <div className="card max-w-xl">
      <h2 className="font-extrabold text-lg flex items-center gap-2 mb-1"><Timer size={20} /> مدة الوصول الطارئ</h2>
      <p className="text-sm text-slate-500 mb-4">تُطبَّق على الجلسات الجديدة وعلى كل تمديد. الافتراضي 10 دقائق.</p>
      <div className="flex items-center gap-3">
        <input type="number" min={1} max={120} className="input !w-28" value={m} onChange={(e) => setM(+e.target.value)} />
        <span>دقيقة</span>
        <button className="btn-primary" onClick={() => save(m)}>حفظ</button>
        <button className="btn-ghost" onClick={() => save(1)}>دقيقة واحدة (للعرض)</button>
      </div>
    </div>
    <ResetCard />
    </>
  );
}

function UsersTab() {
  const [users, setUsers] = useState<any[]>([]);
  const [f, setF] = useState({ username: "", full_name: "", password: "", role: "doctor", department: "" });
  const toast = useToast();
  const load = () => api("/admin/users").then(setUsers);
  useEffect(() => { load(); }, []);
  const add = async () => {
    try { await api("/admin/users", { method: "POST", body: f }); toast("تمت إضافة المستخدم", "success"); setF({ username: "", full_name: "", password: "", role: "doctor", department: "" }); load(); }
    catch (e: any) { toast(e.message, "error"); }
  };
  const role = async (id: number, r: string) => {
    try { await api(`/admin/users/${id}`, { method: "PATCH", body: { role: r } }); toast("تم تغيير الدور", "success"); load(); }
    catch (e: any) { toast(e.message, "error"); load(); }
  };
  return (
    <div className="grid lg:grid-cols-3 gap-5">
      <div className="card lg:col-span-2 overflow-x-auto">
        <h2 className="font-extrabold text-lg mb-3">المستخدمون</h2>
        <table className="w-full"><thead><tr>{["الاسم", "القسم", "اسم المستخدم", "الدور"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
          <tbody>{users.map((u) => (
            <tr key={u.id}><td className="td font-semibold">{u.full_name}</td><td className="td">{u.department || "—"}</td><td className="td" dir="ltr">{u.username}</td>
              <td className="td"><select className="input !py-1" value={u.role} onChange={(e) => role(u.id, e.target.value)}>
                {(Object.keys(ROLE_LABEL) as Role[]).map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}</select></td></tr>))}
          </tbody></table>
      </div>
      <div className="card h-fit space-y-2">
        <h2 className="font-extrabold text-lg flex items-center gap-2"><UserPlus size={19} /> إضافة مستخدم</h2>
        <input className="input" placeholder="الاسم الكامل" value={f.full_name} onChange={(e) => setF({ ...f, full_name: e.target.value })} />
        <input className="input" placeholder="اسم المستخدم" dir="ltr" value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} />
        <input className="input" placeholder="القسم (اختياري)" value={f.department} onChange={(e) => setF({ ...f, department: e.target.value })} />
        <input className="input" type="password" placeholder="كلمة المرور (6+ أحرف)" value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} />
        <select className="input" value={f.role} onChange={(e) => setF({ ...f, role: e.target.value })}>
          {(Object.keys(ROLE_LABEL) as Role[]).map((r) => <option key={r} value={r}>{ROLE_LABEL[r]}</option>)}</select>
        <button className="btn-primary w-full" onClick={add}>إضافة</button>
      </div>
    </div>
  );
}

function AssignTab() {
  const [pts, setPts] = useState<any[]>([]);
  const [docs, setDocs] = useState<any[]>([]);
  const toast = useToast();
  const load = () => api("/admin/patients").then(setPts);
  useEffect(() => { load(); api("/admin/users").then((u) => setDocs(u.filter((x: any) => x.role === "doctor" || x.role === "emergency_doctor"))); }, []);
  const assign = async (code: string, id: number) => {
    try { await api(`/admin/patients/${code}/assign`, { method: "PUT", body: { doctor_id: id } }); toast("تم إسناد المريض", "success"); load(); }
    catch (e: any) { toast(e.message, "error"); }
  };
  return (
    <div className="card overflow-x-auto">
      <h2 className="font-extrabold text-lg mb-3">إسناد المرضى للأطباء</h2>
      <table className="w-full"><thead><tr>{["رقم المريض", "الاسم", "القسم", "الطبيب المسؤول"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
        <tbody>{pts.map((p) => (
          <tr key={p.code}><td className="td font-bold text-brand-700" dir="ltr">{p.code}</td><td className="td">{p.name}</td><td className="td">{p.department || "—"}</td>
            <td className="td"><select className="input !py-1 max-w-xs" value={p.doctor_id} onChange={(e) => assign(p.code, +e.target.value)}>
              {docs.map((d) => <option key={d.id} value={d.id}>{d.full_name}{d.department ? ` — ${d.department}` : ""}</option>)}</select></td></tr>))}
        </tbody></table>
    </div>
  );
}
