import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { StatusCard } from "../components/ui";
import { api } from "../lib/api";

export default function Login() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const [state, setState] = useState({ tone: "mustard", title: "Memverifikasi link…", detail: "" });
  const started = useRef(false); // StrictMode runs effects twice; a magic link is single-use

  useEffect(() => {
    if (started.current) return;
    started.current = true;

    const token = searchParams.get("token");
    if (!token) {
      setState({ tone: "tomato", title: "Token tidak ditemukan", detail: "Buka lagi link dari emailmu." });
      return;
    }

    api
      .verifyToken(token)
      .then((data) => {
        localStorage.setItem("student_id", data.student_id);
        setState({ tone: "forest", title: "Berhasil", detail: "Membuka kuis…" });
        setTimeout(() => navigate("/quiz"), 800);
      })
      .catch((e) =>
        setState({ tone: "tomato", title: "Link tidak bisa dipakai", detail: e.message || "Gagal memverifikasi token." })
      );
  }, [searchParams, navigate]);

  return (
    <StatusCard tone={state.tone} title={state.title}>
      {state.detail}
    </StatusCard>
  );
}
