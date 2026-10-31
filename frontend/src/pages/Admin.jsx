import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import Agenda from "../components/admin/Agenda";
import AiPlanNote from "../components/admin/AiPlanNote";
import DayDetail from "../components/admin/DayDetail";
import ExamForm from "../components/admin/ExamForm";
import PlanCalendar from "../components/admin/PlanCalendar";
import { Button, Notice, Shell } from "../components/ui";
import { useStudentProgress } from "../hooks/useStudentProgress";
import { STUDENT_ID, adminToken, api } from "../lib/api";
import { indexProgress } from "../lib/calendar";
import { toKey } from "../lib/dates";

export default function Admin() {
  const navigate = useNavigate();
  const todayKey = useMemo(() => toKey(new Date()), []);
  const { progress, loading, error, refetch } = useStudentProgress(STUDENT_ID);
  const data = useMemo(() => indexProgress(progress), [progress]);

  const [selectedKey, setSelectedKey] = useState(todayKey);
  const [replanning, setReplanning] = useState(false);
  const [replanError, setReplanError] = useState("");

  const handleReplan = async () => {
    setReplanning(true);
    setReplanError("");
    try {
      await api.replan(STUDENT_ID);
      await refetch();
    } catch (e) {
      setReplanError(e.message || "Gagal menyusun ulang");
    } finally {
      setReplanning(false);
    }
  };

  const logout = () => {
    adminToken.clear();
    navigate("/admin/login", { replace: true });
  };

  return (
    <Shell>
      <header className="mb-8 flex items-end justify-between gap-6 border-b-2 border-ink pb-5">
        <h1 className="text-5xl font-black leading-[0.9] tracking-tighter sm:text-7xl">
          Admin
          <br />
          Control
        </h1>
        <div className="flex flex-col items-end gap-3">
          <Button variant="plain" onClick={logout} className="px-3 py-1.5 text-sm">
            Keluar
          </Button>
          <div className="flex items-stretch border-2 border-ink">
            <div className="flex items-center border-r-2 border-ink bg-forest px-4 text-cream">
              <span className="text-5xl font-black leading-none tabular-nums sm:text-6xl">{data.streak}</span>
            </div>
            <div className="flex flex-col justify-center px-3 py-2 text-sm font-bold leading-tight">
              <span>Hari</span>
              <span>Streak</span>
            </div>
          </div>
        </div>
      </header>

      {error && (
        <div className="mb-6 flex items-center justify-between gap-4">
          <div className="flex-1"><Notice tone="err">Data tidak termuat: {error}</Notice></div>
          <Button variant="plain" onClick={refetch}>Coba lagi</Button>
        </div>
      )}

      <div className="grid gap-8 lg:grid-cols-[2fr_3fr]">
        <div className="flex flex-col gap-8">
          <ExamForm studentId={STUDENT_ID} todayKey={todayKey} onSaved={refetch} />
          <Agenda exams={data.exams} todayKey={todayKey} loading={loading} />
          <AiPlanNote plan={data.plan} replanning={replanning} error={replanError} onReplan={handleReplan} />
        </div>

        <div className="flex flex-col gap-8">
          <PlanCalendar todayKey={todayKey} data={data} selectedKey={selectedKey} onSelect={setSelectedKey} />
          <DayDetail dayKey={selectedKey} todayKey={todayKey} data={data} />
        </div>
      </div>
    </Shell>
  );
}
