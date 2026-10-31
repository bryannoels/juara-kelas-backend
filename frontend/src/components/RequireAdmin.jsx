import { Navigate, Outlet } from "react-router-dom";
import { adminToken } from "../lib/api";

export default function RequireAdmin() {
  return adminToken.get() ? <Outlet /> : <Navigate to="/admin/login" replace />;
}
