export class ApiError extends Error {
  status: number;
  detail: any;
  constructor(status: number, detail: any) {
    super(typeof detail === "string" ? detail : detail?.message || "حدث خطأ");
    this.status = status;
    this.detail = detail;
  }
}

export const getToken = () => localStorage.getItem("semac_token");

export async function api<T = any>(path: string, opts: { method?: string; body?: any } = {}): Promise<T> {
  const res = await fetch("/api" + path, {
    method: opts.method || "GET",
    headers: { "Content-Type": "application/json", ...(getToken() ? { Authorization: `Bearer ${getToken()}` } : {}) },
    body: opts.body !== undefined ? JSON.stringify(opts.body) : undefined,
  });
  let data: any = null;
  try { data = await res.json(); } catch { /* empty */ }
  if (!res.ok) {
    if (res.status === 401 && !path.startsWith("/auth/login")) {
      localStorage.removeItem("semac_token");
      location.href = "/login";
    }
    throw new ApiError(res.status, data?.detail ?? "حدث خطأ");
  }
  return data as T;
}

export type Role = "doctor" | "emergency_doctor" | "admin" | "auditor";
export interface User { id: number; username: string; full_name: string; role: Role; department?: string }

export const ROLE_LABEL: Record<Role, string> = {
  doctor: "طبيب (Doctor)",
  emergency_doctor: "طبيب طوارئ (Emergency Doctor)",
  admin: "مدير النظام (Admin)",
  auditor: "مدقق أمني (Auditor)",
};

export const EVENTS: Record<string, { label: string; cls: string }> = {
  login: { label: "دخول", cls: "bg-blue-50 text-blue-700" },
  login_failed: { label: "دخول فاشل", cls: "bg-rose-50 text-rose-700" },
  access_granted: { label: "وصول عادي", cls: "bg-green-50 text-green-700" },
  access_denied: { label: "وصول مرفوض", cls: "bg-red-100 text-red-700" },
  emergency_activated: { label: "تفعيل طوارئ", cls: "bg-orange-100 text-orange-700" },
  emergency_access: { label: "وصول طارئ", cls: "bg-amber-50 text-amber-700" },
  emergency_extended: { label: "تمديد", cls: "bg-yellow-100 text-yellow-800" },
  emergency_expired: { label: "انتهاء", cls: "bg-slate-200 text-slate-700" },
  emergency_revoked: { label: "إلغاء", cls: "bg-purple-100 text-purple-700" },
  login_locked: { label: "قفل حساب", cls: "bg-rose-100 text-rose-800" },
  review_submitted: { label: "إرسال مبرر", cls: "bg-sky-50 text-sky-700" },
  review_approved: { label: "اعتماد مبرر", cls: "bg-green-100 text-green-800" },
  review_rejected: { label: "رفض مبرر", cls: "bg-red-50 text-red-700" },
  card_printed: { label: "طباعة بطاقة", cls: "bg-sky-50 text-sky-700" },
  settings_changed: { label: "تغيير إعدادات", cls: "bg-teal-50 text-teal-700" },
};

export const fmtTime = (iso: string) =>
  new Date(iso).toLocaleString("ar-IQ-u-nu-latn", { dateStyle: "short", timeStyle: "medium" });
