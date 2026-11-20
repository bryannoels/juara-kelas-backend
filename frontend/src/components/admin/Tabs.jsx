import { useState } from "react";
import { api } from "../../lib/api";
import { formatLong } from "../../lib/dates";
import { Badge, Button, Field, Notice, Panel, inputClass } from "../ui";
import ExamForm from "./ExamForm";
import ExamEditRow from "./ExamEditRow";

const STATE_LABEL = {
  buka: "Terbuka",
  dimulai: "Sedang dikerjakan",
  selesai: "Selesai",
  belum_siap: "Belum siap",
  lewat: "Lewat",
  rest: "Libur",
};

export function TodayTab({ data, todayKey, studentId, onChanged }) {
  const [replanning, setReplanning] = useState(false);
  const [error, setError] = useState("");
  const [editingId, setEditingId] = useState(null);

  const replan = async () => {
    setReplanning(true);
    setError("");
    try {
      await api.replan(studentId);
      onChanged();
    } catch (e) {
      setError(e.message);
    } finally {
      setReplanning(false);
    }
  };

  const removeExam = async (examId) => {
    if (!window.confirm("Hapus ujian ini?")) return;
    try {
      await api.deleteExam(studentId, examId);
      onChanged();
    } catch (e) {
      setError(e.message);
    }
  };

  const plan = data.plan;
  return (
    <div className="grid gap-8 lg:grid-cols-2">
      <div className="flex flex-col gap-8">
        <Panel title="Kuis Malam Ini">
          <p className="text-2xl font-black">
            {STATE_LABEL[data.tonight.state] ?? data.tonight.state}
          </p>
          <p className="mt-1 text-sm font-bold">
            Tutup {new Date(data.tonight.close_at).toLocaleString("id-ID")}
          </p>
        </Panel>

        <JobsPanel quizDate={data.tonight.quiz_date} />

        <Panel
          title="Rencana AI"
          action={
            <Button
              variant="mustard"
              onClick={replan}
              disabled={replanning}
              className="px-3 py-2 text-sm"
            >
              {replanning ? "Menyusun…" : "Susun Ulang"}
            </Button>
          }
        >
          {plan?.summary ? (
            <>
              <p className="font-medium leading-relaxed">{plan.summary}</p>
              <p className="mt-2 text-sm font-bold">
                Pemicu: {plan.trigger} ·{" "}
                {new Date(plan.generated_at).toLocaleString("id-ID")}
              </p>
            </>
          ) : (
            <p className="font-bold">Belum ada rencana. Tekan Susun Ulang.</p>
          )}
          {error && (
            <div className="mt-3">
              <Notice tone="err">{error}</Notice>
            </div>
          )}
        </Panel>

        <Panel title="Topik Lemah">
          {data.weak_topics.length ? (
            <div className="flex flex-wrap gap-2">
              {data.weak_topics.map((t) => (
                <Badge key={t} tone="tomato">
                  {t}
                </Badge>
              ))}
            </div>
          ) : (
            <p className="font-bold">Belum ada topik lemah yang terdeteksi.</p>
          )}
        </Panel>
      </div>

      <div className="flex flex-col gap-8">
        <ExamForm
          studentId={studentId}
          todayKey={todayKey}
          onSaved={onChanged}
        />
        <Panel title="Ujian Terjadwal">
          {data.exams.length === 0 ? (
            <p className="font-bold">Belum ada ujian.</p>
          ) : (
            <ul className="flex flex-col gap-2">
              {data.exams.map((e) =>
                editingId === e.id ? (
                  <li key={e.id}>
                    <ExamEditRow
                      exam={e}
                      studentId={studentId}
                      todayKey={todayKey}
                      onSaved={() => {
                        setEditingId(null);
                        onChanged();
                      }}
                      onCancel={() => setEditingId(null)}
                    />
                  </li>
                ) : (
                  <li
                    key={e.id}
                    className="flex items-center justify-between gap-2 border-2 border-ink px-4 py-2 font-bold"
                  >
                    <div>
                      <p>{e.subject}</p>
                      <p className="text-sm capitalize">{formatLong(e.date)}</p>
                      {e.topics?.length > 0 && (
                        <p className="text-xs font-medium">
                          {e.topics.join(", ")}
                        </p>
                      )}
                    </div>
                    <div className="flex gap-2">
                      <Button
                        variant="plain"
                        className="px-3 py-1 text-sm"
                        onClick={() => setEditingId(e.id)}
                      >
                        Edit
                      </Button>
                      <Button
                        variant="plain"
                        className="px-3 py-1 text-sm"
                        onClick={() => removeExam(e.id)}
                      >
                        Hapus
                      </Button>
                    </div>
                  </li>
                ),
              )}
            </ul>
          )}
        </Panel>
      </div>
    </div>
  );
}

