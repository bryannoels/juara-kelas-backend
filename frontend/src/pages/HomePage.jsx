import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  BookBadge,
  Card,
  Flame,
  PuffyButton,
  StudentShell,
} from "../components/student/ui";
import { ApiError, api } from "../lib/api";
import { formatLong } from "../lib/dates";

const TIME = (iso) =>
  new Date(iso).toLocaleTimeString("id-ID", {
    hour: "2-digit",
    minute: "2-digit",
  });

export default function HomePage() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");
  const [exam, setExam] = useState({ subject: "", date: "", topics: "" });
  const [examMsg, setExamMsg] = useState("");

  const load = useCallback(
    () =>
      api
        .home()
        .then(setData)
        .catch((e) =>
          setError(
            e instanceof ApiError && e.status === 401
              ? "Sesi berakhir. Buka lagi link di emailmu ya."
              : e.message,
          ),
        ),
    [],
  );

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
          <p className="font-bold">Memuat beranda...</p>
        </Card>
      </StudentShell>
    );

  const t = data.tonight;
  const subjects = t.subjects.join(" + ") || "Kuis";
  const quizLine = `${subjects} · ${t.num_questions ?? "?"} soal · 60 menit`;

  const tonightCard = {
    buka: {
      tone: "mint",
      title: "Kuis malam ini siap! 🌸",
      body: quizLine,
      action: () => navigate("/kuis"),
      label: "Mulai Kuis",
    },
    dimulai: {
      tone: "butter",
      title: "Kuisnya lagi jalan",
      body: "Lanjutin sebelum waktunya habis.",
      action: () => navigate("/kuis"),
      label: "Lanjutkan",
    },
    selesai: {
      tone: "mint",
      title: "Streak aman, gas! 🔥",
      body: "Kuis hari ini beres. Cek pembahasannya biar makin paham.",
      action: () => navigate("/kuis/hasil"),
      label: "Lihat Pembahasan",
    },
    belum_siap: {
      tone: "lavender",
      title: "Kuis belum siap",
      body: `Dibuka jam ${TIME(t.open_at)} WIB. Sabar ya.`,
    },
    lewat: {
      tone: "rose",
      title: "Kuis sudah lewat",
      body: "Streak direset, tapi besok bisa mulai lagi. AI sedang menyusun rencana baru.",
    },
    rest: {
      tone: "lavender",
      title: "Hari ini libur 🌙",
      body: "Istirahat dulu ya. Nanti kita lanjut lagi.",
    },
  }[t.state];

  return (
    <StudentShell>
      <header className="mb-5">
        <p className="font-semibold opacity-70">Halo, {data.name} 👋</p>
        <h1 className="text-3xl font-black">Beranda</h1>
      </header>

      <Card className="mb-4">
        <Flame count={data.streak} />
      </Card>

      <Card tone={tonightCard.tone} className="mb-4">
        <p className="text-sm font-bold opacity-70">Kuis malam ini</p>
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
            Besok · {formatLong(data.tomorrow.date)}
          </p>
          <p className="mt-1 text-lg font-black">
            {data.tomorrow.needs_quiz
              ? data.tomorrow.subjects.join(" + ")
              : "Libur"}
          </p>
          <p className="mt-1 text-sm font-semibold opacity-80">
            {data.tomorrow.locked
              ? "Besok materinya ini ya, jangan kaget!"
              : "Rencana besok masih bisa berubah sampai kamu selesai kuis malam ini."}
          </p>
        </Card>
      )}

      <Card className="mb-4">
        <h2 className="text-xl font-black">Ujian kamu</h2>
        {data.exams.length === 0 ? (
          <p className="mt-2 font-semibold opacity-70">
            Belum ada ujian. Tambah biar AI bantu persiapannya.
          </p>
        ) : (
          <ul className="mt-3 flex flex-col gap-2">
            {data.exams.map((e) => (
              <li
                key={`${e.date}-${e.subject}`}
                className="rounded-2xl bg-[#FFF3C4] px-4 py-3 font-bold dark:bg-[#3A3218]"
              >
                {e.subject} · {formatLong(e.date)}
                {e.topics?.length > 0 && (
                  <span className="block text-sm font-semibold opacity-70">
                    {e.topics.join(", ")}
                  </span>
                )}
              </li>
            ))}
          </ul>
        )}

        <form onSubmit={addExam} className="mt-4 flex flex-col gap-3">
          <input
            required
            placeholder="Mapel, misal Biologi"
            value={exam.subject}
            onChange={(e) => setExam({ ...exam, subject: e.target.value })}
            className="rounded-2xl border-2 border-[#EADDF5] bg-white px-4 py-3 font-semibold dark:border-[#3A3150] dark:bg-[#1B1728]"
          />
          <input
            required
            type="date"
            value={exam.date}
            onChange={(e) => setExam({ ...exam, date: e.target.value })}
            className="rounded-2xl border-2 border-[#EADDF5] bg-white px-4 py-3 font-semibold dark:border-[#3A3150] dark:bg-[#1B1728]"
          />
          <input
            placeholder="Topik (pisahkan dengan koma)"
            value={exam.topics}
            onChange={(e) => setExam({ ...exam, topics: e.target.value })}
            className="rounded-2xl border-2 border-[#EADDF5] bg-white px-4 py-3 font-semibold dark:border-[#3A3150] dark:bg-[#1B1728]"
          />
          <PuffyButton variant="ghost" type="submit">
            Tambah Ujian
          </PuffyButton>
          {examMsg && <p className="text-sm font-semibold">{examMsg}</p>}
        </form>
      </Card>
    </StudentShell>
  );
}
