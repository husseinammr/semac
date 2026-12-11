import { useState } from "react";
import { Moon, Sun } from "lucide-react";
import { applyTheme, currentTheme } from "../theme";

export default function ThemeToggle({ className = "" }: { className?: string }) {
  const [t, setT] = useState(currentTheme());
  const flip = () => { const n = t === "dark" ? "light" : "dark"; applyTheme(n); setT(n); };
  return (
    <button onClick={flip} title="الوضع الداكن / الفاتح" className={`flex items-center justify-center gap-2 rounded-xl py-2 px-3 bg-white/10 hover:bg-white/20 transition ${className}`}>
      {t === "dark" ? <Sun size={17} /> : <Moon size={17} />} {t === "dark" ? "الوضع الفاتح" : "الوضع الداكن"}
    </button>
  );
}
