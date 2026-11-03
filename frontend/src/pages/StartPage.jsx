import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { Card, StudentShell } from "../components/student/ui";
import { api } from "../lib/api";

export default function StartPage() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const started = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    const token = params.get("token");
    if (!token) {
      setError("Link tidak lengkap. Buka lagi dari email kamu.");
      return;
    }
    api
      .exchange(token)
      .then(() => navigate("/", { replace: true }))
      .catch((e) => setError(e.message || "Link tidak bisa dipakai."));
  }, [params, navigate]);

  return (
    <StudentShell>
      <Card tone={error ? "rose" : "lavender"} className="text-center">
        <h1 className="text-2xl font-black">
          {error ? "Ups, linknya bermasalah" : "Sebentar ya..."}
        </h1>
        <p className="mt-2 font-semibold opacity-80">
          {error || "Lagi nyiapin kuis kamu ✨"}
        </p>
      </Card>
    </StudentShell>
  );
}
