import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import Calendar from "../components/admin/Calendar";
import MaterialsTab from "../components/admin/MaterialsTab";
import AdminHistoryTab from "../components/admin/AdminHistoryTab";
import {
  NotesTab,
  ResultsTab,
  SettingsTab,
  TodayTab,
} from "../components/admin/Tabs";
import { Button, Notice, Shell } from "../components/ui";
import { useDashboard } from "../hooks/useDashboard";
import { adminToken, api } from "../lib/api";
import { toKey } from "../lib/dates";

const TABS = [
  ["today", "Hari Ini"],
  ["calendar", "Kalender"],
  ["results", "Hasil"],
  ["notes", "Catatan"],
  ["settings", "Pengaturan"],
  ["materials", "Materi"],
  ["history", "Riwayat"],
];

export default function Admin() {
  const navigate = useNavigate();
  const todayKey = useMemo(() => toKey(new Date()), []);
  const [students, setStudents] = useState([]);
  const [studentId, setStudentId] = useState("");
  const [tab, setTab] = useState("today");
  const [updatingStatus, setUpdatingStatus] = useState(false);
  const [statusError, setStatusError] = useState("");

  const { data, loading, error, refetch } = useDashboard(studentId);

  const selectedStudent = students.find((s) => s.id === studentId);

  const loadStudents = () =>
    api.students().then((r) => {
      setStudents(r.students);
      setStudentId((current) => current || r.students[0]?.id || "");
    });

  useEffect(() => {
    loadStudents().catch(() => {});
  }, []);

  const toggleStudentStatus = async () => {
    if (!selectedStudent || updatingStatus) return;

    const id = selectedStudent.id;
    const nextStatus = !selectedStudent.is_active;

    setUpdatingStatus(true);
    setStatusError("");

    try {
      await api.setStudentActive(id, nextStatus);

      setStudents((current) =>
        current.map((student) =>
          student.id === id ? { ...student, is_active: nextStatus } : student,
        ),
      );
    } catch (err) {
      setStatusError(err.message || "Failed to update student status.");
    } finally {
      setUpdatingStatus(false);
    }
  };

  const logout = () => {
    adminToken.clear();
    navigate("/admin/login", { replace: true });
  };

  return (
    <Shell>
      <header className="mb-8 flex flex-wrap items-end justify-between gap-6 border-b-2 border-ink pb-5">
        <div>
          <h1 className="text-5xl font-black leading-[0.9] tracking-tighter sm:text-6xl">
            Admin
            <br />
            Control
          </h1>

          <select
            value={studentId}
            onChange={(e) => {
              setStudentId(e.target.value);
              setStatusError("");
            }}
            className="mt-4 border-2 border-ink bg-cream px-3 py-2 font-bold"
          >
            {students.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name}
              </option>
            ))}
          </select>

          {selectedStudent && (
            <div className="mt-3 flex flex-wrap items-center gap-3">
              <span
                className={`border-2 border-ink px-3 py-1 text-xs font-black ${
                  selectedStudent.is_active
                    ? "bg-forest text-cream"
                    : "bg-mustard text-ink"
                }`}
              >
                {selectedStudent.is_active ? "ACTIVE" : "PAUSED · HOLIDAY"}
              </span>

              <button
                type="button"
                onClick={toggleStudentStatus}
                disabled={updatingStatus}
                className={`border-2 border-ink px-3 py-1.5 text-sm font-black disabled:cursor-not-allowed disabled:opacity-50 ${
                  selectedStudent.is_active
                    ? "bg-cream text-ink hover:bg-mustard"
                    : "bg-forest text-cream hover:opacity-80"
                }`}
              >
                {updatingStatus
                  ? "Updating..."
                  : selectedStudent.is_active
                    ? "Pause student"
                    : "Resume student"}
              </button>

              {statusError && (
                <p className="w-full text-sm font-bold text-red-700">
                  {statusError}
                </p>
              )}

              {!selectedStudent.is_active && (
                <p className="w-full text-xs text-ink/70">
                  Scheduled quizzes and emails are paused. Previous quiz links,
                  history, and results remain accessible.
                </p>
              )}
            </div>
          )}
        </div>

        <div className="flex flex-col items-end gap-3">
          <Button
            variant="plain"
            onClick={logout}
            className="px-3 py-1.5 text-sm"
          >
            Keluar
          </Button>

          {data && (
            <div className="flex items-stretch border-2 border-ink">
              <div className="flex items-center border-r-2 border-ink bg-forest px-4 text-cream">
                <span className="text-5xl font-black tabular-nums">
                  {data.streak}
                </span>
              </div>
              <div className="flex flex-col justify-center px-3 py-2 text-sm font-bold leading-tight">
                <span>Hari</span>
                <span>Streak</span>
              </div>
            </div>
          )}
        </div>
      </header>

      <nav className="mb-8 flex flex-wrap gap-2" aria-label="Tab admin">
        {TABS.map(([key, label]) => (
          <button
            key={key}
            type="button"
            onClick={() => setTab(key)}
            aria-current={tab === key}
            className={`border-2 border-ink px-4 py-2 font-black ${
              tab === key ? "bg-ink text-mustard" : "bg-cream hover:bg-ink/10"
            }`}
          >
            {label}
          </button>
        ))}
      </nav>

      {error && (
        <div className="mb-6">
          <Notice tone="err">Data tidak termuat: {error}</Notice>
        </div>
      )}

      {loading && !data && <p className="font-bold">Memuat…</p>}

      {data && tab === "today" && (
        <TodayTab
          data={data}
          todayKey={todayKey}
          studentId={studentId}
          onChanged={refetch}
        />
      )}

      {data && tab === "calendar" && (
        <Calendar data={data} todayKey={todayKey} />
      )}

      {data && tab === "results" && <ResultsTab data={data} />}

      {data && tab === "notes" && (
        <NotesTab data={data} studentId={studentId} onChanged={refetch} />
      )}

      {tab === "history" && <AdminHistoryTab studentId={studentId} />}

      {tab === "materials" && (
        <MaterialsTab
          studentId={studentId}
          subjects={data?.student?.subjects ?? []}
        />
      )}

      {data && tab === "settings" && (
        <SettingsTab
          data={data}
          studentId={studentId}
          onChanged={refetch}
          onStudentAdded={() => loadStudents()}
        />
      )}
    </Shell>
  );
}
