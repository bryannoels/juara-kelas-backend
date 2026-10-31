import { useMemo, useState } from "react";
import { getDayState } from "../../lib/calendar";
import { formatLong, pad } from "../../lib/dates";

const DAY_NAMES = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"];

const CELL = {
  empty: "bg-cream text-ink",
  done: "bg-forest text-cream",
  missed: "bg-tomato text-cream",
  exam: "bg-mustard text-ink",
  plan: "bg-cream text-ink",
  cram: "bg-cream text-ink",
  rest: "bg-cream text-ink/50",
};
const DASH = { plan: "border-ink/40", cram: "border-tomato" };

const STATE_NAME = {
  done: "selesai",
  missed: "terlewat",
  exam: "ujian",
  plan: "rencana AI",
  cram: "mode cram",
  rest: "istirahat",
  empty: "kosong",
};

const FOCUS = "focus-visible:outline-4 focus-visible:-outline-offset-4 focus-visible:outline-ink";

function Legend() {
  const items = [
    ["bg-forest", "Selesai"],
    ["bg-tomato", "Terlewat"],
    ["bg-mustard", "Ujian"],
    ["bg-cream border-dashed border-ink/40", "Rencana AI"],
    ["bg-cream border-dashed border-tomato", "Mode Cram"],
  ];
  return (
    <ul className="flex flex-wrap items-center gap-x-5 gap-y-2 text-sm font-bold">
      {items.map(([style, label]) => (
        <li key={label} className="flex items-center gap-2">
          <span className={`h-4 w-4 border-2 border-ink ${style}`} />
          {label}
        </li>
      ))}
    </ul>
  );
}

export default function PlanCalendar({ todayKey, data, selectedKey, onSelect }) {
  const [monthOffset, setMonthOffset] = useState(0);

  const { monthLabel, cells } = useMemo(() => {
    const now = new Date();
    const target = new Date(now.getFullYear(), now.getMonth() + monthOffset, 1);
    const y = target.getFullYear();
    const m = target.getMonth();
    const total = new Date(y, m + 1, 0).getDate();
    const lead = (target.getDay() + 6) % 7; // Monday = 0

    const out = Array(lead).fill(null);
    for (let d = 1; d <= total; d++) {
      const key = `${y}-${pad(m + 1)}-${pad(d)}`;
      out.push({ d, key, ...getDayState(key, todayKey, data) });
    }
    while (out.length % 7 !== 0) out.push(null);

    return {
      monthLabel: target.toLocaleDateString("id-ID", { month: "long", year: "numeric" }),
      cells: out,
    };
  }, [monthOffset, todayKey, data]);

  const navBtn =
    "px-3 py-1.5 text-xl font-black hover:bg-ink hover:text-cream " + FOCUS;

  return (
    <section className="border-2 border-ink">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b-2 border-ink px-5 py-3">
        <h2 aria-live="polite" className="text-3xl font-black capitalize leading-none tracking-tight sm:text-4xl">
          {monthLabel}
        </h2>
        <div className="flex items-stretch border-2 border-ink">
          <button type="button" aria-label="Bulan sebelumnya" onClick={() => setMonthOffset((o) => o - 1)} className={`border-r-2 border-ink ${navBtn}`}>
            ‹
          </button>
          <button
            type="button"
            onClick={() => setMonthOffset(0)}
            disabled={monthOffset === 0}
            className={`border-r-2 border-ink bg-mustard px-3 py-1.5 text-sm font-black hover:bg-ink hover:text-mustard disabled:bg-cream disabled:text-ink/30 disabled:hover:bg-cream disabled:hover:text-ink/30 ${FOCUS}`}
          >
            Hari ini
          </button>
          <button type="button" aria-label="Bulan berikutnya" onClick={() => setMonthOffset((o) => o + 1)} className={navBtn}>
            ›
          </button>
        </div>
      </div>
      <div className="border-b-2 border-ink px-5 py-3">
        <Legend />
      </div>

      <div className="p-3 sm:p-5">
        <div className="border-2 border-ink bg-ink">
          <div className="grid grid-cols-7 gap-[2px]">
            {DAY_NAMES.map((n) => (
              <div key={n} className="bg-ink py-2 text-center text-xs font-black text-cream sm:text-sm">
                {n}
              </div>
            ))}
          </div>

          {/* the 2px gap over the ink backdrop draws the grid lines */}
          <div className="grid grid-cols-7 gap-[2px]">
            {cells.map((c, i) => {
              if (!c) return <div key={`blank-${i}`} className="min-h-[64px] bg-cream sm:min-h-[104px]" />;
              const isToday = c.key === todayKey;
              const selected = c.key === selectedKey;
              const score = c.quiz?.score != null && c.quiz?.total ? `${c.quiz.score}/${c.quiz.total}` : "";
              return (
                <button
                  key={c.key}
                  type="button"
                  onClick={() => onSelect(c.key)}
                  aria-pressed={selected}
                  aria-label={`${formatLong(c.key)}: ${STATE_NAME[c.state]}${c.label ? `, ${c.label}` : ""}`}
                  className={`relative flex min-h-[64px] flex-col justify-between p-1.5 text-left sm:min-h-[104px] sm:p-2.5 ${CELL[c.state]} ${FOCUS}`}
                >
                  {DASH[c.state] && (
                    <span aria-hidden="true" className={`pointer-events-none absolute inset-1.5 border-2 border-dashed ${DASH[c.state]}`} />
                  )}
                  {(isToday || selected) && (
                    <span
                      aria-hidden="true"
                      className={`pointer-events-none absolute inset-0 border-ink ${isToday ? "border-[5px]" : "border-[3px]"}`}
                    />
                  )}
                  <span
                    className={`relative text-lg font-black leading-none tabular-nums sm:text-3xl ${
                      isToday ? "underline decoration-[4px] underline-offset-4" : ""
                    }`}
                  >
                    {c.d}
                  </span>
                  <span className="relative flex flex-col text-[10px] font-black leading-tight sm:text-xs">
                    {c.label && <span className="line-clamp-2 break-words">{c.label}</span>}
                    {score && <span className="tabular-nums">{score}</span>}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </section>
  );
}
