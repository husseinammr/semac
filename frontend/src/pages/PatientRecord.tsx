import { useCallback, useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";
import { useNavigate, useParams } from "react-router-dom";
import { Lock, Siren, Droplets, AlertOctagon, Pill, HeartPulse, TriangleAlert, ClipboardList, FlaskConical, Scissors, Stethoscope, ArrowRight, Printer, TimerReset, Clock, ShieldX } from "lucide-react";
import { api, ApiError, fmtTime } from "../api";
import { useAuth } from "../auth";
import { useToast } from "../components/Toast";
import Modal from "../components/Modal";

const REASONS: [string, string][] = [
  ["unconscious", "فاقد للوعي"], ["accident", "حادث مروري"], ["critical", "حالة حرجة"], ["bleeding", "نزيف حاد"], ["other", "أخرى"],
];
const mmss = (s: number) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;

export default function PatientRecord() {
  const { code } = useParams();
  const nav = useNavigate();
  const { user } = useAuth();
  const toast = useToast();
  const [data, setData] = useState<any>(null);
  const [denied, setDenied] = useState<{ message: string; can_emergency: boolean } | null>(null);
  const [ended, setEnded] = useState<string | null>(null);
  const [modal, setModal] = useState<"emergency" | "extend" | null>(null);
  const [endAt, setEndAt] = useState(0);
  const [left, setLeft] = useState(0);
  const sid = useRef<number | null>(null);
  const [card, setCard] = useState<any>(null);
  useEffect(() => {
    const done = () => { document.body.classList.remove("print-card-mode"); setCard(null); };
    window.addEventListener("afterprint", done);
    return () => window.removeEventListener("afterprint", done);
  }, []);
  const printCard = async () => {
    try {
      setCard(await api(`/patients/${code}/card`, { method: "POST" }));
      setTimeout(() => { document.body.classList.add("print-card-mode"); window.print(); }, 150);
    } catch (e: any) { toast(e.message, "error"); }
  };

  const load = useCallback(async () => {
    setDenied(null); setEnded(null);
    try {
      const r = await api(`/patients/${code}`);
      setData(r);
      if (r.mode === "emergency") { sid.current = r.session.id; setEndAt(Date.now() + r.session.remaining_seconds * 1000); }
    } catch (e: any) {
      setData(null);
      if (e instanceof ApiError && e.status === 403) setDenied(e.detail);
      else toast(e.message, "error");
    }
  }, [code]);
  useEffect(() => { setData(null); load(); }, [load]);

  const finish = useCallback((msg: string) => {
    setData(null); setEnded(msg); toast(msg, "warning");
  }, []);

  // live countdown + server status check
  useEffect(() => {
    if (data?.mode !== "emergency") return;
    const t = setInterval(() => {
      const s = Math.max(0, Math.round((endAt - Date.now()) / 1000));
      setLeft(s);
      if (s === 0) finish("انتهت صلاحية الوصول الطارئ — تم إغلاق السجل تلقائياً");
    }, 500);
    const p = setInterval(async () => {
      if (!sid.current) return;
      try {
        const st = await api(`/emergency/${sid.current}/status`);
        if (st.status === "revoked") finish("تم إلغاء الوصول الطارئ من قبل مدير النظام");
        else if (st.status === "expired") finish("انتهت صلاحية الوصول الطارئ — تم إغلاق السجل تلقائياً");
        else setEndAt(Date.now() + st.remaining_seconds * 1000);
      } catch { /* ignore */ }
    }, 3000);
    setLeft(Math.max(0, Math.round((endAt - Date.now()) / 1000)));
    return () => { clearInterval(t); clearInterval(p); };
  }, [data?.mode, endAt, finish]);

  const back = <button className="btn-ghost mb-4" onClick={() => nav("/doctor")}><ArrowRight size={18} /> رجوع</button>;

  if (ended) return (
    <div className="p-4 md:p-8 max-w-3xl">{back}
      <div className="card text-center py-14 pop">
        <TimerReset size={64} className="mx-auto text-orange-500 mb-3" />
        <h2 className="text-2xl font-extrabold">{ended}</h2>
        <p className="text-slate-500 mt-2">لا يمكن إعادة فتح السجل دون تفعيل وصول طارئ جديد مع ذكر السبب.</p>
        <div className="flex flex-wrap justify-center gap-3 mt-6">
          <button className="btn-primary" onClick={load}>إعادة محاولة فتح السجل</button>
          <button className="btn-ghost" onClick={() => nav("/doctor")}>كتابة مبرر الوصول</button>
        </div>
      </div>
    </div>
  );

  if (denied) return (
    <div className="p-4 md:p-8 max-w-3xl">{back}
      <div className="card text-center py-14 border-red-200 pop">
        <div className="mx-auto w-24 h-24 rounded-full bg-red-50 flex items-center justify-center mb-4"><Lock size={48} className="text-red-600" /></div>
        <h2 className="text-2xl font-extrabold text-red-700">{denied.message}</h2>
        <p className="text-slate-500 mt-1">رقم السجل: <b dir="ltr">{code}</b> — تم تسجيل هذه المحاولة في سجل التدقيق.</p>
        {denied.can_emergency && (
          <button onClick={() => setModal("emergency")} className="btn-danger pulse-red mt-8 text-xl !px-8 !py-3"><Siren size={24} /> 🚨 وصول طارئ</button>
        )}
      </div>
      {modal === "emergency" && <EmergencyModal code={code!} onClose={() => setModal(null)} onDone={() => { setModal(null); toast("تم تفعيل الوصول الطارئ", "warning"); load(); }} />}
    </div>
  );

  if (!data) return <div className="p-10 text-slate-500">جارٍ التحميل…</div>;
  const p = data.patient;
  const emergency = data.mode === "emergency";

  return (
    <div>
      {emergency && (
        <div className={`sticky top-0 z-30 text-white px-6 py-3 flex items-center gap-3 shadow-md ${left <= 60 ? "bg-red-600" : "bg-orange-500"}`}>
          <Siren size={22} />
          <span className="font-extrabold">وصول طارئ — الوقت المتبقي</span>
          <span className="font-mono text-2xl font-extrabold bg-black/20 rounded-lg px-3" dir="ltr">{mmss(left)}</span>
          <span className="text-sm opacity-90 hidden md:inline">مسجَّل في سجل التدقيق</span>
          <button className="btn mr-auto bg-white/20 hover:bg-white/30 text-white" disabled={data.session.extensions >= 2} onClick={() => setModal("extend")}>
            <Clock size={16} /> طلب تمديد ({data.session.extensions}/{data.session.max_extensions})
          </button>
        </div>
      )}
      <div className="p-4 md:p-8 max-w-5xl">
        {back}
        <div className="card flex flex-wrap items-center gap-4 mb-5">
          <div className="rounded-2xl bg-brand-50 text-brand-600 p-3"><Stethoscope size={28} /></div>
          <div>
            <h1 className="text-xl font-extrabold">{p.name}</h1>
            <div className="text-sm text-slate-500"><span dir="ltr">{p.code}</span>{!emergency && ` · ${p.age} سنة · ${p.gender}`}</div>
          </div>
          {emergency
            ? <span className="mr-auto bg-orange-100 text-orange-700 font-bold rounded-full px-4 py-1">وضع الطوارئ — معلومات حرجة فقط</span>
            : <span className="mr-auto bg-green-100 text-green-700 font-bold rounded-full px-4 py-1">سجل كامل — مسند إليك</span>}
          <button className="btn-ghost no-print" onClick={printCard}><Printer size={17} /> طباعة بطاقة طوارئ</button>
        </div>

        <div className="grid md:grid-cols-2 gap-5">
          <Section icon={Droplets} title="فصيلة الدم (Blood Type)" tone="red"><div className="text-5xl font-extrabold text-red-600" dir="ltr">{p.blood_type}</div></Section>
          <Section icon={AlertOctagon} title="الحساسية (Allergies)" tone="red" items={p.allergies} empty="لا توجد حساسية معروفة" />
          <Section icon={Pill} title="الأدوية الحالية (Medications)" tone="blue" items={p.medications} empty="لا توجد أدوية" />
          <Section icon={HeartPulse} title="الأمراض المزمنة (Chronic Conditions)" tone="blue" items={p.chronic} empty="لا توجد" />
          <div className="md:col-span-2"><Section icon={TriangleAlert} title="التحذيرات الطبية (Warnings)" tone="orange" items={p.warnings} empty="لا توجد تحذيرات" /></div>
        </div>

        <div className="card mt-5">
          <h3 className="font-extrabold flex items-center gap-2 mb-3"><ClipboardList size={20} className="text-brand-600" /> التاريخ الطبي الكامل (Medical History)</h3>
          {emergency ? (
            <div className="rounded-xl bg-slate-100 text-slate-500 text-center py-10">
              <Lock size={36} className="mx-auto mb-2" />
              <div className="font-bold">🔒 غير متاح في وضع الطوارئ</div>
              <div className="text-sm">لم يرسل الخادم هذه البيانات أصلاً (أقل صلاحية).</div>
            </div>
          ) : (
            <div className="space-y-3">
              {p.history.map((h: any, i: number) => {
                const I = h.type === "lab" ? FlaskConical : h.type === "surgery" ? Scissors : Stethoscope;
                const lbl = h.type === "lab" ? "تحليل" : h.type === "surgery" ? "عملية" : "زيارة";
                return (
                  <div key={i} className="flex gap-3 rounded-xl border border-slate-100 p-3">
                    <div className="rounded-xl bg-brand-50 text-brand-600 p-2 h-fit"><I size={20} /></div>
                    <div><div className="font-bold">{h.title} <span className="text-xs bg-slate-100 rounded px-2 py-0.5 mr-1">{lbl}</span></div>
                      <div className="text-sm text-slate-600">{h.details}</div><div className="text-xs text-slate-400 mt-1" dir="ltr">{h.date}</div></div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
        {emergency && <div className="text-xs text-slate-400 mt-3 flex items-center gap-1"><ShieldX size={14} /> السبب: {data.session.reason} — بدأ في {fmtTime(data.session.started_at)} — {user?.full_name}</div>}
      </div>
      {card && createPortal(
        <div className="print-card">
          <h1>🚑 بطاقة طوارئ طبية — SEMAC</h1>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: 8 }}>
            <div><b style={{ fontSize: 17 }}>{card.name}</b><div style={{ fontSize: 12 }}>رقم المريض: {card.code}</div></div>
            <div style={{ textAlign: "center" }}><div style={{ fontSize: 11 }}>فصيلة الدم</div><div className="blood" dir="ltr">{card.blood_type}</div></div>
          </div>
          {([["الحساسية", card.allergies], ["الأدوية الحالية", card.medications], ["الأمراض المزمنة", card.chronic], ["تحذيرات", card.warnings]] as [string, string[]][]).map(([t, l]) => (
            <div key={t}><h3>{t}</h3><ul style={{ margin: 0, paddingInlineStart: 18 }}>{l.length ? l.map((x) => <li key={x}>{x}</li>) : <li>لا يوجد</li>}</ul></div>
          ))}
          <div style={{ fontSize: 10, color: "#666", marginTop: 10 }}>طُبعت بواسطة {user?.full_name} — {new Date().toLocaleString("ar-IQ-u-nu-latn")} — نموذج تعليمي، بيانات وهمية.</div>
        </div>, document.body)}
      {modal === "extend" && <ExtendModal id={data.session.id} onClose={() => setModal(null)} onDone={(s: any) => { setModal(null); setEndAt(Date.now() + s.remaining_seconds * 1000); setData({ ...data, session: s }); toast("تم تمديد الوصول الطارئ", "success"); }} />}
    </div>
  );
}

const TONE: Record<string, string> = { red: "bg-red-50 text-red-600", blue: "bg-brand-50 text-brand-600", orange: "bg-orange-50 text-orange-600" };
function Section({ icon: I, title, tone, items, empty, children }: any) {
  return (
    <div className="card pop h-full">
      <h3 className="font-extrabold flex items-center gap-2 mb-3"><span className={`rounded-lg p-1.5 ${TONE[tone]}`}><I size={18} /></span> {title}</h3>
      {children ?? (items?.length ? <ul className="space-y-1.5">{items.map((x: string) => <li key={x} className={`rounded-lg px-3 py-1.5 text-sm font-semibold ${TONE[tone]}`}>{x}</li>)}</ul> : <div className="text-slate-400 text-sm">{empty}</div>)}
    </div>
  );
}

function EmergencyModal({ code, onClose, onDone }: { code: string; onClose: () => void; onDone: () => void }) {
  const [type, setType] = useState("unconscious");
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const bad = type === "other" && text.trim().length < 3;
  const submit = async () => {
    setBusy(true);
    try { await api("/emergency/activate", { method: "POST", body: { patient_code: code, reason_type: type, reason_text: text } }); onDone(); }
    catch (e: any) { toast(e.message, "error"); setBusy(false); }
  };
  return (
    <Modal title="🚨 تفعيل الوصول الطارئ (Break-Glass)" onClose={onClose}>
      <p className="text-sm text-slate-500 mb-3">سيُمنح وصول مؤقت للمعلومات الحرجة فقط، ويُسجَّل الحدث باسمك في سجل التدقيق.</p>
      <div className="space-y-2">
        {REASONS.map(([k, l]) => (
          <label key={k} className={`flex items-center gap-3 rounded-xl border px-3 py-2 cursor-pointer transition ${type === k ? "border-red-500 bg-red-50" : "border-slate-200 hover:bg-slate-50"}`}>
            <input type="radio" name="reason" checked={type === k} onChange={() => setType(k)} className="accent-red-600" /> <span className="font-semibold">{l}</span>
          </label>
        ))}
      </div>
      {type === "other" && <textarea className="input mt-3" rows={3} placeholder="اكتب السبب (إلزامي)" value={text} onChange={(e) => setText(e.target.value)} />}
      <div className="flex gap-3 mt-5">
        <button className="btn-danger flex-1" disabled={bad || busy} onClick={submit}><Siren size={18} /> تأكيد الوصول الطارئ</button>
        <button className="btn-ghost" onClick={onClose}>إلغاء</button>
      </div>
    </Modal>
  );
}

function ExtendModal({ id, onClose, onDone }: { id: number; onClose: () => void; onDone: (s: any) => void }) {
  const [reason, setReason] = useState("");
  const [busy, setBusy] = useState(false);
  const toast = useToast();
  const submit = async () => {
    setBusy(true);
    try { onDone(await api(`/emergency/${id}/extend`, { method: "POST", body: { reason } })); }
    catch (e: any) { toast(e.message, "error"); setBusy(false); }
  };
  return (
    <Modal title="طلب تمديد الوصول الطارئ" onClose={onClose}>
      <p className="text-sm text-slate-500 mb-3">الحد الأقصى للتمديد مرتان. سبب التمديد إلزامي ويُسجَّل.</p>
      <textarea className="input" rows={3} placeholder="سبب التمديد" value={reason} onChange={(e) => setReason(e.target.value)} />
      <div className="flex gap-3 mt-4">
        <button className="btn-primary flex-1" disabled={reason.trim().length < 3 || busy} onClick={submit}>تأكيد التمديد</button>
        <button className="btn-ghost" onClick={onClose}>إلغاء</button>
      </div>
    </Modal>
  );
}
