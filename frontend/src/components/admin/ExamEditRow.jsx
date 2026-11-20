import { useState } from "react";
import { api } from "../../lib/api";
import { Button, Field, Notice, inputClass } from "../ui";

export default function ExamEditRow({
  exam,
  studentId,
  todayKey,
  onSaved,
  onCancel,
}) {
  const [form, setForm] = useState({
    subject: exam.subject,
    date: exam.date,
    topics: (exam.topics ?? []).join(", "),
  });
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.updateExam(studentId, exam.id, {
        subject: form.subject.trim(),
        date: form.date,
        topics: form.topics
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
      });
      setMsg({
        tone: res.plan_updated === false ? "err" : "ok",
        text: res.message ?? "Tersimpan.",
      });
      onSaved();
    } catch (err) {
      setMsg({ tone: "err", text: err.message });
    } finally {
      setBusy(false);
    }
  };

  return (
    <form
      onSubmit={save}
      className="flex flex-col gap-3 border-2 border-ink p-3"
    >
      <Field label="Mapel">
        <input
          required
          className={inputClass}
          value={form.subject}
          onChange={(e) => setForm({ ...form, subject: e.target.value })}
        />
      </Field>
      <Field label="Tanggal">
        <input
          required
          type="date"
          min={todayKey}
          className={inputClass}
          value={form.date}
          onChange={(e) => setForm({ ...form, date: e.target.value })}
        />
      </Field>
      <Field label="Materi / topik (pisahkan dengan koma)">
        <input
          className={inputClass}
          value={form.topics}
          onChange={(e) => setForm({ ...form, topics: e.target.value })}
        />
      </Field>
      <div className="flex gap-2">
        <Button
          type="submit"
          variant="mustard"
          disabled={busy}
          className="flex-1 py-2 text-sm"
        >
          {busy ? "Menyimpan…" : "Simpan"}
        </Button>
        <Button
          type="button"
          variant="plain"
          onClick={onCancel}
          className="flex-1 py-2 text-sm"
        >
          Batal
        </Button>
      </div>
      {msg && <Notice tone={msg.tone}>{msg.text}</Notice>}
    </form>
  );
}
