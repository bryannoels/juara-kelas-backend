import { getDayState } from "../../lib/calendar";
import { formatLong } from "../../lib/dates";
import { Badge, Panel } from "../ui";

const BADGE = {
  done: ["forest", "Selesai"],
  missed: ["tomato", "Terlewat"],
  exam: ["mustard", "Ujian"],
  plan: ["outline", "Rencana AI"],
  cram: ["tomato", "Mode Cram"],
  rest: ["outline", "Istirahat"],
};

function Row({ term, children }) {
  return (
    <div className="flex gap-3 border-t-2 border-ink py-2 first:border-t-0">
      <dt className="w-24 shrink-0 font-black">{term}</dt>
      <dd className="font-medium">{children}</dd>
    </div>
  );
}

export default function DayDetail({ dayKey, todayKey, data }) {
  const { state, quiz, exam, plan, past } = getDayState(dayKey, todayKey, data);
  const badge = BADGE[state];

  return (
    <Panel title={<span className="capitalize">{formatLong(dayKey)}</span>} action={badge && <Badge tone={badge[0]}>{badge[1]}</Badge>}>
      {state === "empty" && !plan && !exam ? (
        <p className="text-lg font-bold">{past ? "Tidak ada kuis." : "Belum ada rencana."}</p>
      ) : (
        <dl>
          {exam && <Row term="Ujian">{exam}</Row>}
          {quiz && (
            <Row term="Kuis">
              {quiz.subject}
              {quiz.score != null && quiz.total ? ` · ${quiz.score}/${quiz.total}` : ""}
            </Row>
          )}
          {plan && !past && (
            <>
              <Row term="Rencana">{plan.needs_quiz === false ? "Tanpa kuis" : plan.subject}</Row>
              {plan.topics?.length > 0 && <Row term="Topik">{plan.topics.join(", ")}</Row>}
              {plan.needs_quiz !== false && (
                <Row term="Soal">
                  {plan.num_questions} soal · {plan.difficulty} · {plan.mode}
                </Row>
              )}
              {plan.rationale && <Row term="Alasan">{plan.rationale}</Row>}
            </>
          )}
        </dl>
      )}
    </Panel>
  );
}
