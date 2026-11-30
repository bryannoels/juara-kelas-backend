import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  BookBadge,
  Card,
  Flame,
  PuffyButton,
  StudentShell,
} from "../components/student/ui";
import CalendarView from "../components/student/CalendarView";
import { ApiError, api, isDemoMode } from "../lib/api";
import { formatLong } from "../lib/dates";

const TIME = (iso, demo) =>
  new Date(iso).toLocaleTimeString(demo ? "en-SG" : "id-ID", {
    hour: "2-digit",
    minute: "2-digit",
  });

const INPUT =
  "rounded-2xl border-2 border-[#EADDF5] bg-white px-4 py-3 font-semibold dark:border-[#3A3150] dark:bg-[#1B1728]";

function ExamTopicsEditor({ exam, onSaved }) {
  const demo = isDemoMode();
  const [editing, setEditing] = useState(false);
  const [topics, setTopics] = useState((exam.topics ?? []).join(", "));
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");

  const save = async () => {
    setBusy(true);
    setMsg("");
    try {
      await api.updateExamTopics(
        exam.id,
        topics
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
      );
      setEditing(false);
      onSaved();
    } catch (e) {
      setMsg(e.message);
    } finally {
      setBusy(false);
    }
  };

  if (!editing) {
    return (
      <div className="flex items-start justify-between gap-2">
        <div>
          <p className="font-bold">
            {exam.subject} · {formatLong(exam.date, demo ? "en-SG" : "id-ID")}
          </p>
          {exam.topics?.length > 0 && (
            <p className="text-sm font-semibold opacity-70">
              {exam.topics.join(", ")}
            </p>
          )}
        </div>
        <button
          type="button"
          onClick={() => setEditing(true)}
          className="shrink-0 rounded-full bg-white px-3 py-1 text-sm font-black dark:bg-[#26213A]"
        >
          {demo ? "Edit topics" : "Edit topik"}
        </button>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-2">
      <p className="font-bold">
        {exam.subject} · {formatLong(exam.date, demo ? "en-SG" : "id-ID")}
      </p>
      <input
        value={topics}
        onChange={(e) => setTopics(e.target.value)}
        placeholder={
          demo ? "Topics (comma-separated)" : "Topik (pisahkan dengan koma)"
        }
        className={INPUT}
      />
      <div className="flex gap-2">
        <PuffyButton
          variant="mint"
          onClick={save}
          disabled={busy}
          className="py-2 text-sm"
        >
          {busy ? (demo ? "Saving…" : "Menyimpan…") : demo ? "Save" : "Simpan"}
        </PuffyButton>
        <PuffyButton
          variant="ghost"
          onClick={() => setEditing(false)}
          className="py-2 text-sm"
        >
          {demo ? "Cancel" : "Batal"}
        </PuffyButton>
      </div>
      {msg && <p className="text-sm font-semibold">{msg}</p>}
    </div>
  );
}

export default function HomePage() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [calendar, setCalendar] = useState(null);
  const [error, setError] = useState("");
  const [exam, setExam] = useState({ subject: "", date: "", topics: "" });
  const [examMsg, setExamMsg] = useState("");
  const demo = isDemoMode();

  const todayKey = new Date().toLocaleDateString("sv-SE", {
    timeZone: "Asia/Jakarta",
  });

  const load = useCallback(() => {
    api
      .home()
      .then(setData)
      .catch((e) =>
        setError(
          e instanceof ApiError && e.status === 401
            ? demo
              ? "Your session has expired. Please open the demo again."
              : "Sesi berakhir. Buka lagi link di emailmu ya."
            : e.message,
        ),
      );
    api
      .calendar()
      .then(setCalendar)
      .catch(() => setCalendar(null));
  }, [demo]);

  useEffect(() => {
    load();
  }, [load]);

  const addExam = async (e) => {
    e.preventDefault();
    try {
      const res = await api.addExam({
        subject: exam.subject.trim(),
        date: exam.date,
        topics: exam.topics
          .split(",")
          .map((t) => t.trim())
          .filter(Boolean),
      });
      setExam({ subject: "", date: "", topics: "" });
      setExamMsg(res.message);
      load();
    } catch (err) {
      setExamMsg(err.message);
    }
  };

  if (error)
    return (
      <StudentShell>
        <Card tone="rose">
          <p className="font-bold">{error}</p>
        </Card>
      </StudentShell>
    );

  if (!data)
    return (
      <StudentShell>
        <Card tone="lavender">
          <p className="font-bold">
            {demo ? "Loading your dashboard..." : "Memuat beranda..."}
          </p>
        </Card>
      </StudentShell>
    );

  const t = data.tonight;
  const subjects = t.subjects.join(" + ") || (demo ? "Quiz" : "Kuis");
  const quizLine = `${subjects} · ${t.num_questions ?? "?"} ${demo ? "questions" : "soal"} · ${demo ? "60 minutes" : "60 menit"}`;

  const tonightCard = {
    buka: {
      tone: "mint",
      title: demo ? "Tonight's quiz is ready! 🌸" : "Kuis malam ini siap! 🌸",
      body: quizLine,
      action: () => navigate("/kuis"),
      label: demo ? "Start quiz" : "Mulai Kuis",
    },
    dimulai: {
      tone: "butter",
      title: demo ? "Your quiz is in progress" : "Kuisnya lagi jalan",
      body: demo
        ? "Continue before time runs out."
        : "Lanjutin sebelum waktunya habis.",
      action: () => navigate("/kuis"),
      label: demo ? "Continue" : "Lanjutkan",
    },
    selesai: {
      tone: "mint",
      title: demo ? "Streak secured! 🔥" : "Streak aman, gas! 🔥",
      body: demo
        ? "Today's quiz is complete. Review your answers to learn more."
        : "Kuis hari ini beres. Cek pembahasannya biar makin paham.",
      action: () => navigate("/kuis/hasil"),
      label: demo ? "Review answers" : "Lihat Pembahasan",
    },
    belum_siap: {
      tone: "lavender",
      title: demo ? "Quiz isn't ready yet" : "Kuis belum siap",
      body: demo
        ? `Opens at ${TIME(t.open_at, demo)} WIB. Hang tight!`
        : `Dibuka jam ${TIME(t.open_at, demo)} WIB. Sabar ya.`,
    },
    lewat: {
      tone: "rose",
      title: demo ? "Today's quiz has closed" : "Kuis sudah lewat",
      body: demo
        ? "You can start fresh tomorrow. AI is preparing your next study plan."
        : "Streak direset, tapi besok bisa mulai lagi. AI sedang menyusun rencana baru.",
    },
    rest: {
      tone: "lavender",
      title: demo ? "Rest day 🌙" : "Hari ini libur 🌙",
      body: demo
        ? "Take a break. We'll continue tomorrow!"
        : "Istirahat dulu ya. Nanti kita lanjut lagi.",
    },
  }[t.state];

  return (
    <StudentShell>
      <header className="mb-5">
        <p className="font-semibold opacity-70">
          {demo ? "Hello" : "Halo"}, {data.name} 👋
        </p>
        <h1 className="text-3xl font-black">{demo ? "Home" : "Beranda"}</h1>
      </header>

      <Card className="mb-4">
        <Flame count={data.streak} />
      </Card>

      <Card tone={tonightCard.tone} className="mb-4">
        <p className="text-sm font-bold opacity-70">
          {demo ? "Tonight's quiz" : "Kuis malam ini"}
        </p>
        <h2 className="mt-1 text-2xl font-black">{tonightCard.title}</h2>
        <BookBadge type={t.book_type} />
        <p className="mt-2 font-semibold opacity-80">{tonightCard.body}</p>
        {tonightCard.action && (
          <div className="mt-4">
            <PuffyButton onClick={tonightCard.action}>
              {tonightCard.label}
            </PuffyButton>
          </div>
        )}
      </Card>

      {data.tomorrow && (
        <Card className="mb-4">
          <p className="text-sm font-bold opacity-70">
            {demo ? "Tomorrow" : "Besok"} ·{" "}
            {formatLong(data.tomorrow.date, demo ? "en-SG" : "id-ID")}
          </p>
          <p className="mt-1 text-lg font-black">
            {data.tomorrow.needs_quiz
              ? data.tomorrow.subjects.join(" + ")
              : demo
                ? "Rest day"
                : "Libur"}
          </p>
          <p className="mt-1 text-sm font-semibold opacity-80">
            {data.tomorrow.locked
              ? demo
                ? "Here's what you'll study tomorrow!"
                : "Besok materinya ini ya, jangan kaget!"
              : demo
                ? "Tomorrow's plan may change until you finish tonight's quiz."
                : "Rencana besok masih bisa berubah sampai kamu selesai kuis malam ini."}
          </p>
        </Card>
      )}

      {calendar && (
        <div className="mb-4">
          <CalendarView
            data={calendar}
            todayKey={todayKey}
            onSelect={(d) => navigate(`/riwayat?date=${d}`)}
          />
        </div>
      )}

      <div className="mb-4">
        <PuffyButton variant="ghost" onClick={() => navigate("/riwayat")}>
          {demo ? "Quiz history & reviews" : "Riwayat & Pembahasan"}
        </PuffyButton>
      </div>

      <Card className="mb-4">
        <h2 className="text-xl font-black">
          {demo ? "Your exams" : "Ujian kamu"}
        </h2>
        {data.exams.length === 0 ? (
          <p className="mt-2 font-semibold opacity-70">
            {demo
              ? "No exams yet. Add one so AI can help you prepare."
              : "Belum ada ujian. Tambah biar AI bantu persiapannya."}
          </p>
        ) : (
          <ul className="mt-3 flex flex-col gap-3">
            {data.exams.map((e) => (
              <li
                key={e.id ?? `${e.date}-${e.subject}`}
                className="rounded-2xl bg-[#FFF3C4] px-4 py-3 dark:bg-[#3A3218]"
              >
                <ExamTopicsEditor exam={e} onSaved={load} />
              </li>
            ))}
          </ul>
        )}

        <form onSubmit={addExam} className="mt-4 flex flex-col gap-3">
          <input
            required
            placeholder={
              demo ? "Subject, e.g. Biology" : "Mapel, misal Biologi"
            }
            value={exam.subject}
            onChange={(e) => setExam({ ...exam, subject: e.target.value })}
            className={INPUT}
          />
          <input
            required
            type="date"
            value={exam.date}
            onChange={(e) => setExam({ ...exam, date: e.target.value })}
            className={INPUT}
          />
          <input
            placeholder={
              demo ? "Topics (comma-separated)" : "Topik (pisahkan dengan koma)"
            }
            value={exam.topics}
            onChange={(e) => setExam({ ...exam, topics: e.target.value })}
            className={INPUT}
          />
          <PuffyButton variant="ghost" type="submit">
            {demo ? "Add exam" : "Tambah Ujian"}
          </PuffyButton>
          {examMsg && <p className="text-sm font-semibold">{examMsg}</p>}
        </form>
      </Card>
    </StudentShell>
  );
}
