export const pad = (n) => String(n).padStart(2, "0");
export const toKey = (d) =>
  `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
export const normalizeKey = (s) => String(s ?? "").slice(0, 10);
export const keyToDate = (k) => {
  const [y, m, d] = k.split("-").map(Number);
  return new Date(y, m - 1, d);
};
export const daysBetween = (fromKey, toKeyStr) =>
  Math.round((keyToDate(toKeyStr) - keyToDate(fromKey)) / 86400000);

export const formatLong = (key) =>
  keyToDate(key).toLocaleDateString("id-ID", {
    weekday: "long",
    day: "numeric",
    month: "long",
  });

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
