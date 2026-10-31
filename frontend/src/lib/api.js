const API_BASE = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";
export const STUDENT_ID = import.meta.env.VITE_STUDENT_ID ?? "student-1";

const TOKEN_KEY = "admin_token";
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
  if (admin) headers.Authorization = `Bearer ${adminToken.get() ?? ""}`;

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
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
  // student (magic link)
  verifyToken: (token) => request(`/verify-token/${token}`),
  dailyQuiz: (id) => request(`/daily-quiz/${id}`),
  submitQuiz: (quizId, answers) =>
    request(`/submit-quiz/${quizId}`, { method: "POST", body: { answers } }),

  // admin
  adminLogin: (password) =>
    request("/admin/login", { method: "POST", body: { password } }),
  progress: (id) => request(`/student-progress/${id}`, { admin: true }),
  addExam: (id, exam) =>
    request(`/students/${id}/exams`, { method: "POST", body: exam, admin: true }),
  replan: (id) =>
    request(`/admin/students/${id}/replan`, { method: "POST", admin: true }),
};
