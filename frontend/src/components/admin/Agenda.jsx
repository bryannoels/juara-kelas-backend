import { useMemo } from "react";
import { countdownLabel, daysBetween, formatLong } from "../../lib/dates";
import { Panel } from "../ui";

function EmptyCalendarIcon() {
  return (
    <svg viewBox="0 0 64 64" className="h-14 w-14 shrink-0" fill="none" stroke="#000" strokeWidth="3" aria-hidden="true">
      <rect x="6" y="12" width="52" height="46" />
      <line x1="6" y1="26" x2="58" y2="26" />
      <line x1="20" y1="4" x2="20" y2="18" />
      <line x1="44" y1="4" x2="44" y2="18" />
      <rect x="14" y="34" width="10" height="8" fill="#E3A918" />
    </svg>
  );
}

export default function Agenda({ exams, todayKey, loading }) {
  const agenda = useMemo(
    () =>
      exams
        .map((x) => ({ ...x, diff: daysBetween(todayKey, x.key) }))
        .filter((x) => x.diff >= 0 && x.diff <= 3),
    [exams, todayKey]
  );

  return (
    <Panel title="Agenda 3 Hari">
      {loading ? (
        <p className="font-bold">Memuat…</p>
      ) : agenda.length === 0 ? (
        <div className="flex items-center gap-4">
          <EmptyCalendarIcon />
          <p className="text-lg font-bold leading-tight">Tidak ada ujian dalam 3 hari.</p>
        </div>
      ) : (
        <ul className="flex flex-col gap-3">
          {agenda.map((x) => (
            <li key={`${x.key}-${x.subject}`} className="flex items-stretch border-2 border-ink">
              <span className="w-3 shrink-0 border-r-2 border-ink bg-tomato" />
              <div className="flex flex-1 items-center justify-between gap-3 px-4 py-3">
                <div>
                  <p className="text-lg font-black leading-tight">{x.subject}</p>
                  <p className="text-sm font-medium capitalize">{formatLong(x.key)}</p>
                </div>
                <span className="shrink-0 bg-tomato px-2 py-1 text-sm font-black text-cream">
                  {countdownLabel(x.diff)}
                </span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}
