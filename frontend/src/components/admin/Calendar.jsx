import { useMemo, useState } from "react";
import { formatLong, pad } from "../../lib/dates";

const DAY_NAMES = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"];

const CELL = {
  done: "bg-forest text-cream",
  missed: "bg-tomato text-cream",
  exam: "bg-mustard text-ink",
  locked: "bg-ink text-cream",
  cram: "bg-cream text-tomato",
  plan: "bg-cream text-ink",
  rest: "bg-cream text-ink/40",
  empty: "bg-cream text-ink",
};

const LABEL = {
  done: "selesai",
  missed: "terlewat",
  exam: "ujian",
  locked: "terkunci",
  cram: "mode cram",
  plan: "rencana AI",
  rest: "istirahat",
  empty: "kosong",
};

const subjectsText = (list) => (list && list.length ? list.join(" + ") : "");

function classify(key, todayKey, idx) {
  const quiz = idx.quizByDay[key];
  const exam = idx.examByDay[key];
  const entry = idx.planByDay[key];
  const past = key < todayKey;

  if (quiz?.is_completed)
    return { state: "done", label: subjectsText(quiz.subjects) };
  if (quiz && past)
    return { state: "missed", label: subjectsText(quiz.subjects) };
  if (exam && !past) return { state: "exam", label: exam };
  if (entry && !past) {
    if (entry.needs_quiz === false)
      return { state: "rest", label: "Istirahat" };
    if (entry.is_preview_locked || quiz?.is_locked)
      return { state: "locked", label: subjectsText(entry.subjects) };
    if (entry.mode === "cram")
      return { state: "cram", label: subjectsText(entry.subjects) };
    return { state: "plan", label: subjectsText(entry.subjects) };
  }
  return { state: "empty", label: "" };
}

