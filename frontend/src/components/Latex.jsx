import katex from "katex";
import { useMemo } from "react";

// Renders text where $...$ is inline math, and $$...$$ is display math.
// Plain text is shown as-is, so Indonesian sentences are safe.
export default function Latex({ children }) {
  const parts = useMemo(() => splitMath(String(children ?? "")), [children]);
  return (
    <>
      {parts.map((p, i) =>
        p.math ? (
          <span
            key={i}
            dangerouslySetInnerHTML={{ __html: render(p.text, p.display) }}
          />
        ) : (
          <span key={i}>{p.text}</span>
        ),
      )}
    </>
  );
}

function render(tex, display) {
  try {
    return katex.renderToString(tex, {
      displayMode: display,
      throwOnError: false,
    });
  } catch {
    return tex;
  }
}

function splitMath(s) {
  const out = [];
  const re = /\$\$([\s\S]+?)\$\$|\$([^$]+?)\$/g;
  let last = 0;
  let m;
  while ((m = re.exec(s)) !== null) {
    if (m.index > last) out.push({ text: s.slice(last, m.index), math: false });
    out.push({ text: m[1] ?? m[2], math: true, display: m[1] !== undefined });
    last = re.lastIndex;
  }
  if (last < s.length) out.push({ text: s.slice(last), math: false });
  return out;
}
