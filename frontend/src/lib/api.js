const BASE = import.meta.env.VITE_API_URL ?? "/api";
const TOKEN_KEY = "admin_token";
const STUDENT_TOKEN_KEY = "student_token";
const DEMO_MODE_KEY = "jk_demo_mode";

export const isDemoMode = () => localStorage.getItem(DEMO_MODE_KEY) === "true";

export const adminToken = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, { method = "GET", body, admin = false } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (admin) {
    headers.Authorization = `Bearer ${adminToken.get() ?? ""}`;
  } else {
    const st = localStorage.getItem(STUDENT_TOKEN_KEY);
    if (st) headers.Authorization = `Bearer ${st}`;
  }

  let res;
  try {
    res = await fetch(`${BASE}${path}`, {
      method,
      headers,
      credentials: "include",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new ApiError("Gagal terhubung ke server.", 0);
  }

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    if (admin && res.status === 401) {
      adminToken.clear();
      window.location.assign("/admin/login");
    }
    throw new ApiError(data?.detail ?? `Server ${res.status}`, res.status);
  }
  return data;
}

export const api = {
  // student
  home: () => request("/me/home"),
  startQuiz: () => request("/me/quiz/start", { method: "POST" }),
  submitQuiz: (answers) =>
    request("/me/quiz/submit", { method: "POST", body: { answers } }),
  review: () => request("/me/quiz/review"),
  addExam: (exam) => request("/me/exams", { method: "POST", body: exam }),

  // admin
  adminLogin: (password) =>
    request("/admin/login", { method: "POST", body: { password } }),
  students: () => request("/admin/students", { admin: true }),
  setStudentActive: (id, isActive) =>
    request(`/admin/students/${id}/active`, {
      method: "PUT",
      body: { is_active: isActive },
      admin: true,
    }),
  createStudent: (body) =>
    request("/admin/students", { method: "POST", body, admin: true }),
  dashboard: (id) =>
    request(`/admin/students/${id}/dashboard`, { admin: true }),
  settings: (id, body) =>
    request(`/admin/students/${id}/settings`, {
      method: "PUT",
      body,
      admin: true,
    }),
  addExamAdmin: (id, exam) =>
    request(`/admin/students/${id}/exams`, {
      method: "POST",
      body: exam,
      admin: true,
    }),
  updateExam: (studentId, examId, body) =>
    request(`/admin/students/${studentId}/exams/${examId}`, {
      method: "PUT",
      body,
      admin: true,
    }),
  deleteExam: (studentId, examId) =>
    request(`/admin/students/${studentId}/exams/${examId}`, {
      method: "DELETE",
      admin: true,
    }),
  addNote: (id, text) =>
    request(`/admin/students/${id}/notes`, {
      method: "POST",
      body: { text },
      admin: true,
    }),
  replan: (id) =>
    request(`/admin/students/${id}/replan`, { method: "POST", admin: true }),
  runJob: (job, quizDate) =>
    request(`/admin/jobs/${job}?quiz_date=${quizDate}`, {
      method: "POST",
      admin: true,
    }),
  demoLogin: async () => {
    localStorage.removeItem(STUDENT_TOKEN_KEY);
    localStorage.removeItem(DEMO_MODE_KEY);

    const res = await request("/auth/demo", {
      method: "POST",
    });

    localStorage.setItem(STUDENT_TOKEN_KEY, res.token);
    localStorage.setItem(DEMO_MODE_KEY, "true");
    return res;
  },
  exchange: async (token) => {
    const res = await request("/auth/exchange", {
      method: "POST",
      body: { token },
    });

    localStorage.setItem(STUDENT_TOKEN_KEY, res.token);
    localStorage.removeItem(DEMO_MODE_KEY);
    return res;
  },
  uploadMaterial: (studentId, subject, file) => {
    const form = new FormData();
    form.append("subject", subject);
    form.append("file", file);
    return fetch(`${BASE}/admin/students/${studentId}/materials`, {
      method: "POST",
      headers: { Authorization: `Bearer ${adminToken.get() ?? ""}` },
      body: form,
      credentials: "include",
    }).then(async (res) => {
      const data = await res.json().catch(() => null);
      if (!res.ok)
        throw new ApiError(data?.detail ?? `Server ${res.status}`, res.status);
      return data;
    });
  },
  materials: (id) =>
    request(`/admin/students/${id}/materials`, { admin: true }),
  deleteMaterial: (id, hash) =>
    request(`/admin/students/${id}/materials/${hash}`, {
      method: "DELETE",
      admin: true,
    }),
  calendar: () => request("/me/calendar"),
  history: () => request("/me/history"),
  historyDetail: (date) => request(`/me/history/${date}`),
  updateExamTopics: (examId, topics) =>
    request(`/me/exams/${examId}/topics`, { method: "PUT", body: { topics } }),
  adminHistory: (id) =>
    request(`/admin/students/${id}/history`, { admin: true }),
  adminHistoryDetail: (id, date) =>
    request(`/admin/students/${id}/history/${date}`, { admin: true }),
  explainMistake: (quiz_date, question_index) =>
    request("/me/ai/explain", {
      method: "POST",
      body: { quiz_date, question_index },
    }),
};
