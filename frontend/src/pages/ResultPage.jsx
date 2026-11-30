import { useEffect, useState } from "react";
import Latex from "../components/Latex";
import { useNavigate } from "react-router-dom";
import "katex/dist/katex.min.css";
import {
  Card,
  Confetti,
  Flame,
  PuffyButton,
  StudentShell,
} from "../components/student/ui";
import { api } from "../lib/api";
import { formatLong } from "../lib/dates";
import { explainMistake } from "../lib/hybridAI";

function ExplainPanel({ r }) {
  const [ai, setAi] = useState(null);
  const [loading, setLoading] = useState(false);
  const [aiErr, setAiErr] = useState("");

  const askAi = async () => {
    setLoading(true);
    setAiErr("");
    try {
      const result = await explainMistake({
        question: r.question,
        options: Array.isArray(r.options) ? r.options : [],
        correctAnswer: r.correct_answer,
        yourAnswer: r.your_answer ?? "(tidak dijawab)",
      });
      setAi(result);
    } catch (e) {
      setAiErr(e.message || "Gagal memuat penjelasan. Coba lagi sebentar.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="mt-4 border-t border-[#E7DCEB] pt-3 dark:border-[#443A55]">
      <PuffyButton
        type="button"
        variant="mint"
        onClick={askAi}
        disabled={loading}
        className="py-3 text-sm"
      >
        {loading
          ? "Sedang menjelaskan..."
          : ai
            ? "Jelaskan lagi dengan AI"
            : "✨ Jelaskan kesalahan ini dengan AI"}
      </PuffyButton>

      {aiErr && (
        <p className="mt-2 text-sm font-semibold text-[#B4324F]">{aiErr}</p>
      )}

      {ai && (
        <div className="mt-3 rounded-2xl bg-white/70 p-4 text-sm leading-relaxed dark:bg-black/20">
          <span className="mb-2 inline-block rounded-full bg-[#E7E0FF] px-3 py-1 text-xs font-black text-[#2B2140]">
            {ai.path === "Lokal" ? "📱 Lokal" : "☁️ Cloud"}
          </span>
          <p className="whitespace-pre-line font-medium">{ai.text}</p>
        </div>
      )}
    </div>
  );
}

function ResultItem({ r, n }) {
  const [open, setOpen] = useState(!r.is_correct);

  return (
    <Card tone={r.is_correct ? "mint" : "rose"} className="mb-3">
      <div className="flex items-start justify-between gap-3">
        <p className="text-sm font-bold opacity-70">Soal {n}</p>
        <span
          className={`rounded-full px-3 py-1 text-xs font-black ${
            r.is_correct ? "bg-[#4FBF8C] text-white" : "bg-[#E06A9A] text-white"
          }`}
        >
          {r.is_correct ? "Benar" : "Salah"}
        </span>
      </div>
      <div className="mt-2 font-bold leading-snug">
        <Latex>{r.question}</Latex>
      </div>

      {!r.is_correct && r.your_answer && (
        <p className="mt-2 text-sm font-semibold line-through opacity-70">
          <Latex>{r.your_answer}</Latex>
        </p>
      )}
      <p className="mt-1 text-sm font-bold">
        Jawaban: <Latex>{r.correct_answer}</Latex>
      </p>

      <button
        type="button"
        onClick={() => setOpen(!open)}
        className="mt-3 text-sm font-bold underline"
      >
        {open ? "Sembunyikan pembahasan" : "Lihat pembahasan"}
      </button>
      {open && (
        <div className="mt-2 rounded-2xl bg-white/70 p-4 text-sm font-medium leading-relaxed dark:bg-black/20">
          <Latex>{r.explanation}</Latex>
        </div>
      )}

      <div className="mt-4 rounded-xl bg-yellow-200 p-3 text-black">
        DEBUG: is_correct = {String(r.is_correct)}
        <ExplainPanel r={r} />
      </div>
    </Card>
  );
}

export default function ResultPage() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    api
      .review()
      .then((result) => {
        console.log("REVIEW DATA:", result);
        setData(result);
      })
      .catch((e) => setError(e.message));
  }, []);

  if (error)
    return (
      <StudentShell>
        <Card tone="rose">
          <p className="font-bold">{error}</p>
          <div className="mt-4">
            <PuffyButton variant="ghost" onClick={() => navigate("/")}>
              Kembali ke beranda
            </PuffyButton>
          </div>
        </Card>
      </StudentShell>
    );
  if (!data)
    return (
      <StudentShell>
        <Card tone="lavender">
          <p className="font-bold">Memuat hasil...</p>
        </Card>
      </StudentShell>
    );

  const pct = data.total ? data.score / data.total : 0;
  const celebrate = pct >= 0.6;

  return (
    <StudentShell>
      {celebrate && <Confetti />}

      <Card tone="mint" className="mb-4">
        <Flame count={data.streak} />
        <h1 className="mt-4 text-2xl font-black">
          {celebrate
            ? "Mantap, progress kamu keren banget! 🎉"
            : "Kuis beres! Yuk bahas yang salah."}
        </h1>
        <p className="mt-2 font-bold">
          {data.score}/{data.total} benar · {data.subject}
        </p>
      </Card>

      {data.results.map((r, i) => (
        <ResultItem key={i} r={r} n={i + 1} />
      ))}

      {data.tomorrow && (
        <Card tone="butter" className="mb-4">
          <p className="text-sm font-bold opacity-70">
            Besok · {formatLong(data.tomorrow.date)}
          </p>
          <p className="mt-1 text-lg font-black">
            {data.tomorrow.needs_quiz
              ? data.tomorrow.subjects.join(" + ")
              : "Libur"}
          </p>
          <p className="mt-1 text-sm font-semibold opacity-80">
            Besok materinya ini ya, jangan kaget!
          </p>
        </Card>
      )}

      <PuffyButton onClick={() => navigate("/")}>
        Kembali ke beranda
      </PuffyButton>
    </StudentShell>
  );
}