const JOBS = [
  ["generate", "Buat kuis"],
  ["email", "Kirim email"],
  ["remind_evening", "Pengingat sore"],
  ["remind_midnight", "Pengingat tengah malam"],
  ["cutoff", "Tutup kuis (cutoff)"],
];

export function JobsPanel({ quizDate }) {
  const [busy, setBusy] = useState("");
  const [log, setLog] = useState([]);

  const run = async (job) => {
    setBusy(job);
    try {
      const res = await api.runJob(job, quizDate);
      const text = Object.entries(res.results)
        .map(([id, status]) => `${id.slice(0, 6)}: ${status}`)
        .join(" · ");
      setLog((l) =>
        [{ job, text, ok: !text.includes("error") }, ...l].slice(0, 5),
      );
    } catch (e) {
      setLog((l) => [{ job, text: e.message, ok: false }, ...l].slice(0, 5));
    } finally {
      setBusy("");
    }
  };

  return (
    <Panel title="Jalankan Ulang Job">
      <p className="mb-3 text-sm font-bold">Tanggal kuis: {quizDate}</p>
      <div className="grid grid-cols-2 gap-2">
        {JOBS.map(([key, label]) => (
          <Button
            key={key}
            variant="plain"
            disabled={!!busy}
            onClick={() => run(key)}
            className="text-sm"
          >
            {busy === key ? "Berjalan…" : label}
          </Button>
        ))}
      </div>
      <ul className="mt-4 flex flex-col gap-2 text-sm">
        {log.map((entry, i) => (
          <li
            key={i}
            className={`border-2 border-ink px-3 py-2 font-bold ${entry.ok ? "bg-forest text-cream" : "bg-tomato text-cream"}`}
          >
            {entry.job}: {entry.text}
          </li>
        ))}
      </ul>
    </Panel>
  );
}

