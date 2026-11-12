import { useEffect, useState } from "react";
import { api } from "../../lib/api";
import { Button, Field, Notice, Panel, inputClass } from "../ui";

export default function MaterialsTab({ studentId, subjects = [] }) {
  const [files, setFiles] = useState([]);
  const [subject, setSubject] = useState("");
  const [file, setFile] = useState(null);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState(null);

  const load = () =>
    api
      .materials(studentId)
      .then((r) => setFiles(r.files))
      .catch((e) => setMsg({ tone: "err", text: e.message }));

  useEffect(() => {
    load();
    setSubject("");
  }, [studentId]);

  const upload = async (e) => {
    e.preventDefault();
    if (!file || !subject) return;
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.uploadMaterial(studentId, subject, file);
      setMsg({
        tone: res.status === "skipped" ? "err" : "ok",
        text: res.message,
      });
      setFile(null);
      load();
    } catch (err) {
      setMsg({ tone: "err", text: err.message });
    } finally {
      setBusy(false);
    }
  };

  const remove = async (hash) => {
    try {
      await api.deleteMaterial(studentId, hash);
      load();
    } catch (err) {
      setMsg({ tone: "err", text: err.message });
    }
  };

  return (
    <div className="grid gap-8 lg:grid-cols-2">
      <Panel title="Unggah Materi">
        {subjects.length === 0 ? (
          <p className="font-bold">
            Tambahkan mapel siswa di Pengaturan dulu sebelum mengunggah materi.
          </p>
        ) : (
          <form onSubmit={upload} className="flex flex-col gap-4">
            <Field label="Mata Pelajaran">
              <select
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className={inputClass}
              >
                <option value="">Pilih mapel</option>
                {subjects.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </Field>
            <Field label="File (.txt, .md, .pptx, .pdf, maks 5 MB)">
              <input
                type="file"
                accept=".txt,.md,.pptx,.pdf"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                className="font-bold"
              />
            </Field>
            <Button
              type="submit"
              variant="mustard"
              disabled={busy || !file || !subject}
            >
              {busy ? "Memproses…" : "Unggah"}
            </Button>
            {msg && <Notice tone={msg.tone}>{msg.text}</Notice>}
          </form>
        )}
      </Panel>

      <Panel title="Materi Tersimpan">
        {files.length === 0 ? (
          <p className="font-bold">Belum ada materi.</p>
        ) : (
          <ul className="flex flex-col gap-3">
            {files.map((f) => (
              <li
                key={f.file_hash}
                className="flex items-center justify-between gap-3 border-2 border-ink p-3"
              >
                <div>
                  <p className="font-black">{f.file_name}</p>
                  <p className="text-sm font-bold">
                    {f.subject} · {f.chunks} potongan
                  </p>
                </div>
                <Button
                  variant="plain"
                  onClick={() => remove(f.file_hash)}
                  className="px-3 py-1.5 text-sm"
                >
                  Hapus
                </Button>
              </li>
            ))}
          </ul>
        )}
      </Panel>
    </div>
  );
}
