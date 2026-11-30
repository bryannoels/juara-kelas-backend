import { useEffect, useMemo, useState } from "react";
import { isDemoMode } from "../../lib/api";

export const TONE = {
  mint: "bg-[#D9F7E8] dark:bg-[#1C3A2E]",
  rose: "bg-[#FFE0EA] dark:bg-[#3A1F2A]",
  lavender: "bg-[#E7E0FF] dark:bg-[#2A2445]",
  butter: "bg-[#FFF3C4] dark:bg-[#3A3218]",
};

export function StudentShell({ children }) {
  const [dark, setDark] = useState(
    () => localStorage.getItem("jk_theme") === "dark",
  );

  useEffect(() => {
    document.documentElement.classList.toggle("dark", dark);
    localStorage.setItem("jk_theme", dark ? "dark" : "light");
  }, [dark]);

  return (
    <div className="min-h-screen bg-[#FFF7F9] font-soft text-[#2B2140] dark:bg-[#15121D] dark:text-[#F3EEFF]">
      <div className="mx-auto w-full max-w-md px-4 py-6">
        <div className="mb-4 flex justify-end">
          <button
            type="button"
            onClick={() => setDark((d) => !d)}
            className="rounded-full bg-white px-4 py-2 text-sm font-bold shadow-sm dark:bg-[#26213A]"
          >
            {dark
              ? isDemoMode()
                ? "☀️ Light mode"
                : "☀️ Terang"
              : isDemoMode()
                ? "🌙 Dark mode"
                : "🌙 Gelap"}
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

export function Card({ tone, className = "", children }) {
  const bg = tone ? TONE[tone] : "bg-white dark:bg-[#211C30]";
  return (
    <div className={`rounded-3xl p-5 shadow-sm ${bg} ${className}`}>
      {children}
    </div>
  );
}

export function PuffyButton({ variant = "pink", className = "", ...props }) {
  const colors = {
    pink: "bg-[#FF8FB8] shadow-[0_5px_0_0_#E06A9A] active:shadow-[0_1px_0_0_#E06A9A]",
    mint: "bg-[#7EE0B0] shadow-[0_5px_0_0_#4FBF8C] active:shadow-[0_1px_0_0_#4FBF8C]",
    ghost:
      "bg-white text-[#2B2140] shadow-[0_5px_0_0_#D8D0E8] active:shadow-[0_1px_0_0_#D8D0E8] dark:bg-[#26213A] dark:text-[#F3EEFF]",
  };
  return (
    <button
      className={`w-full rounded-2xl px-5 py-3.5 font-extrabold text-[#2B2140] transition active:translate-y-1 disabled:opacity-50 ${colors[variant]} ${className}`}
      {...props}
    />
  );
}

export function Flame({ count }) {
  return (
    <div className="flex items-center gap-3">
      <span className="animate-flame text-5xl" aria-hidden="true">
        🔥
      </span>
      <div>
        <p className="text-3xl font-black leading-none">{count}</p>
        <p className="text-sm font-semibold opacity-70">
          {isDemoMode() ? "day streak" : "hari streak"}
        </p>
      </div>
    </div>
  );
}

export function Confetti({ count = 40 }) {
  const pieces = useMemo(
    () =>
      Array.from({ length: count }, (_, i) => ({
        id: i,
        left: Math.random() * 100,
        delay: Math.random() * 0.6,
        color: ["#FF8FB8", "#7EE0B0", "#C4B5FD", "#FFD66B"][i % 4],
      })),
    [count],
  );
  return (
    <>
      {pieces.map((p) => (
        <span
          key={p.id}
          className="confetti-piece"
          style={{
            left: `${p.left}%`,
            background: p.color,
            animationDelay: `${p.delay}s`,
          }}
        />
      ))}
    </>
  );
}

export function BookBadge({ type }) {
  if (!type) return null;
  const closed = type === "closed_book";
  return (
    <span
      className={`rounded-full px-3 py-1 text-xs font-black ${closed ? "bg-[#FFE0EA] text-[#B4324F] dark:bg-[#3A1F2A]" : "bg-[#D9F7E8] text-[#1E6B4A] dark:bg-[#1C3A2E]"}`}
    >
      {closed
        ? isDemoMode()
          ? "📕 Closed book"
          : "📕 Buku tertutup"
        : isDemoMode()
          ? "📖 Open book"
          : "📖 Buku terbuka"}
    </span>
  );
}
