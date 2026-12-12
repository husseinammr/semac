import { useCallback, useEffect, useState } from "react";
import { BellRing, ClipboardCheck, Check, XCircle, Send } from "lucide-react";
import { api, fmtTime } from "../api";
import { useToast } from "./Toast";

export const REVIEW: Record<string, { label: string; cls: string }> = {
  missing: { label: "بانتظار المبرر", cls: "bg-orange-100 text-orange-700" },
  submitted: { label: "بانتظار المدقق", cls: "bg-brand-50 text-brand-700" },
  approved: { label: "معتمد", cls: "bg-green-50 text-green-700" },
  rejected: { label: "مرفوض", cls: "bg-red-100 text-red-700" },
};
const Badge = ({ s }: { s: string }) => <span className={`rounded-lg px-2 py-0.5 text-xs font-bold ${REVIEW[s].cls}`}>{REVIEW[s].label}</span>;

function usePolled<T>(path: string): [T[], () => void] {
  const [rows, setRows] = useState<T[]>([]);
  const load = useCallback(() => { api(path).then(setRows).catch(() => {}); }, [path]);
  useEffect(() => { load(); const t = setInterval(load, 5000); return () => clearInterval(t); }, [load]);
  return [rows, load];
}

/** Tells the assigned doctor who opened their patients' records in emergency mode. */
export function Notifications() {
  const [rows] = usePolled<any>("/emergency/notifications");
  if (!rows.length) return null;
  return (
    <div className="card mb-6 border-orange-200">
      <h2 className="font-extrabold flex items-center gap-2 mb-3"><BellRing size={19} className="text-orange-500" /> وصول طارئ إلى مرضاك (آخر 7 أيام)</h2>
      <div className="space-y-2">
        {rows.map((n) => (
          <div key={n.id} className="rounded-xl bg-orange-50 px-3 py-2 text-sm">
            <b>{n.doctor}</b> فتح سجل <b>{n.patient_name}</b> (<span dir="ltr">{n.patient_code}</span>) — {n.reason}
            <div className="text-xs text-slate-500">{fmtTime(n.started_at)} {n.status === "active" && <span className="text-red-600 font-bold mr-2">نشط الآن</span>}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

/** Emergency doctor: justify each ended session. Never blocks a new emergency access. */
export function MyReviews() {
  const [rows, load] = usePolled<any>("/emergency/reviews/mine");
  const [text, setText] = useState<Record<number, string>>({});
  const toast = useToast();
  const send = async (id: number) => {
    try { await api(`/emergency/${id}/justify`, { method: "POST", body: { text: text[id] || "" } }); toast("تم إرسال المبرر للمدقق", "success"); load(); }
    catch (e: any) { toast(e.message, "error"); }
  };
  if (!rows.length) return null;
  return (
    <div className="card mb-6">
      <h2 className="font-extrabold flex items-center gap-2 mb-1"><ClipboardCheck size={19} className="text-brand-600" /> مراجعة جلساتي الطارئة</h2>
      <p className="text-xs text-slate-500 mb-3">بعد انتهاء كل جلسة يُكتب مبرر يراجعه المدقق الأمني.</p>
      <div className="space-y-3">
        {rows.map((r) => (
          <div key={r.id} className="rounded-xl border border-slate-100 p-3">
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <b dir="ltr">{r.patient_code}</b> {r.patient_name} — {r.reason}
              <span className="text-xs text-slate-400">{fmtTime(r.started_at)}</span>
              <span className="mr-auto"><Badge s={r.review_status} /></span>
            </div>
            {r.justification && <div className="text-sm text-slate-600 mt-1">المبرر: {r.justification}</div>}
            {r.auditor_note && <div className="text-sm text-red-600">ملاحظة المدقق: {r.auditor_note}</div>}
            {(r.review_status === "missing" || r.review_status === "rejected") && (
              <div className="flex flex-wrap gap-2 mt-2">
                <input className="input flex-1 min-w-[220px]" placeholder="اكتب مبرر الوصول (10 أحرف على الأقل)" value={text[r.id] || ""} onChange={(e) => setText({ ...text, [r.id]: e.target.value })} />
                <button className="btn-primary" disabled={(text[r.id] || "").trim().length < 10} onClick={() => send(r.id)}><Send size={15} /> إرسال</button>
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

/** Auditor: approve or reject the justifications. */
export function ReviewQueue() {
  const [rows, load] = usePolled<any>("/audit/reviews");
  const [note, setNote] = useState<Record<number, string>>({});
  const toast = useToast();
  const decide = async (id: number, approve: boolean) => {
    try { await api(`/audit/reviews/${id}`, { method: "POST", body: { approve, note: note[id] || "" } }); toast(approve ? "تم اعتماد المبرر" : "تم رفض المبرر", approve ? "success" : "warning"); load(); }
    catch (e: any) { toast(e.message, "error"); }
  };
  return (
    <div className="card mb-5 overflow-x-auto">
      <h2 className="font-extrabold flex items-center gap-2 mb-3"><ClipboardCheck size={19} className="text-brand-600" /> المراجعة اللاحقة للوصول الطارئ</h2>
      <table className="w-full">
        <thead><tr>{["الطبيب", "المريض", "السبب", "المبرر", "الحالة", "القرار"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td className="td font-semibold">{r.doctor}</td>
              <td className="td whitespace-nowrap" dir="ltr">{r.patient_code}</td>
              <td className="td">{r.reason}</td>
              <td className="td text-slate-600 max-w-xs">{r.justification || "—"}{r.auditor_note && <div className="text-xs text-red-600">{r.auditor_note}</div>}</td>
              <td className="td whitespace-nowrap"><Badge s={r.review_status} /></td>
              <td className="td">
                {r.review_status === "submitted" && (
                  <div className="flex gap-1 items-center no-print">
                    <input className="input !py-1 !w-36 text-xs" placeholder="سبب الرفض" value={note[r.id] || ""} onChange={(e) => setNote({ ...note, [r.id]: e.target.value })} />
                    <button className="btn !px-2 !py-1 bg-green-600 text-white" title="اعتماد" onClick={() => decide(r.id, true)}><Check size={15} /></button>
                    <button className="btn-danger !px-2 !py-1" title="رفض" onClick={() => decide(r.id, false)}><XCircle size={15} /></button>
                  </div>
                )}
              </td>
            </tr>
          ))}
          {!rows.length && <tr><td colSpan={6} className="td text-center text-slate-400">لا توجد جلسات منتهية</td></tr>}
        </tbody>
      </table>
    </div>
  );
}
