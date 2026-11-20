import { useMemo, useState } from "react";
import { Card } from "./ui";

const DAYS = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"];
const pad = (n) => String(n).padStart(2, "0");

const STYLE = {
  selesai: "bg-[#7EE0B0] text-[#1E6B4A] dark:bg-[#1C3A2E] dark:text-[#7EE0B0]",
  terlewat: "bg-[#FFE0EA] text-[#B4324F] dark:bg-[#3A1F2A] dark:text-[#FFB3C9]",
  ujian: "bg-[#FFF3C4] text-[#7A5A00] dark:bg-[#3A3218] dark:text-[#FFD66B]",
};

export default function CalendarView({ data, todayKey, onSelect }) {
  const [offset, setOffset] = useState(0);

  const { label, cells } = useMemo(() => {
    const now = new Date();
    const first = new Date(now.getFullYear(), now.getMonth() + offset, 1);
    const total = new Date(
      first.getFullYear(),
      first.getMonth() + 1,
      0,
    ).getDate();
    const lead = (first.getDay() + 6) % 7;
    const out = Array(lead).fill(null);
    for (let d = 1; d <= total; d++) {
      const key = `${first.getFullYear()}-${pad(first.getMonth() + 1)}-${pad(d)}`;
      const day = data.days[key];
      const exam = data.exams.find((e) => e.date === key);
      let kind = null;
      if (exam) kind = "ujian";
      else if (day) kind = day.status;
      out.push({
        d,
        key,
        kind,
        label: exam ? exam.subject : (day?.subjects?.join(" + ") ?? ""),
      });
    }
    while (out.length % 7) out.push(null);
    return {
      label: first.toLocaleDateString("id-ID", {
        month: "long",
        year: "numeric",
      }),
      cells: out,
    };
  }, [offset, data]);

  return (
    <Card>
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-xl font-black capitalize">{label}</h2>
        <div className="flex gap-2">
          <button
            type="button"
            className="rounded-full bg-white px-3 py-1 font-black dark:bg-[#26213A]"
            onClick={() => setOffset((o) => o - 1)}
          >
            ‹
          </button>
          <button
            type="button"
            className="rounded-full bg-white px-3 py-1 font-black dark:bg-[#26213A]"
            onClick={() => setOffset(0)}
          >
            Hari ini
          </button>
          <button
            type="button"
            className="rounded-full bg-white px-3 py-1 font-black dark:bg-[#26213A]"
            onClick={() => setOffset((o) => o + 1)}
          >
            ›
          </button>
        </div>
      </div>
      <div className="grid grid-cols-7 gap-1 text-center text-xs font-bold opacity-60">
        {DAYS.map((n) => (
          <div key={n}>{n}</div>
        ))}
      </div>
      <div className="mt-1 grid grid-cols-7 gap-1">
        {cells.map((c, i) =>
          !c ? (
            <div key={`b${i}`} />
          ) : (
            <button
              key={c.key}
              type="button"
              disabled={!c.kind}
              onClick={() =>
                c.kind === "selesai" || c.kind === "terlewat"
                  ? onSelect(c.key)
                  : null
              }
              className={`flex min-h-[52px] flex-col items-center justify-start rounded-2xl p-1 text-xs font-bold ${
                c.kind ? STYLE[c.kind] : "bg-white dark:bg-[#211C30]"
              } ${c.key === todayKey ? "ring-2 ring-[#FF8FB8]" : ""}`}
            >
              <span className="text-sm font-black">{c.d}</span>
              {c.label && (
                <span className="line-clamp-2 break-words text-[10px] leading-tight">
                  {c.label}
                </span>
              )}
            </button>
          ),
        )}
      </div>
      <p className="mt-3 text-xs font-semibold opacity-70">
        Hijau: selesai · Merah muda: terlewat · Kuning: ujian
      </p>
    </Card>
  );
}
