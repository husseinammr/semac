import { Navigate, Route, Routes } from "react-router-dom";
import { ReactNode } from "react";
import { useAuth, homeFor } from "./auth";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import DoctorDashboard from "./pages/DoctorDashboard";
import PatientRecord from "./pages/PatientRecord";
import AdminDashboard from "./pages/AdminDashboard";
import AuditorDashboard from "./pages/AuditorDashboard";
import HowItWorks from "./pages/HowItWorks";
import { DemoGuide } from "./components/Demo";

function Guard({ roles, children }: { roles?: string[]; children: ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="p-10 text-center text-slate-500">جارٍ التحميل…</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to={homeFor(user.role)} replace />;
  return <Layout>{children}</Layout>;
}

export default function App() {
  const { user } = useAuth();
  const clinical = ["doctor", "emergency_doctor"];
  return (
    <>
    <DemoGuide />
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<Navigate to={user ? homeFor(user.role) : "/login"} replace />} />
      <Route path="/doctor" element={<Guard roles={clinical}><DoctorDashboard /></Guard>} />
      <Route path="/patients/:code" element={<Guard roles={clinical}><PatientRecord /></Guard>} />
      <Route path="/admin" element={<Guard roles={["admin"]}><AdminDashboard /></Guard>} />
      <Route path="/audit" element={<Guard roles={["auditor"]}><AuditorDashboard /></Guard>} />
      <Route path="/how" element={<Guard><HowItWorks /></Guard>} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
    </>
  );
}
