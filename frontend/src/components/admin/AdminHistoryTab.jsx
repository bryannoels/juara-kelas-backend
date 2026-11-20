import { useEffect, useState } from "react";
import Latex from "../Latex";
import "katex/dist/katex.min.css";
import { api } from "../../lib/api";
import { formatLong } from "../../lib/dates";
import { Badge, Button, Notice, Panel } from "../ui";

function Review({ studentId, date, onBack }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .adminHistoryDetail(studentId, date)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [studentId, date]);

  if (error) return <Notice tone="err">{error}</Notice>;
  if (!data) return <p className="font-bold">Memuat pembahasan…</p>;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <Button variant="plain" onClick={onBack} className="px-3 py-2 text-sm">
          ← Kembali
        </Button>
        <Badge tone={data.is_completed ? "forest" : "tomato"}>
          {data.is_completed
            ? `Skor ${data.score}/${data.total}`
            : "Tidak dikerjakan"}
        </Badge>
      </div>
      <h2 className="text-3xl font-black capitalize">
        {formatLong(data.date)}
      </h2>
      <p className="font-bold">{data.subjects.join(" + ")}</p>

      {data.results.map((r, i) => (
        <Panel
          key={i}
          title={`Soal ${i + 1}`}
          action={
            <Badge
              tone={
                !r.answered ? "outline" : r.is_correct ? "forest" : "tomato"
              }
            >
              {!r.answered ? "Tidak dijawab" : r.is_correct ? "Benar" : "Salah"}
            </Badge>
          }
        >
          <div className="mb-4 text-lg font-bold leading-snug">
            <Latex>{r.question}</Latex>
          </div>
          {r.answered && !r.is_correct && (
            <p className="font-bold">
              Jawaban siswa:{" "}
              <span className="line-through">
                <Latex>{r.your_answer}</Latex>
              </span>
            </p>
          )}
          <p className="font-bold">
            Kunci: <Latex>{r.correct_answer}</Latex>
          </p>
          <div className="mt-3 border-l-8 border-mustard bg-mustard/15 p-4 font-medium leading-relaxed">
            <Latex>{r.explanation}</Latex>
          </div>
        </Panel>
      ))}
    </div>
  );
}

export default function AdminHistoryTab({ studentId }) {
  const [rows, setRows] = useState(null);
  const [selected, setSelected] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setSelected(null);
    api
      .adminHistory(studentId)
      .then((r) => setRows(r.history))
      .catch((e) => setError(e.message));
  }, [studentId]);

  if (selected)
    return (
      <Review
        studentId={studentId}
        date={selected}
        onBack={() => setSelected(null)}
      />
    );

  return (
    <Panel title="Riwayat Kuis (60 hari)">
      {error && <Notice tone="err">{error}</Notice>}
      {!rows && !error && <p className="font-bold">Memuat…</p>}
      {rows && rows.length === 0 && (
        <p className="font-bold">Belum ada riwayat.</p>
      )}
      {rows && rows.length > 0 && (
        <ul className="flex flex-col gap-3">
          {rows.map((r) => (
            <li key={r.date}>
              <button
                type="button"
                onClick={() => setSelected(r.date)}
                className="flex w-full items-center justify-between border-2 border-ink px-4 py-3 text-left hover:bg-ink/5"
              >
                <div>
                  <p className="text-sm font-bold capitalize">
                    {formatLong(r.date)}
                  </p>
                  <p className="font-black">{r.subjects.join(" + ")}</p>
                </div>
                <Badge tone={r.is_completed ? "forest" : "tomato"}>
                  {r.is_completed ? `${r.score}/${r.total}` : "Terlewat"}
                </Badge>
              </button>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}
