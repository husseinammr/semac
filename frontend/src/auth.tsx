import { createContext, useContext, useEffect, useState, ReactNode } from "react";
import { api, User } from "./api";

interface Ctx { user: User | null; loading: boolean; login: (u: string, p: string) => Promise<User>; logout: () => void }
const AuthCtx = createContext<Ctx>(null as any);
export const useAuth = () => useContext(AuthCtx);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(!!localStorage.getItem("semac_token"));

  useEffect(() => {
    if (!localStorage.getItem("semac_token")) return;
    api<User>("/auth/me").then(setUser).catch(() => localStorage.removeItem("semac_token")).finally(() => setLoading(false));
  }, []);

  const login = async (username: string, password: string) => {
    const r = await api<{ token: string; user: User }>("/auth/login", { method: "POST", body: { username, password } });
    localStorage.setItem("semac_token", r.token);
    setUser(r.user);
    return r.user;
  };
  const logout = () => { localStorage.removeItem("semac_token"); setUser(null); };
  return <AuthCtx.Provider value={{ user, loading, login, logout }}>{children}</AuthCtx.Provider>;
}

export const homeFor = (role: string) => (role === "admin" ? "/admin" : role === "auditor" ? "/audit" : "/doctor");
