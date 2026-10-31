import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import "katex/dist/katex.min.css";
import Latex from "react-latex-next";

export default function Quiz() {
  const navigate = useNavigate();
  const [quiz, setQuiz] = useState(null);
  const [loading, setLoading] = useState(true);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedAnswers, setSelectedAnswers] = useState({});
  const [isSubmitted, setIsSubmitted] = useState(false);

  useEffect(() => {
    const studentId = localStorage.getItem("student_id");
    if (!studentId) return navigate("/login");

    fetch(`http://127.0.0.1:8000/daily-quiz/${studentId}`)
      .then((res) => res.json())
      .then((data) => {
        if (data.status === "success") setQuiz(data.quiz);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, [navigate]);

  const handleSelect = (option) => {
    setSelectedAnswers((prev) => ({ ...prev, [currentIndex]: option }));
  };

  const handleSubmit = () => {
    fetch(`http://127.0.0.1:8000/submit-quiz/${quiz.id}`, {
      method: "POST",
    }).then(() => setIsSubmitted(true));
  };

  if (loading)
    return <div className="text-center mt-20 font-bold">Memuat Kuis... 🚀</div>;
  if (!quiz)
    return (
      <div className="text-center mt-20 font-bold">
        Tidak ada kuis hari ini! Santai dulu. 🏖️
      </div>
    );
  if (quiz.is_completed || isSubmitted)
    return (
      <div className="min-h-screen bg-slate-50 py-10 px-4 font-sans text-slate-800">
        <div className="max-w-2xl mx-auto bg-white rounded-3xl shadow-sm border border-slate-100 p-8">
          <div className="text-center mb-10">
            <h1 className="text-4xl font-black text-indigo-600 mb-4">
              Streak Aman! 🔥
            </h1>
            <p className="text-lg text-slate-600">
              Kuis {quiz.subject} hari ini beres. Ini pembahasannya biar makin
              paham:
            </p>
          </div>

          <div className="space-y-8">
            {quiz.questions.map((q, idx) => {
              const userAnswer = selectedAnswers[idx];
              const isCorrect = userAnswer === q.correct_answer;

              return (
                <div
                  key={idx}
                  className="p-6 bg-slate-50 rounded-2xl border border-slate-200"
                >
                  <div className="flex items-start justify-between mb-4">
                    <h3 className="font-bold text-lg leading-relaxed flex-1">
                      <Latex>{q.question}</Latex>
                    </h3>
                    {userAnswer && (
                      <span
                        className={`ml-4 px-3 py-1 rounded-full text-sm font-bold shrink-0 ${isCorrect ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"}`}
                      >
                        {isCorrect ? "Benar!" : "Salah"}
                      </span>
                    )}
                  </div>

                  <div className="mb-4 space-y-2">
                    {userAnswer && !isCorrect && (
                      <div>
                        <span className="text-sm font-bold text-slate-500 block">
                          Jawabanmu:
                        </span>
                        <span className="text-red-600 line-through">
                          <Latex>{userAnswer}</Latex>
                        </span>
                      </div>
                    )}
                    <div>
                      <span className="text-sm font-bold text-slate-500 block">
                        Kunci Jawaban:
                      </span>
                      <span className="font-medium text-green-700">
                        <Latex>{q.correct_answer}</Latex>
                      </span>
                    </div>
                  </div>

                  <div className="bg-indigo-50 p-4 rounded-xl border border-indigo-100 mt-4">
                    <span className="text-indigo-800 font-bold text-sm block mb-2">
                      ✨ Pembahasan Step-by-Step:
                    </span>
                    <div className="text-indigo-900 leading-relaxed">
                      <Latex>{q.explanation}</Latex>
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    );

  const question = quiz.questions[currentIndex];

  return (
    <div className="min-h-screen bg-slate-50 py-10 px-4 font-sans text-slate-800">
      <div className="max-w-xl mx-auto bg-white rounded-3xl shadow-sm border border-slate-100 p-8">
        {/* Header */}
        <div className="flex justify-between items-center mb-8">
          <span className="bg-indigo-100 text-indigo-700 px-4 py-1 rounded-full text-sm font-bold tracking-wide">
            {quiz.subject.toUpperCase()}
          </span>
          <span className="text-slate-400 font-medium">
            {currentIndex + 1} / {quiz.questions.length}
          </span>
        </div>

        {/* Question (KaTeX Enabled) */}
        <div className="text-xl font-semibold mb-6 leading-relaxed">
          <Latex>{question.question}</Latex>
        </div>

        {/* Options */}
        <div className="space-y-3 mb-8">
          {question.options.map((opt, idx) => (
            <button
              key={idx}
              onClick={() => handleSelect(opt)}
              className={`w-full text-left p-4 rounded-xl border-2 transition-all duration-200 ${
                selectedAnswers[currentIndex] === opt
                  ? "border-indigo-500 bg-indigo-50 text-indigo-700"
                  : "border-slate-100 hover:border-indigo-200"
              }`}
            >
              <Latex>{opt}</Latex>
            </button>
          ))}
        </div>

        {/* Navigation */}
        <div className="flex justify-end">
          {currentIndex < quiz.questions.length - 1 ? (
            <button
              onClick={() => setCurrentIndex((prev) => prev + 1)}
              className="bg-slate-900 text-white px-6 py-3 rounded-xl font-bold hover:bg-slate-800 transition-colors"
            >
              Lanjut →
            </button>
          ) : (
            <button
              onClick={handleSubmit}
              disabled={
                Object.keys(selectedAnswers).length < quiz.questions.length
              }
              className="bg-indigo-600 disabled:bg-slate-300 text-white px-6 py-3 rounded-xl font-bold hover:bg-indigo-700 transition-colors"
            >
              Kumpul Kuis 🚀
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
