import { useCallback, useEffect, useState } from "react";
import { ShieldCheck, ShieldAlert, FlaskConical, Undo2, BellRing, Filter, Download, Printer, BarChart3 } from "lucide-react";
import { api, EVENTS, fmtTime, getToken } from "../api";
import { useToast } from "../components/Toast";
import { ReviewQueue } from "../components/Reviews";

export default function AuditorDashboard() {
  const toast = useToast();
  const [logs, setLogs] = useState<any[]>([]);
  const [alerts, setAlerts] = useState<any[]>([]);
  const [actors, setActors] = useState<any[]>([]);
  const [f, setF] = useState({ actor_id: "", patient: "", event: "", date_from: "", date_to: "" });
  const [res, setRes] = useState<{ ok: boolean; broken_at: number | null } | null>(null);
  const [stats, setStats] = useState<any>(null);
  useEffect(() => { api("/audit/stats").then(setStats); }, []);
  const qs = () => new URLSearchParams(Object.entries(f).filter(([, v]) => v)).toString();
  const exportCsv = async () => {
    const r = await fetch("/api/audit/export.csv?" + qs(), { headers: { Authorization: `Bearer ${getToken()}` } });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await r.blob()); a.download = "semac_audit_log.csv"; a.click();
    toast("تم تصدير سجل التدقيق (CSV) مع قيمة آخر Hash", "success");
  };

  const load = useCallback(() => {
    api("/audit?" + new URLSearchParams(Object.entries(f).filter(([, v]) => v)).toString()).then(setLogs);
    api("/audit/alerts").then(setAlerts);
  }, [f]);
  useEffect(() => { load(); }, [load]);
  useEffect(() => { api("/audit/actors").then(setActors); }, []);

  const verify = async () => {
    const r = await api("/audit/verify"); setRes(r);
    toast(r.ok ? "السجل سليم" : `تم اكتشاف تلاعب في السجل رقم ${r.broken_at}`, r.ok ? "success" : "error");
  };
  const tamper = async () => { const r = await api("/audit/simulate-tamper", { method: "POST" }); toast(`تم تعديل السجل رقم ${r.record_id ?? ""} مباشرة في قاعدة البيانات (محاكاة)`, "warning"); load(); };
  const restore = async () => { await api("/audit/restore", { method: "POST" }); setRes(null); toast("تمت استعادة السجل الأصلي", "success"); load(); };

  return (
    <div className="p-4 md:p-8 max-w-7xl">
      <h1 className="text-2xl font-extrabold">لوحة المدقق الأمني</h1>
      <p className="text-slate-500 mb-5">سجل التدقيق مرتبط بسلسلة SHA-256 — أي تعديل يكسر السلسلة</p>

      <div className="card mb-5 no-print">
        <div className="flex flex-wrap items-center gap-3">
          <button className="btn-primary" onClick={verify}><ShieldCheck size={18} /> فحص سلامة سجل التدقيق</button>
          <button className="btn bg-amber-100 text-amber-800 hover:bg-amber-200" onClick={tamper}><FlaskConical size={18} /> محاكاة تلاعب (للعرض فقط)</button>
          <button className="btn-ghost" onClick={restore}><Undo2 size={18} /> استعادة</button>
          {res && (res.ok
            ? <div className="pop mr-auto flex items-center gap-2 bg-green-50 text-green-700 font-extrabold rounded-xl px-4 py-2"><ShieldCheck size={22} /> ✅ السجل سليم</div>
            : <div className="pop mr-auto flex items-center gap-2 bg-red-50 text-red-700 font-extrabold rounded-xl px-4 py-2"><ShieldAlert size={22} /> ❌ تم اكتشاف تلاعب في السجل رقم {res.broken_at}</div>)}
        </div>
      </div>

      {stats && <Charts s={stats} />}

      <ReviewQueue />

      <div className="card mb-5">
        <h2 className="font-extrabold flex items-center gap-2 mb-3"><BellRing size={19} className="text-orange-500" /> تنبيهات مشبوهة</h2>
        {alerts.length ? <div className="grid md:grid-cols-2 gap-3">{alerts.map((a, i) => (
          <div key={i} className={`rounded-xl p-3 border ${a.severity === "high" ? "bg-red-50 border-red-200" : "bg-orange-50 border-orange-200"}`}>
            <div className="font-bold">{a.title}</div><div className="text-sm text-slate-600">{a.message}</div></div>))}</div>
          : <div className="text-slate-400 text-sm">لا توجد تنبيهات خلال الساعة الأخيرة ✔</div>}
      </div>

      <div className="card">
        <div className="flex flex-wrap items-center gap-2 mb-3">
          <h2 className="font-extrabold flex items-center gap-2"><Filter size={19} /> سجل التدقيق</h2>
          <div className="mr-auto flex gap-2 no-print">
            <button className="btn-ghost !py-1.5 text-sm" onClick={exportCsv}><Download size={16} /> تصدير CSV</button>
            <button className="btn-ghost !py-1.5 text-sm" onClick={() => window.print()}><Printer size={16} /> طباعة / PDF</button>
          </div>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-5 gap-2 mb-4 no-print">
          <select className="input" value={f.actor_id} onChange={(e) => setF({ ...f, actor_id: e.target.value })}><option value="">كل الأطباء</option>{actors.map((a) => <option key={a.id} value={a.id}>{a.name}{a.department ? ` — ${a.department}` : ""}</option>)}</select>
          <input className="input" placeholder="رقم المريض" dir="ltr" value={f.patient} onChange={(e) => setF({ ...f, patient: e.target.value })} />
          <select className="input" value={f.event} onChange={(e) => setF({ ...f, event: e.target.value })}><option value="">كل الأحداث</option>{Object.entries(EVENTS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}</select>
          <input className="input" type="date" value={f.date_from} onChange={(e) => setF({ ...f, date_from: e.target.value })} />
          <input className="input" type="date" value={f.date_to} onChange={(e) => setF({ ...f, date_to: e.target.value })} />
        </div>
        <div className="overflow-x-auto rounded-xl border border-slate-100">
          <table className="w-full">
            <thead><tr>{["#", "الوقت", "المستخدم", "المريض", "الحدث", "التفاصيل", "Hash"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
            <tbody>{logs.map((r) => {
              const ev = EVENTS[r.event] || { label: r.event, cls: "bg-slate-100" };
              return (
                <tr key={r.id} className={res && !res.ok && r.id === res.broken_at ? "bg-red-50" : ""}>
                  <td className="td font-bold">{r.id}</td><td className="td text-xs whitespace-nowrap">{fmtTime(r.ts)}</td>
                  <td className="td">{r.actor_name}{r.actor_department && <div className="text-xs text-slate-400">{r.actor_department}</div>}</td><td className="td whitespace-nowrap" dir="ltr">{r.patient_code || "—"}</td>
                  <td className="td"><span className={`rounded-lg px-2 py-0.5 text-xs font-bold whitespace-nowrap ${ev.cls}`}>{ev.label}</span></td>
                  <td className="td text-slate-600">{r.details}</td>
                  <td className="td font-mono text-[10px] text-slate-400" dir="ltr">{r.hash.slice(0, 10)}…</td>
                </tr>);
            })}
              {!logs.length && <tr><td colSpan={7} className="td text-center text-slate-400 py-8">لا توجد سجلات</td></tr>}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function Charts({ s }: { s: any }) {
  const max = Math.max(1, ...s.per_day.flatMap((d: any) => [d.access, d.denied, d.emergency]));
  const topMax = Math.max(1, ...s.top_emergency.map((t: any) => t.count));
  const SERIES = [["access", "وصول عادي", "bg-green-500"], ["denied", "مرفوض", "bg-red-500"], ["emergency", "تفعيل طوارئ", "bg-orange-500"]];
  return (
    <div className="grid lg:grid-cols-3 gap-5 mb-5">
      <div className="card lg:col-span-2">
        <h2 className="font-extrabold flex items-center gap-2 mb-1"><BarChart3 size={19} className="text-brand-600" /> النشاط خلال آخر 7 أيام</h2>
        <div className="flex gap-4 text-xs text-slate-500 mb-3">
          {SERIES.map(([, l, c]) => <span key={l} className="flex items-center gap-1"><span className={`w-3 h-3 rounded ${c}`} /> {l}</span>)}
        </div>
        <div className="flex items-end gap-2 h-40">
          {s.per_day.map((d: any) => (
            <div key={d.date} className="flex-1 flex flex-col items-center gap-1 min-w-0">
              <div className="flex items-end gap-[3px] h-32 w-full justify-center">
                {SERIES.map(([k, l, c]) => (
                  <div key={k} title={`${l}: ${d[k]}`} className={`w-1/4 max-w-[14px] rounded-t ${c}`} style={{ height: `${(d[k] / max) * 100}%`, minHeight: d[k] ? 3 : 0 }} />
                ))}
              </div>
              <div className="text-[10px] text-slate-400" dir="ltr">{d.date.slice(5)}</div>
            </div>
          ))}
        </div>
      </div>
      <div className="card">
        <div className="text-sm font-bold text-slate-600">نسبة الرفض</div>
        <div className="flex items-end gap-2 mt-1">
          <span className="text-4xl font-extrabold text-red-600" dir="ltr">{s.denial_rate}%</span>
          <span className="text-xs text-slate-500 mb-1">{s.totals.denied} مرفوض من {s.totals.attempts} محاولة</span>
        </div>
        <div className="h-2 rounded-full bg-slate-100 mt-2 overflow-hidden"><div className="h-full bg-red-500" style={{ width: `${Math.min(100, s.denial_rate)}%` }} /></div>
        <div className="text-sm font-bold text-slate-600 mt-5 mb-2">أكثر الأطباء تفعيلاً للطوارئ</div>
        <div className="space-y-2">
          {s.top_emergency.map((t: any) => (
            <div key={t.name}>
              <div className="flex justify-between text-xs"><span className="truncate">{t.name} <span className="text-slate-400">{t.department}</span></span><b>{t.count}</b></div>
              <div className="h-2 rounded-full bg-slate-100 overflow-hidden"><div className={`h-full ${t.count > 3 ? "bg-red-500" : "bg-orange-400"}`} style={{ width: `${(t.count / topMax) * 100}%` }} /></div>
            </div>
          ))}
          {!s.top_emergency.length && <div className="text-xs text-slate-400">لا توجد بيانات</div>}
        </div>
      </div>
    </div>
  );
}
