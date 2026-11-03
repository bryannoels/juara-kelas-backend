export const pad = (n) => String(n).padStart(2, "0");
export const toKey = (d) =>
  `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const normalizeKey = (s) => String(s ?? "").slice(0, 10);
export const keyToDate = (k) => {
  if (!k || typeof k !== "string") return null;
  const [y, m, d] = k.slice(0, 10).split("-").map(Number);
  if (!y || !m || !d) return null;
  return new Date(y, m - 1, d);
};
export const daysBetween = (fromKey, toKeyStr) => {
  const a = keyToDate(fromKey);
  const b = keyToDate(toKeyStr);
  if (!a || !b) return NaN;
  return Math.round((b - a) / 86400000);
};

export const formatLong = (key) => {
  const d = keyToDate(key);
  if (!d) return "Tanggal tidak valid";
  return d.toLocaleDateString("id-ID", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });
};

export const formatStamp = (iso) =>
  new Date(iso).toLocaleString("id-ID", {
    day: "numeric",
    month: "short",
    hour: "2-digit",
    minute: "2-digit",
  });

export const countdownLabel = (diff) => {
  if (diff <= 0) return "Hari ini";
  if (diff === 1) return "Besok";
  return `${diff} hari lagi`;
};
