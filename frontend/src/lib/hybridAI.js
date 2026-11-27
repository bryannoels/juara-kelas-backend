import { ai, getGenerativeModel } from "./firebase";

const SYSTEM =
  "Kamu tutor untuk siswi SMA di Indonesia. Jawab dalam Bahasa Indonesia, " +
  "singkat, langkah demi langkah, dan ramah. Jangan menyapa dengan nama.";

export async function explainMistake({
  question,
  options,
  correctAnswer,
  yourAnswer,
}) {
  const model = getGenerativeModel(ai, {
    mode: "prefer_on_device",
    inCloudParams: {
      model: "gemini-2.5-flash-lite",
      systemInstruction: SYSTEM,
    },
    onDeviceParams: { systemInstruction: SYSTEM },
  });

  const prompt =
    `Soal: ${question}\nPilihan: ${options.join(" | ")}\n` +
    `Jawaban siswa: ${yourAnswer}\nKunci: ${correctAnswer}\n` +
    "Jelaskan mengapa jawaban siswa salah dan bagaimana menyelesaikan soal ini.";

  const result = await model.generateContent(prompt);
  const path = result.inferenceSource === "on_device" ? "Lokal" : "Cloud";
  return { text: result.response.text(), path };
}
