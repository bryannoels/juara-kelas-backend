import Latex from "react-latex-next";
import { Badge, Button, Notice, Panel, Shell } from "../ui";

export default function QuizRunner({ quiz, index, answers, onSelect, onGo, onSubmit, submitting, error }) {
  const q = quiz.questions[index];
  const total = quiz.questions.length;
  const isLast = index === total - 1;
  const allAnswered = quiz.questions.every((_, i) => answers[i] != null);

  return (
    <Shell maxWidth="max-w-2xl">
      <header className="mb-6 flex items-end justify-between gap-4 border-b-2 border-ink pb-4">
        <h1 className="text-4xl font-black leading-none tracking-tighter sm:text-6xl">{quiz.subject}</h1>
        {quiz.mode === "cram" && <Badge tone="tomato">Mode ujian</Badge>}
      </header>

      {quiz.topics?.length > 0 && <p className="mb-4 font-bold">Fokus: {quiz.topics.join(", ")}</p>}

      <div className="mb-6 flex gap-1.5" role="group" aria-label="Navigasi soal">
        {quiz.questions.map((_, i) => (
          <button
            key={i}
            type="button"
            onClick={() => onGo(i)}
            aria-label={`Soal ${i + 1}${answers[i] != null ? ", sudah dijawab" : ""}`}
            aria-current={i === index}
            className={`h-4 flex-1 border-2 border-ink focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-ink ${
              i === index ? "bg-ink" : answers[i] != null ? "bg-mustard" : "bg-cream"
            }`}
          />
        ))}
      </div>

      <Panel title={`Soal ${index + 1} dari ${total}`}>
        <div className="mb-6 text-2xl font-bold leading-snug">
          <Latex>{q.question}</Latex>
        </div>

        <div className="flex flex-col gap-3">
          {q.options.map((opt, i) => {
            const selected = answers[index] === opt;
            return (
              <button
                key={i}
                type="button"
                onClick={() => onSelect(opt)}
                aria-pressed={selected}
                className={`flex w-full items-stretch border-2 border-ink text-left transition-colors focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-ink ${
                  selected ? "bg-mustard" : "bg-cream hover:bg-ink/5"
                }`}
              >
                <span
                  className={`flex w-12 shrink-0 items-center justify-center border-r-2 border-ink text-xl font-black ${
                    selected ? "bg-ink text-mustard" : ""
                  }`}
                >
                  {String.fromCharCode(65 + i)}
                </span>
                <span className="flex-1 p-4 text-lg font-bold">
                  <Latex>{opt}</Latex>
                </span>
              </button>
            );
          })}
        </div>
      </Panel>

      <div className="mt-6 flex flex-col gap-4">
        {error && <Notice tone="err">{error}</Notice>}
        <div className="flex justify-between gap-3">
          <Button variant="plain" onClick={() => onGo(index - 1)} disabled={index === 0}>
            Kembali
          </Button>
          {isLast ? (
            <Button variant="mustard" onClick={onSubmit} disabled={!allAnswered || submitting}>
              {submitting ? "Mengumpulkan…" : "Kumpulkan"}
            </Button>
          ) : (
            <Button onClick={() => onGo(index + 1)}>Lanjut</Button>
          )}
        </div>
      </div>
    </Shell>
  );
}
