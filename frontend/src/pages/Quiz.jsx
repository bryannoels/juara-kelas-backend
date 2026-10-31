import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import "katex/dist/katex.min.css";
import QuizReview from "../components/quiz/QuizReview";
import QuizRunner from "../components/quiz/QuizRunner";
import { StatusCard } from "../components/ui";
import { api } from "../lib/api";

export default function Quiz() {
  const navigate = useNavigate();
  const [quiz, setQuiz] = useState(null);
  const [status, setStatus] = useState("loading"); // loading | ready | empty | error
  const [index, setIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");

  useEffect(() => {
    const studentId = localStorage.getItem("student_id");
    if (!studentId) {
      navigate("/login");
      return;
    }
    api
      .dailyQuiz(studentId)
      .then((data) => {
        setQuiz(data.quiz);
        setStatus("ready");
      })
      .catch((e) => setStatus(e.status === 404 ? "empty" : "error"));
  }, [navigate]);

  const handleSubmit = async () => {
    setSubmitting(true);
    setSubmitError("");
    try {
      const res = await api.submitQuiz(quiz.id, quiz.questions.map((_, i) => answers[i] ?? null));
      setQuiz((q) => ({ ...q, is_completed: true, answers: res.answers, score: res.score, total: res.total }));
    } catch (e) {
      setSubmitError(e.message || "Gagal mengumpulkan kuis");
    } finally {
      setSubmitting(false);
    }
  };

  if (status === "loading") return <StatusCard tone="mustard" title="Memuat kuis…" />;
  if (status === "empty")
    return <StatusCard title="Tidak ada kuis hari ini">Istirahat dulu.</StatusCard>;
  if (status === "error")
    return <StatusCard tone="tomato" title="Kuis tidak termuat">Coba muat ulang halaman.</StatusCard>;

  if (quiz.is_completed) return <QuizReview quiz={quiz} />;

  return (
    <QuizRunner
      quiz={quiz}
      index={index}
      answers={answers}
      onSelect={(opt) => setAnswers((prev) => ({ ...prev, [index]: opt }))}
      onGo={setIndex}
      onSubmit={handleSubmit}
      submitting={submitting}
      error={submitError}
    />
  );
}
