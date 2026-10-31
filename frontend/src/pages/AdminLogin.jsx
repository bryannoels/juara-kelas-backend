import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Button, Field, Notice, Shell, inputClass } from "../components/ui";
import { adminToken, api } from "../lib/api";

export default function AdminLogin() {
  const navigate = useNavigate();
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  if (adminToken.get()) return <Navigate to="/admin" replace />;

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      const res = await api.adminLogin(password);
      adminToken.set(res.token);
      navigate("/admin", { replace: true });
    } catch (err) {
      setError(err.message || "Gagal masuk");
      setSubmitting(false);
    }
  };

  return (
    <Shell center maxWidth="max-w-md">
      <div className="border-2 border-ink bg-mustard">
        <h1 className="border-b-2 border-ink px-5 py-4 text-5xl font-black leading-[0.9] tracking-tighter">
          Admin
          <br />
          Control
        </h1>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4 p-5">
          <Field label="Password">
            <input
              type="password"
              required
              autoFocus
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className={inputClass}
            />
          </Field>
          <Button type="submit" disabled={submitting || !password} className="py-4 text-xl">
            {submitting ? "Memeriksa…" : "Masuk"}
          </Button>
          {error && <Notice tone="err">{error}</Notice>}
        </form>
      </div>
    </Shell>
  );
}
