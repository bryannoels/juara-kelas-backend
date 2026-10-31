import { formatStamp } from "../../lib/dates";
import { Button, Notice, Panel } from "../ui";

const TRIGGERS = {
  daily: "Harian",
  exam_added: "Ujian baru",
  quiz_submitted: "Kuis selesai",
  manual: "Manual",
};

export default function AiPlanNote({ plan, replanning, error, onReplan }) {
  return (
    <Panel
      title="Rencana AI"
      action={
        <Button variant="mustard" onClick={onReplan} disabled={replanning} className="px-3 py-2 text-sm">
          {replanning ? "Menyusun…" : "Susun Ulang"}
        </Button>
      }
    >
      <div className="flex flex-col gap-3">
        {plan ? (
          <>
            <p className="text-base font-medium leading-relaxed">{plan.summary}</p>
            <p className="text-sm font-bold">
              {TRIGGERS[plan.trigger] ?? plan.trigger} · {formatStamp(plan.generated_at)}
            </p>
          </>
        ) : (
          <p className="text-lg font-bold leading-tight">
            Belum ada rencana. Tekan Susun Ulang agar AI membuat jadwal 14 hari.
          </p>
        )}
        {error && <Notice tone="err">{error}</Notice>}
      </div>
    </Panel>
  );
}
