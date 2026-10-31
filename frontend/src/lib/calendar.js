import { normalizeKey } from "./dates";

/** Turn the /student-progress payload into lookup maps keyed by YYYY-MM-DD. */
export function indexProgress(progress) {
  const exams = (progress?.upcoming_exams ?? [])
    .map((x) => ({ subject: x.subject, key: normalizeKey(x.date) }))
    .filter((x) => x.key)
    .sort((a, b) => a.key.localeCompare(b.key));

  const examByDay = {};
  exams.forEach((x) => {
    examByDay[x.key] = examByDay[x.key] ? `${examByDay[x.key]}, ${x.subject}` : x.subject;
  });

  const quizByDay = {};
  (progress?.recent_quizzes ?? []).forEach((q) => {
    const key = normalizeKey(q.date);
    if (!key) return;
    const prev = quizByDay[key];
    quizByDay[key] = {
      completed: Boolean(prev?.completed) || Boolean(q.is_completed),
      subject: q.subject,
      score: q.score ?? null,
      total: q.total ?? null,
    };
  });

  const planByDay = {};
  (progress?.plan?.days ?? []).forEach((d) => {
    planByDay[normalizeKey(d.date)] = d;
  });

  return {
    exams,
    examByDay,
    quizByDay,
    planByDay,
    plan: progress?.plan ?? null,
    streak: progress?.streak ?? 0,
  };
}

/**
 * One place that decides how a day looks (calendar cell + detail panel share it).
 * state: done | missed | exam | cram | plan | rest | empty
 */
export function getDayState(key, todayKey, { examByDay, quizByDay, planByDay }) {
  const quiz = quizByDay[key];
  const exam = examByDay[key];
  const plan = planByDay[key];
  const past = key < todayKey;

  let state = "empty";
  if (quiz?.completed) state = "done";
  else if (quiz && past) state = "missed";
  else if (!past && exam) state = "exam";
  else if (!past && plan) {
    if (plan.needs_quiz === false || plan.mode === "rest") state = "rest";
    else if (plan.mode === "cram") state = "cram";
    else state = "plan";
  }

  let label = "";
  if (state === "exam") label = exam;
  else if (state === "rest") label = "Istirahat";
  else label = quiz?.subject ?? plan?.subject ?? "";

  return { state, quiz, exam, plan, label, past };
}
