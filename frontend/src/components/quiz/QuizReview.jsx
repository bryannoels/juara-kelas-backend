import Latex from "react-latex-next";
import { Shell } from "../ui";

export default function QuizReview({ quiz }) {
  const answers = quiz.answers ?? [];
  const total = quiz.total ?? quiz.questions.length;
  const score =
    quiz.score ??
    (answers.length ? quiz.questions.filter((q, i) => answers[i] === q.correct_answer).length : null);

  return (
    <Shell maxWidth="max-w-2xl">
      <header className="mb-8 flex items-stretch border-2 border-ink">
        <div className="flex-1 bg-forest px-5 py-4 text-cream">
          <h1 className="text-4xl font-black leading-none tracking-tighter sm:text-5xl">Streak aman</h1>
          <p className="mt-2 font-bold">Kuis {quiz.subject} selesai. Cek pembahasannya.</p>
        </div>
        {score != null && (
          <div className="flex items-center border-l-2 border-ink bg-cream px-5">
            <span className="text-5xl font-black tabular-nums sm:text-6xl">
              {score}/{total}
            </span>
          </div>
        )}
      </header>

      <div className="flex flex-col gap-6">
        {quiz.questions.map((q, idx) => {
          const picked = answers[idx];
          const answered = picked != null;
          const correct = picked === q.correct_answer;
          return (
            <article key={idx} className="border-2 border-ink bg-cream">
              {answered && (
                <div className={`border-b-2 border-ink px-5 py-2 text-lg font-black ${correct ? "bg-forest text-cream" : "bg-tomato text-cream"}`}>
                  {correct ? "Benar" : "Salah"}
                </div>
              )}
              <div className="flex flex-col gap-4 p-5">
                <div className="text-xl font-bold leading-snug">
                  <Latex>{q.question}</Latex>
                </div>
                {answered && !correct && (
                  <p className="font-bold">
                    Jawabanmu: <span className="line-through"><Latex>{picked}</Latex></span>
                  </p>
                )}
                <p className="font-bold">
                  Kunci: <Latex>{q.correct_answer}</Latex>
                </p>
                <div className="border-l-8 border-mustard bg-mustard/15 p-4 font-medium leading-relaxed">
                  <Latex>{q.explanation}</Latex>
                </div>
              </div>
            </article>
          );
        })}
      </div>
    </Shell>
  );
}
