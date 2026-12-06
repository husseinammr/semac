import { createContext, useContext, useState, useCallback, ReactNode } from "react";
import { CheckCircle2, AlertTriangle, XCircle, Info } from "lucide-react";

type Kind = "success" | "error" | "warning" | "info";
const ToastCtx = createContext<(msg: string, kind?: Kind) => void>(() => {});
export const useToast = () => useContext(ToastCtx);

const STYLE: Record<Kind, string> = {
  success: "bg-green-600", error: "bg-red-600", warning: "bg-orange-500", info: "bg-brand-500",
};
const ICON = { success: CheckCircle2, error: XCircle, warning: AlertTriangle, info: Info };

export function ToastProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<{ id: number; msg: string; kind: Kind }[]>([]);
  const push = useCallback((msg: string, kind: Kind = "info") => {
    const id = Date.now() + Math.random();
    setItems((x) => [...x, { id, msg, kind }]);
    setTimeout(() => setItems((x) => x.filter((i) => i.id !== id)), 4000);
  }, []);
  return (
    <ToastCtx.Provider value={push}>
      {children}
      <div className="fixed bottom-5 left-5 z-[100] flex flex-col gap-2">
        {items.map((t) => {
          const I = ICON[t.kind];
          return (
            <div key={t.id} className={`pop ${STYLE[t.kind]} text-white rounded-xl shadow-lg px-4 py-3 flex items-center gap-2 max-w-sm`}>
              <I size={20} /> <span className="text-sm font-semibold">{t.msg}</span>
            </div>
          );
        })}
      </div>
    </ToastCtx.Provider>
  );
}
