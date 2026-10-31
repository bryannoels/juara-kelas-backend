import { useEffect, useState } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";

export default function Login() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [status, setStatus] = useState("Memverifikasi link ajaib kamu... ✨");

  useEffect(() => {
    const token = searchParams.get("token");

    if (!token) {
      setStatus("Token tidak ditemukan. Cek email kamu lagi ya!");
      return;
    }

    fetch(`http://127.0.0.1:8000/verify-token/${token}`)
      .then((res) => res.json())
      .then((data) => {
        if (data.status === "success") {
          localStorage.setItem("student_id", data.student_id);
          setStatus("Berhasil! Mengalihkan ke kuis...");
          setTimeout(() => navigate("/quiz"), 1000);
        } else {
          setStatus(data.detail || "Gagal memverifikasi token.");
        }
      })
      .catch(() => setStatus("Gagal terhubung ke server."));
  }, [searchParams, navigate]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 font-sans p-4">
      <div className="bg-white p-8 rounded-2xl shadow-sm text-center max-w-sm w-full border border-slate-100">
        <h1 className="text-xl font-bold text-slate-800">{status}</h1>
      </div>
    </div>
  );
}