export function ResultsTab({ data }) {
  const statusOf = (q) => {
    if (q.is_completed) return ["forest", "Selesai"];
    if (q.missed) return ["tomato", "Terlewat"];
    return ["outline", "Menunggu"];
  };
  return (
    <Panel title="Hasil 60 Hari Terakhir">
      {data.quizzes.length === 0 ? (
        <p className="font-bold">Belum ada kuis.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b-2 border-ink">
                <th className="py-2 pr-4">Tanggal</th>
                <th className="py-2 pr-4">Mapel</th>
                <th className="py-2 pr-4">Tipe</th>
                <th className="py-2 pr-4">Skor</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody>
              {[...data.quizzes].reverse().map((q) => {
                const [tone, label] = statusOf(q);
                return (
                  <tr key={q.date} className="border-b border-ink/20">
                    <td className="py-2 pr-4 font-bold">{q.date}</td>
                    <td className="py-2 pr-4">{q.subjects.join(" + ")}</td>
                    <td className="py-2 pr-4">
                      {q.book_type === "closed_book" ? "Closed" : "Open"}
                    </td>
                    <td className="py-2 pr-4 tabular-nums">
                      {q.is_completed ? `${q.score}/${q.total}` : "–"}
                    </td>
                    <td className="py-2">
                      <Badge tone={tone}>{label}</Badge>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Panel>
  );
}

export function NotesTab({ data, studentId, onChanged }) {
  const [text, setText] = useState("");
  const [msg, setMsg] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    setMsg(null);
    try {
      const res = await api.addNote(studentId, text.trim());
      setText("");
      setMsg(
        res.plan_updated
          ? { tone: "ok", text: "Catatan masuk. AI sudah menyesuaikan jadwal." }
          : {
              tone: "err",
              text: res.message ?? "Catatan tersimpan, AI belum menyesuaikan.",
            },
      );
      onChanged();
    } catch (err) {
      setMsg({ tone: "err", text: err.message });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid gap-8 lg:grid-cols-2">
      <Panel title="Catatan Coaching">
        <form onSubmit={submit} className="flex flex-col gap-4">
          <Field label="Catatan untuk AI">
            <textarea
              required
              minLength={3}
              rows={5}
              className={inputClass}
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Fokus aljabar minggu ini"
            />
          </Field>
          <Button type="submit" variant="mustard" disabled={submitting}>
            {submitting ? "Mengirim…" : "Kirim Catatan"}
          </Button>
          {msg && <Notice tone={msg.tone}>{msg.text}</Notice>}
        </form>
      </Panel>
      <Panel title="Riwayat Catatan">
        {data.notes.length === 0 ? (
          <p className="font-bold">Belum ada catatan.</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {data.notes.map((n) => (
              <li key={n.id} className="border-2 border-ink p-3">
                <p className="font-medium">{n.text}</p>
                <p className="mt-2 flex items-center gap-2 text-xs font-bold">
                  <Badge tone={n.processed ? "forest" : "mustard"}>
                    {n.processed ? "Diproses AI" : "Menunggu"}
                  </Badge>
                  {new Date(n.created_at).toLocaleString("id-ID")}
                </p>
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  );
}

export function SettingsTab({ data, studentId, onChanged, onStudentAdded }) {
  const [form, setForm] = useState({
    default_subject: data.student.default_subject ?? "",
    is_default_active: !!data.student.is_default_active,
  });
  const [msg, setMsg] = useState(null);
  const [newStudent, setNewStudent] = useState({ name: "", email: "" });

  const save = async (e) => {
    e.preventDefault();
    try {
      await api.settings(studentId, form);
      setMsg({ tone: "ok", text: "Pengaturan tersimpan." });
      onChanged();
    } catch (err) {
      setMsg({ tone: "err", text: err.message });
    }
  };

  const addStudent = async (e) => {
    e.preventDefault();
    try {
      await api.createStudent(newStudent);
      setNewStudent({ name: "", email: "" });
      onStudentAdded();
    } catch (err) {
      setMsg({ tone: "err", text: err.message });
    }
  };

  return (
    <div className="grid gap-8 lg:grid-cols-2">
      <Panel title={`Pengaturan: ${data.student.name}`}>
        <form onSubmit={save} className="flex flex-col gap-4">
          <Field label="Mapel default">
            <input
              className={inputClass}
              value={form.default_subject}
              onChange={(e) =>
                setForm({ ...form, default_subject: e.target.value })
              }
              placeholder="Biologi"
            />
          </Field>
          <label className="flex items-center gap-3 font-bold">
            <input
              type="checkbox"
              className="h-5 w-5 accent-ink"
              checked={form.is_default_active}
              onChange={(e) =>
                setForm({ ...form, is_default_active: e.target.checked })
              }
            />
            Aktifkan mapel default saat tidak ada ujian
          </label>
          <Button type="submit">Simpan</Button>
          {msg && <Notice tone={msg.tone}>{msg.text}</Notice>}
        </form>
      </Panel>

      <Panel title="Tambah Siswa">
        <form onSubmit={addStudent} className="flex flex-col gap-4">
          <Field label="Nama">
            <input
              required
              className={inputClass}
              value={newStudent.name}
              onChange={(e) =>
                setNewStudent({ ...newStudent, name: e.target.value })
              }
            />
          </Field>
          <Field label="Email">
            <input
              required
              type="email"
              className={inputClass}
              value={newStudent.email}
              onChange={(e) =>
                setNewStudent({ ...newStudent, email: e.target.value })
              }
            />
          </Field>
          <Button type="submit" variant="mustard">
            Tambah
          </Button>
        </form>
      </Panel>
    </div>
  );
}
