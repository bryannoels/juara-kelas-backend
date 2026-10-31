import { useState } from "react";
import { api } from "../../lib/api";
import { Button, Field, Notice, Panel, inputClass } from "../ui";

export default function ExamForm({ studentId, todayKey, onSaved }) {
  const [subject, setSubject] = useState("");
  const [date, setDate] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [msg, setMsg] = useState(null); // { tone, text }

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!subject.trim() || !date) return;
    setSubmitting(true);
    setMsg(null);
    try {
      const res = await api.addExam(studentId, { subject: subject.trim(), date });
      setSubject("");
      setDate("");
      setMsg(
        res.plan_updated
          ? { tone: "ok", text: "Ujian tersimpan. AI sudah menyusun ulang jadwal." }
          : { tone: "err", text: "Ujian tersimpan, tapi AI belum bisa menyusun ulang. Tekan Susun Ulang." }
      );
      await onSaved();
    } catch (err) {
      setMsg({ tone: "err", text: err.message || "Gagal menyimpan" });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Panel title="Jadwalkan Ujian" tone="mustard">
      <form onSubmit={handleSubmit} className="flex flex-col gap-4">
        <Field label="Mata Pelajaran">
          <input
            type="text"
            required
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            placeholder="Matematika"
            className={inputClass}
          />
        </Field>
        <Field label="Tanggal">
          <input
            type="date"
            required
            min={todayKey}
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className={inputClass}
          />
        </Field>
        <Button type="submit" disabled={submitting} className="mt-1 py-4 text-xl">
          {submitting ? "AI menyusun jadwal…" : "Simpan Ujian"}
        </Button>
        {msg && <Notice tone={msg.tone}>{msg.text}</Notice>}
      </form>
    </Panel>
  );
}
