import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../lib/api";

const features = [
  {
    icon: "✦",
    title: "AI Study Coach",
    description:
      "Get personalized explanations and step-by-step solutions that make difficult concepts easier to understand.",
    color: "bg-violet-100 text-violet-700",
  },
  {
    icon: "✎",
    title: "Daily Quizzes",
    description:
      "Practice every day with short quizzes designed around your subjects and learning goals.",
    color: "bg-amber-100 text-amber-700",
  },
  {
    icon: "↗",
    title: "Track Your Progress",
    description:
      "Review your learning history, scores, streaks, and see how much you have improved.",
    color: "bg-emerald-100 text-emerald-700",
  },
];

export default function DemoPage() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function handleDemoLogin() {
    setLoading(true);
    setError("");

    try {
      await api.demoLogin();
      navigate("/", { replace: true });
    } catch (err) {
      setError(err.message || "Unable to open the demo. Please try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen overflow-hidden bg-[#FAFAF5] text-[#26352E]">
      <nav className="relative z-10 mx-auto flex max-w-7xl items-center justify-between px-6 py-6 lg:px-12">
        <a href="/demo" className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#D9F2E3] text-xl">
            🌱
          </div>
          <div>
            <p className="text-lg font-black tracking-tight">Juara Kelas</p>
            <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-[#84958A]">
              Your AI Study Coach
            </p>
          </div>
        </a>

        <span className="rounded-full border border-[#DCE9DF] bg-white px-4 py-2 text-xs font-bold text-[#668071]">
          ✦ Interactive Demo
        </span>
      </nav>

      <section className="relative mx-auto grid max-w-7xl items-center gap-12 px-6 pb-20 pt-12 lg:grid-cols-2 lg:px-12 lg:pb-28 lg:pt-20">
        <div className="pointer-events-none absolute -left-40 top-10 h-80 w-80 rounded-full bg-[#DDF3E5] opacity-60 blur-3xl" />
        <div className="pointer-events-none absolute right-0 top-0 h-72 w-72 rounded-full bg-[#F9EACD] opacity-50 blur-3xl" />

        <div className="relative z-10">
          <div className="mb-7 inline-flex items-center gap-2 rounded-full border border-[#D8E9DC] bg-white/80 px-4 py-2 text-xs font-bold text-[#648271] shadow-sm">
            <span className="h-2 w-2 rounded-full bg-[#67B58A]" />
            LEARN SMARTER, EVERY DAY
          </div>

          <h1 className="max-w-xl text-5xl font-black leading-[1.08] tracking-tight sm:text-6xl lg:text-7xl">
            Make learning{" "}
            <span className="relative inline-block text-[#68A982]">
              easier.
              <span className="absolute -bottom-1 left-0 h-2 w-full rounded-full bg-[#F3D99A] opacity-80" />
            </span>
            <br />
            Make progress.
          </h1>

          <p className="mt-7 max-w-lg text-base leading-8 text-[#78867D] sm:text-lg">
            Your personal learning companion. Understand lessons, practice every
            day, and grow with the help of AI.
          </p>

          <div className="mt-9 flex flex-col gap-3 sm:flex-row">
            <button
              onClick={handleDemoLogin}
              disabled={loading}
              className="rounded-2xl bg-[#315E47] px-8 py-4 text-sm font-extrabold text-white shadow-[0_8px_0_#244A36] transition hover:-translate-y-1 hover:shadow-[0_10px_0_#244A36] active:translate-y-1 active:shadow-none disabled:cursor-not-allowed disabled:opacity-60"
            >
              {loading ? "Preparing your demo..." : "Try the Free Demo →"}
            </button>
          </div>

          {error && (
            <p
              role="alert"
              className="mt-4 rounded-xl bg-red-50 p-3 text-sm text-red-600"
            >
              {error}
            </p>
          )}

          <div className="mt-8 flex flex-wrap items-center gap-x-6 gap-y-3 text-xs font-semibold text-[#87958C]">
            <span>✓ No registration required</span>
            <span>✓ Ready-to-use demo account</span>
            <span>✓ Start learning instantly</span>
          </div>
        </div>

        <div className="relative z-10 mx-auto w-full max-w-lg">
          <div className="absolute -right-5 -top-7 z-20 rotate-6 rounded-2xl bg-[#F8E8BC] px-5 py-3 shadow-lg sm:-right-8">
            <p className="text-xs font-bold text-[#80652C]">Keep learning!</p>
            <p className="text-lg font-black text-[#80652C]">✦ +1 day streak</p>
          </div>

          <div className="rounded-[2rem] border border-white bg-white p-5 shadow-[0_30px_80px_rgba(53,89,66,0.12)] sm:p-7">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-xs font-semibold text-[#9AA89F]">
                  YOUR LEARNING SPACE
                </p>
                <h2 className="mt-1 text-xl font-black">Good morning! ☀️</h2>
              </div>
              <div className="flex h-11 w-11 items-center justify-center rounded-full bg-[#E5F3E8] text-xl">
                🌷
              </div>
            </div>

            <div className="mt-7 rounded-2xl bg-[#EAF5EC] p-5">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-xs font-bold text-[#72927D]">
                    TODAY'S PROGRESS
                  </p>
                  <p className="mt-2 text-3xl font-black text-[#315E47]">4/5</p>
                  <p className="mt-1 text-xs text-[#72927D]">
                    Keep up the great work!
                  </p>
                </div>
                <div className="flex h-20 w-20 items-center justify-center rounded-full border-[7px] border-[#B5DCC0] text-2xl">
                  🌟
                </div>
              </div>
              <div className="mt-5 h-2 overflow-hidden rounded-full bg-white">
                <div className="h-full w-4/5 rounded-full bg-[#70AE83]" />
              </div>
            </div>

            <div className="mt-5 flex items-center justify-between">
              <p className="text-sm font-extrabold">Your study plan</p>
              <span className="text-xs font-bold text-[#77A889]">
                View all →
              </span>
            </div>

            <div className="mt-3 space-y-3">
              <div className="flex items-center gap-3 rounded-2xl border border-[#EEF1EC] p-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#FFF1D9] text-xl">
                  📐
                </div>
                <div className="flex-1">
                  <p className="text-sm font-bold">Mathematics</p>
                  <p className="text-xs text-[#9AA89F]">
                    Algebra · 5 questions
                  </p>
                </div>
                <span className="rounded-full bg-[#E6F3E8] px-3 py-1 text-[10px] font-bold text-[#538568]">
                  Ready
                </span>
              </div>

              <div className="flex items-center gap-3 rounded-2xl border border-[#EEF1EC] p-3">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-[#F0EAFE] text-xl">
                  📚
                </div>
                <div className="flex-1">
                  <p className="text-sm font-bold">English</p>
                  <p className="text-xs text-[#9AA89F]">
                    Reading · 5 questions
                  </p>
                </div>
                <span className="rounded-full bg-[#F1F0ED] px-3 py-1 text-[10px] font-bold text-[#888F89]">
                  Upcoming
                </span>
              </div>
            </div>

            <div className="mt-5 rounded-2xl bg-[#F8F6F0] p-4">
              <p className="text-xs font-bold text-[#9B8969]">
                ✨ YOUR AI STUDY COACH
              </p>
              <p className="mt-2 text-sm font-semibold leading-6 text-[#6F766F]">
                "Every mistake is an opportunity to learn something new."
              </p>
            </div>
          </div>

          <div className="absolute -bottom-7 -left-5 -z-10 h-40 w-40 rounded-full bg-[#D9EEDC] blur-2xl" />
        </div>
      </section>

      <section className="relative border-t border-[#EAEDE5] bg-white/70 px-6 py-20 lg:px-12">
        <div className="mx-auto max-w-7xl">
          <div className="mx-auto max-w-xl text-center">
            <p className="text-xs font-extrabold uppercase tracking-[0.2em] text-[#78A789]">
              EVERYTHING YOU NEED
            </p>
            <h2 className="mt-4 text-3xl font-black tracking-tight sm:text-4xl">
              Everything in one learning space.
            </h2>
            <p className="mt-4 leading-7 text-[#87958C]">
              More than just answering questions. Build better learning habits,
              one day at a time.
            </p>
          </div>

          <div className="mt-12 grid gap-5 md:grid-cols-3">
            {features.map((feature) => (
              <article
                key={feature.title}
                className="rounded-3xl border border-[#EBEFE9] bg-white p-7 shadow-sm transition hover:-translate-y-1 hover:shadow-lg"
              >
                <div
                  className={`flex h-14 w-14 items-center justify-center rounded-2xl text-2xl font-black ${feature.color}`}
                >
                  {feature.icon}
                </div>
                <h3 className="mt-6 text-lg font-extrabold">{feature.title}</h3>
                <p className="mt-3 text-sm leading-7 text-[#87958C]">
                  {feature.description}
                </p>
              </article>
            ))}
          </div>

          <div className="mt-14 rounded-[2rem] bg-[#315E47] px-7 py-12 text-center text-white sm:px-12">
            <p className="text-sm font-semibold text-[#C3E0CB]">
              YOUR NEXT CHAPTER STARTS HERE
            </p>
            <h2 className="mx-auto mt-3 max-w-xl text-3xl font-black sm:text-4xl">
              Ready to reach your full potential?
            </h2>
            <p className="mt-4 text-sm leading-7 text-[#D0E1D4]">
              Experience Juara Kelas today. It's free, and no account
              registration is needed.
            </p>
            <button
              onClick={handleDemoLogin}
              disabled={loading}
              className="mt-8 rounded-2xl bg-[#F6E7BC] px-8 py-4 text-sm font-extrabold text-[#315E47] transition hover:-translate-y-1 disabled:opacity-60"
            >
              {loading ? "Preparing your demo..." : "Start Your Free Demo →"}
            </button>
            {error && (
              <p role="alert" className="mt-4 text-sm text-red-200">
                {error}
              </p>
            )}
          </div>
        </div>
      </section>

      <footer className="px-6 py-8 text-center text-xs font-medium text-[#9AA89F]">
        © {new Date().getFullYear()} Juara Kelas · Made for better learning 🌱
      </footer>
    </main>
  );
}
