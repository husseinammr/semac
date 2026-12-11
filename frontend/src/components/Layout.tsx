import { ReactNode } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { ShieldPlus, LayoutDashboard, LogOut, Workflow, ScrollText, Settings2 } from "lucide-react";
import { useAuth } from "../auth";
import { ROLE_LABEL } from "../api";

export default function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  if (!user) return null;
  const home = user.role === "admin" ? "/admin" : user.role === "auditor" ? "/audit" : "/doctor";
  const items = [
    { to: home, label: user.role === "admin" ? "لوحة المدير" : user.role === "auditor" ? "لوحة المدقق" : "لوحة الطبيب",
      icon: user.role === "admin" ? Settings2 : user.role === "auditor" ? ScrollText : LayoutDashboard },
    { to: "/how", label: "كيف يعمل النظام", icon: Workflow },
  ];
  return (
    <div className="min-h-screen flex flex-col">
      <div className="bg-amber-100 text-amber-900 text-center text-xs font-bold py-1 px-3 border-b border-amber-200">
        نسخة تجريبية تعليمية – جميع البيانات وهمية
      </div>
      <div className="flex flex-1">
      <aside className="w-64 shrink-0 bg-gradient-to-b from-brand-900 to-brand-700 text-white flex flex-col p-5 sticky top-0 h-screen">
        <div className="flex items-center gap-3 mb-8">
          <div className="bg-white/15 rounded-xl p-2"><ShieldPlus size={28} /></div>
          <div>
            <div className="text-2xl font-extrabold tracking-wide leading-none">SEMAC</div>
            <div className="text-[11px] text-blue-200 mt-1">الوصول الطبي الطارئ الآمن</div>
          </div>
        </div>
        <nav className="flex flex-col gap-1">
          {items.map((i) => (
            <NavLink key={i.to} to={i.to} end
              className={({ isActive }) => `flex items-center gap-3 rounded-xl px-3 py-2.5 transition ${isActive ? "bg-white/20 font-bold" : "hover:bg-white/10 text-blue-100"}`}>
              <i.icon size={19} /> {i.label}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto">
          <div className="bg-white/10 rounded-xl p-3 mb-3">
            <div className="font-bold text-sm">{user.full_name}</div>
            <div className="text-xs text-blue-200 mt-0.5">{ROLE_LABEL[user.role]}</div>
            {user.department && <div className="text-xs mt-1 inline-block bg-white/15 rounded-md px-2 py-0.5">قسم {user.department}</div>}
          </div>
          <button onClick={() => { logout(); nav("/login"); }} className="w-full flex items-center justify-center gap-2 rounded-xl py-2 bg-white/10 hover:bg-white/20 transition">
            <LogOut size={18} /> تسجيل الخروج
          </button>
          <div className="text-[10px] text-blue-300 text-center mt-3">نموذج تعليمي — بيانات وهمية</div>
        </div>
      </aside>
      <main className="flex-1 min-w-0">{children}</main>
      </div>
    </div>
  );
}
