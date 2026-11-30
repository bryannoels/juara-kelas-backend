import { useCallback, useEffect, useRef, useState } from "react";
import Latex from "../components/Latex";
import { useNavigate } from "react-router-dom";
import "katex/dist/katex.min.css";
import { Card, PuffyButton, StudentShell } from "../components/student/ui";
import { api, isDemoMode } from "../lib/api";

const fmt = (sec) =>
  `${String(Math.floor(sec / 60)).padStart(2, "0")}:${String(sec % 60).padStart(2, "0")}`;

export default function QuizPage() {
  const demo = isDemoMode();
  const navigate = useNavigate();
  const [quiz, setQuiz] = useState(null);
  const [error, setError] = useState("");
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [now, setNow] = useState(Date.now());
  const [submitting, setSubmitting] = useState(false);
  const started = useRef(false);
  const submitted = useRef(false);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    api
      .startQuiz()
      .then(setQuiz)
      .catch((e) => setError(e.message));
  }, []);

  useEffect(() => {
    if (!quiz) return;
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, [quiz]);

  const submit = useCallback(async () => {
    if (submitted.current || !quiz) return;
    submitted.current = true;
    setSubmitting(true);
    try {
      await api.submitQuiz(quiz.questions.map((_, i) => answers[i] ?? null));
      navigate("/kuis/hasil", { replace: true });
    } catch (e) {
      submitted.current = false;
      setSubmitting(false);
      setError(e.message);
    }
  }, [quiz, answers, navigate]);

  const remaining = quiz
    ? Math.max(0, Math.floor((new Date(quiz.deadline).getTime() - now) / 1000))
    : null;

  useEffect(() => {
    if (quiz && remaining === 0) submit();
  }, [quiz, remaining, submit]);

  if (error)
    return (
      <StudentShell>
        <Card tone="rose">
          <p className="font-bold">{error}</p>
          <div className="mt-4">
            <PuffyButton variant="ghost" onClick={() => navigate("/")}>
              {demo ? "Back to home" : "Kembali ke beranda"}
            </PuffyButton>
          </div>
        </Card>
      </StudentShell>
    );

  if (!quiz)
    return (
      <StudentShell>
        <Card tone="lavender">
          <p className="font-bold">
            {demo ? "Preparing your quiz..." : "Menyiapkan soal..."}
          </p>
        </Card>
      </StudentShell>
    );

  const q = quiz.questions[index];
  const total = quiz.questions.length;
  const answeredCount = Object.keys(answers).length;
  const lowTime = remaining <= 300;

  return (
    <StudentShell>
      <div className="mb-4 flex items-center justify-between">
        <span className="rounded-full bg-[#E7E0FF] px-4 py-1.5 text-sm font-bold dark:bg-[#2A2445]">
          {quiz.subjects.join(" + ")}
        </span>
        <span
          className={`rounded-full px-4 py-1.5 text-sm font-black tabular-nums ${lowTime ? "bg-[#FFE0EA] text-[#B4324F] dark:bg-[#3A1F2A]" : "bg-white dark:bg-[#26213A]"}`}
        >
          ⏱ {fmt(remaining)}
        </span>
      </div>

      <div
        className="mb-4 flex gap-1.5"
        role="group"
        aria-label={demo ? "Question navigation" : "Navigasi soal"}
      >
        {quiz.questions.map((_, i) => (
          <button
            key={i}
            type="button"
            onClick={() => setIndex(i)}
            aria-current={i === index}
            className={`h-2.5 flex-1 rounded-full transition ${i === index ? "bg-[#FF8FB8]" : answers[i] != null ? "bg-[#7EE0B0]" : "bg-[#E9E2F2] dark:bg-[#3A3150]"}`}
          />
        ))}
      </div>

      <Card>
        <p className="text-sm font-bold opacity-60">
          {demo ? "Question" : "Soal"} {index + 1} {demo ? "of" : "dari"}{" "}
          {total}
        </p>
        <p className="mt-1 text-sm font-semibold opacity-70">
          {quiz.book_type === "closed_book"
            ? demo
              ? "No notes. Do your best using what you know."
              : "Tanpa catatan. Jawab dengan kemampuanmu sendiri."
            : demo
              ? "You may use your notes. Focus on understanding the material."
              : "Boleh buka catatan. Fokus memahami materinya."}
        </p>
        <div className="mt-2 text-xl font-bold leading-snug">
          <Latex>{q.question}</Latex>
        </div>

        <div className="mt-5 flex flex-col gap-3">
          {q.options.map((opt, i) => {
            const selected = answers[index] === opt;
            return (
              <button
                key={i}
                type="button"
                onClick={() =>
                  setAnswers((prev) => ({ ...prev, [index]: opt }))
                }
                aria-pressed={selected}
                className={`flex items-center gap-3 rounded-2xl border-2 px-4 py-3 text-left font-semibold transition ${selected ? "border-[#FF8FB8] bg-[#FFE0EA] dark:bg-[#3A1F2A]" : "border-[#EFE8F7] bg-white hover:border-[#FF8FB8] dark:border-[#3A3150] dark:bg-[#1B1728]"}`}
              >
                <span
                  className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-xl text-sm font-black ${selected ? "bg-[#FF8FB8]" : "bg-[#F3EEFA] dark:bg-[#2A2445]"}`}
                >
                  {String.fromCharCode(65 + i)}
                </span>
                <span className="flex-1">
                  <Latex>{opt}</Latex>
                </span>
              </button>
            );
          })}
        </div>
      </Card>

      <div className="mt-5 flex gap-3">
        <PuffyButton
          variant="ghost"
          className="w-auto flex-1"
          disabled={index === 0}
          onClick={() => setIndex(index - 1)}
        >
          {demo ? "Previous" : "Kembali"}
        </PuffyButton>
        {index < total - 1 ? (
          <PuffyButton className="flex-1" onClick={() => setIndex(index + 1)}>
            {demo ? "Next" : "Lanjut"}
          </PuffyButton>
        ) : (
          <PuffyButton
            variant="mint"
            className="flex-1"
            disabled={submitting}
            onClick={submit}
          >
            {submitting
              ? demo
                ? "Submitting..."
                : "Mengumpulkan..."
              : demo
                ? `Submit (${answeredCount}/${total})`
                : `Kumpulkan (${answeredCount}/${total})`}
          </PuffyButton>
        )}
      </div>
    </StudentShell>
  );
}
