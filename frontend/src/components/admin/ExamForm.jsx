import { useState } from "react";
import { api } from "../../lib/api";
import { Button, Field, Notice, Panel, inputClass } from "../ui";

export default function ExamForm({ studentId, todayKey, onSaved }) {
  const [form, setForm] = useState({ subject: "", date: "", topics: "" });
  const [submitting, setSubmitting] = useState(false);
  const [msg, setMsg] = useState(null);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setMsg(null);
    try {
      const res = await api.addExamAdmin(studentId, {
        subject: form.subject.trim(),
        date: form.date,
        topics: form.topics
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
      });
      setForm({ subject: "", date: "", topics: "" });
      setMsg(
        res.plan_updated
          ? {
              tone: "ok",
              text: "Ujian tersimpan. AI sudah menyusun ulang jadwal.",
            }
          : {
              tone: "err",
              text: `Ujian tersimpan, tapi AI belum menyusun ulang. ${res.message ?? ""}`,
            },
      );
      onSaved();
    } catch (err) {
      setMsg({ tone: "err", text: err.message });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Panel title="Jadwalkan Ujian" tone="mustard">
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <Field label="Mata Pelajaran">
          <input
            required
            className={inputClass}
            value={form.subject}
            onChange={(e) => setForm({ ...form, subject: e.target.value })}
            placeholder="Matematika"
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
        <Field label="Topik (pisahkan dengan koma)">
          <input
            className={inputClass}
            value={form.topics}
            onChange={(e) => setForm({ ...form, topics: e.target.value })}
            placeholder="Limit, Turunan"
          />
        </Field>
        <Button type="submit" disabled={submitting} className="py-4 text-xl">
          {submitting ? "AI menyusun jadwal…" : "Simpan Ujian"}
        </Button>
        {msg && <Notice tone={msg.tone}>{msg.text}</Notice>}
      </form>
    </Panel>
  );
}