export default function Calendar({ data, todayKey }) {
  const [monthOffset, setMonthOffset] = useState(0);
  const [selectedKey, setSelectedKey] = useState(todayKey);

  const idx = useMemo(() => {
    const quizByDay = {};
    data.quizzes.forEach((q) => (quizByDay[q.date] = q));
    const examByDay = {};
    data.exams.forEach(
      (e) =>
        (examByDay[e.date] = examByDay[e.date]
          ? `${examByDay[e.date]}, ${e.subject}`
          : e.subject),
    );
    return { quizByDay, examByDay, planByDay: data.plan?.days ?? {} };
  }, [data]);

  const { monthLabel, cells } = useMemo(() => {
    const now = new Date();
    const target = new Date(now.getFullYear(), now.getMonth() + monthOffset, 1);
    const y = target.getFullYear();
    const m = target.getMonth();
    const total = new Date(y, m + 1, 0).getDate();
    const lead = (target.getDay() + 6) % 7;

    const out = Array(lead).fill(null);
    for (let d = 1; d <= total; d++) {
      const key = `${y}-${pad(m + 1)}-${pad(d)}`;
      out.push({ d, key, ...classify(key, todayKey, idx) });
    }
    while (out.length % 7 !== 0) out.push(null);
    return {
      monthLabel: target.toLocaleDateString("id-ID", {
        month: "long",
        year: "numeric",
      }),
      cells: out,
    };
  }, [monthOffset, todayKey, idx]);

  const selected = cells.find((c) => c && c.key === selectedKey) ?? null;
  const selectedPlan = idx.planByDay[selectedKey];
  const selectedQuiz = idx.quizByDay[selectedKey];

  return (
    <section className="border-2 border-ink">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b-2 border-ink px-5 py-3">
        <h2 className="text-3xl font-black capitalize leading-none tracking-tight sm:text-4xl">
          {monthLabel}
        </h2>
        <div className="flex items-stretch border-2 border-ink">
          <button
            type="button"
            onClick={() => setMonthOffset((o) => o - 1)}
            className="border-r-2 border-ink px-3 py-1.5 text-xl font-black hover:bg-ink hover:text-cream"
          >
            ‹
          </button>
          <button
            type="button"
            onClick={() => setMonthOffset(0)}
            disabled={monthOffset === 0}
            className="border-r-2 border-ink bg-mustard px-3 py-1.5 text-sm font-black hover:bg-ink hover:text-mustard disabled:bg-cream disabled:text-ink/30"
          >
            Hari ini
          </button>
          <button
            type="button"
            onClick={() => setMonthOffset((o) => o + 1)}
            className="px-3 py-1.5 text-xl font-black hover:bg-ink hover:text-cream"
          >
            ›
          </button>
        </div>
      </div>

      <div className="grid grid-cols-7 gap-[2px] border-b-2 border-ink bg-ink">
        {DAY_NAMES.map((n) => (
          <div
            key={n}
            className="bg-ink py-2 text-center text-xs font-black text-cream sm:text-sm"
          >
            {n}
          </div>
        ))}
      </div>

      <div className="grid grid-cols-7 gap-[2px] bg-ink p-[2px]">
        {cells.map((c, i) =>
          !c ? (
            <div
              key={`b-${i}`}
              className="min-h-[64px] bg-cream sm:min-h-[96px]"
            />
          ) : (
            <button
              key={c.key}
              type="button"
              onClick={() => setSelectedKey(c.key)}
              aria-pressed={c.key === selectedKey}
              aria-label={`${formatLong(c.key)}: ${LABEL[c.state]}${c.label ? `, ${c.label}` : ""}`}
              className={`relative flex min-h-[64px] flex-col justify-between p-1.5 text-left sm:min-h-[96px] sm:p-2.5 ${CELL[c.state]} focus-visible:outline-4 focus-visible:-outline-offset-4 focus-visible:outline-ink`}
            >
              {c.state === "plan" && (
                <span
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-1.5 border-2 border-dashed border-ink/40"
                />
              )}
              {c.state === "cram" && (
                <span
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-1.5 border-2 border-dashed border-tomato"
                />
              )}
              {c.key === todayKey && (
                <span
                  aria-hidden="true"
                  className="pointer-events-none absolute inset-0 border-[5px] border-ink"
                />
              )}
              <span
                className={`relative text-lg font-black leading-none tabular-nums sm:text-2xl ${c.key === todayKey ? "underline decoration-[4px] underline-offset-4" : ""}`}
              >
                {c.d}
              </span>
              {c.label && (
                <span className="relative line-clamp-2 break-words text-[10px] font-black leading-tight sm:text-xs">
                  {c.label}
                </span>
              )}
            </button>
          ),
        )}
      </div>

      <div className="flex flex-wrap items-center gap-x-5 gap-y-2 border-t-2 border-ink px-5 py-3 text-xs font-bold">
        {[
          ["bg-forest", "Selesai"],
          ["bg-tomato", "Terlewat"],
          ["bg-mustard", "Ujian"],
          ["bg-ink", "Terkunci"],
          ["bg-cream border-dashed", "Rencana AI"],
        ].map(([c, l]) => (
          <span key={l} className="flex items-center gap-2">
            <span className={`h-3.5 w-3.5 border-2 border-ink ${c}`} />
            {l}
          </span>
        ))}
      </div>

      <div className="border-t-2 border-ink p-5">
        {selected ? (
          <dl className="grid gap-2 text-sm">
            <p className="text-lg font-black capitalize">
              {formatLong(selectedKey)}
            </p>
            {idx.examByDay[selectedKey] && (
              <p>
                <b>Ujian:</b> {idx.examByDay[selectedKey]}
              </p>
            )}
            {selectedQuiz && (
              <p>
                <b>Kuis:</b> {subjectsText(selectedQuiz.subjects)}
                {selectedQuiz.is_completed &&
                  ` · ${selectedQuiz.score}/${selectedQuiz.total}`}
              </p>
            )}
            {selectedPlan && (
              <>
                <p>
                  <b>Rencana:</b>{" "}
                  {selectedPlan.needs_quiz === false
                    ? "Tanpa kuis"
                    : subjectsText(selectedPlan.subjects)}
                </p>
                {selectedPlan.topics?.length > 0 && (
                  <p>
                    <b>Topik:</b> {selectedPlan.topics.join(", ")}
                  </p>
                )}
                {selectedPlan.rationale && (
                  <p className="opacity-80">
                    <b>Alasan AI:</b> {selectedPlan.rationale}
                  </p>
                )}
              </>
            )}
            {!selectedPlan && !selectedQuiz && !idx.examByDay[selectedKey] && (
              <p className="opacity-60">Belum ada rencana untuk hari ini.</p>
            )}
          </dl>
        ) : (
          <p className="opacity-60">Pilih tanggal untuk melihat detail.</p>
        )}
      </div>
    </section>
  );
}
