import { useEffect, useState } from "react";
import Latex from "../components/Latex";
import { useNavigate, useSearchParams } from "react-router-dom";
import "katex/dist/katex.min.css";
import { Card, PuffyButton, StudentShell } from "../components/student/ui";
import { api } from "../lib/api";
import { formatLong } from "../lib/dates";
import ReactMarkdown from "react-markdown";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";

function ExplainPanel({ r, date, questionIndex }) {
  const [ai, setAi] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const askAI = async () => {
    setLoading(true);
    setError("");

    try {
      const result = await api.explainMistake(date, questionIndex);
      setAi({ text: result.text, path: result.path });
    } catch (e) {
      setError(e.message || "Gagal memuat penjelasan AI.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mt-3">
      <PuffyButton
        variant="mint"
        onClick={askAI}
        disabled={loading}
        className="py-3 text-sm"
      >
        {loading
          ? "Sedang menjelaskan..."
          : "✨ Jelaskan kesalahan ini dengan AI"}
      </PuffyButton>

      {error && <p className="mt-2 text-sm text-red-600">{error}</p>}

      {ai && (
        <div className="mt-3 rounded-2xl bg-white/70 p-4 text-sm leading-relaxed dark:bg-black/20">
          <p className="mb-2 text-xs font-bold">
            {ai.path === "Lokal" ? "📱 Lokal" : "☁️ Cloud"}
          </p>
          <div
            className="prose prose-sm max-w-none text-[#405448] leading-7
                        prose-headings:font-bold prose-headings:text-[#315E47]
                        prose-strong:text-[#315E47]
                        prose-li:my-1"
          >
            <ReactMarkdown
              remarkPlugins={[remarkMath]}
              rehypePlugins={[rehypeKatex]}
            >
              {ai.text.replace(/\\([*_])/g, "$1")}
            </ReactMarkdown>
          </div>
        </div>
      )}
    </div>
  );
}

function Detail({ date, onBack }) {
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setData(null);
    setError("");
    api
      .historyDetail(date)
      .then(setData)
      .catch((e) => setError(e.message));
  }, [date]);

  if (error)
    return (
      <Card tone="rose">
        <p className="font-bold">{error}</p>
        <PuffyButton variant="ghost" onClick={onBack} className="mt-4">
          ← Kembali ke riwayat
        </PuffyButton>
      </Card>
    );
  if (!data)
    return (
      <Card>
        <p className="font-bold">Memuat pembahasan…</p>
      </Card>
    );

  return (
    <>
      <PuffyButton variant="ghost" onClick={onBack} className="mb-4">
        ← Kembali ke riwayat
      </PuffyButton>
      <Card tone={data.is_completed ? "mint" : "rose"} className="mb-4">
        <p className="text-sm font-bold opacity-70">{formatLong(data.date)}</p>
        <h2 className="text-xl font-black">{data.subjects.join(" + ")}</h2>
        <p className="font-bold">
          {data.is_completed
            ? `Skor ${data.score}/${data.total}`
            : "Tidak dikerjakan · skor 0"}
        </p>
      </Card>
      {data.results.map((r, i) => (
        <Card
          key={i}
          tone={!r.answered ? "rose" : r.is_correct ? "mint" : "rose"}
          className="mb-3"
        >
          <p className="text-sm font-bold opacity-70">
            Soal {i + 1} ·{" "}
            {!r.answered ? "Tidak dijawab" : r.is_correct ? "Benar" : "Salah"}
          </p>
          <div className="mt-2 font-bold leading-snug">
            <Latex>{r.question}</Latex>
          </div>
          {r.answered && !r.is_correct && (
            <p className="mt-2 text-sm line-through opacity-70">
              <Latex>{r.your_answer}</Latex>
            </p>
          )}
          <p className="mt-1 text-sm font-bold">
            Jawaban: <Latex>{r.correct_answer}</Latex>
          </p>
          <div className="mt-3 rounded-2xl bg-white/70 p-4 text-sm font-medium leading-relaxed dark:bg-black/20">
            <Latex>{r.explanation}</Latex>
          </div>
          {!r.is_correct && (
            <ExplainPanel r={r} date={date} questionIndex={i} />
          )}
        </Card>
      ))}
    </>
  );
}

export default function HistoryPage() {
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const selected = params.get("date");
  const [rows, setRows] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .history()
      .then((r) => setRows(r.history))
      .catch((e) => setError(e.message));
  }, []);

  const open = (date) => setParams({ date });
  const close = () => setParams({});

  if (selected)
    return (
      <StudentShell>
        <Detail date={selected} onBack={close} />
      </StudentShell>
    );

  return (
    <StudentShell>
      <div className="mb-4 flex items-center justify-between">
        <h1 className="text-2xl font-black">Riwayat Kuis</h1>
        <PuffyButton
          variant="ghost"
          className="w-auto px-4 py-2"
          onClick={() => navigate("/")}
        >
          Beranda
        </PuffyButton>
      </div>
      {error && (
        <Card tone="rose">
          <p className="font-bold">{error}</p>
        </Card>
      )}
      {!rows && !error && (
        <Card>
          <p className="font-bold">Memuat…</p>
        </Card>
      )}
      {rows && rows.length === 0 && (
        <Card>
          <p className="font-bold">Belum ada riwayat kuis.</p>
        </Card>
      )}
      {rows?.map((r) => (
        <Card
          key={r.date}
          tone={r.is_completed ? "mint" : "rose"}
          className="mb-3"
        >
          <button
            type="button"
            onClick={() => open(r.date)}
            className="w-full text-left"
          >
            <p className="text-sm font-bold opacity-70">{formatLong(r.date)}</p>
            <p className="font-black">{r.subjects.join(" + ")}</p>
            <p className="text-sm font-bold">
              {r.is_completed
                ? `Skor ${r.score}/${r.total}`
                : "Terlewat · skor 0"}{" "}
              · lihat pembahasan →
            </p>
          </button>
        </Card>
      ))}
    </StudentShell>
  );
}
