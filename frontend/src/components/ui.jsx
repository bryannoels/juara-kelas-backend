const FOCUS =
  "focus-visible:outline-4 focus-visible:outline-offset-2 focus-visible:outline-ink";

export function Shell({ children, center = false, maxWidth = "max-w-[1240px]" }) {
  return (
    <div
      className={`riso-grain min-h-screen bg-cream text-ink ${
        center ? "flex items-center justify-center" : ""
      }`}
    >
      <div className={`mx-auto w-full px-4 py-6 sm:px-8 sm:py-10 ${maxWidth}`}>
        {children}
      </div>
    </div>
  );
}

export function Panel({ title, action, tone = "cream", className = "", children }) {
  const bg = tone === "mustard" ? "bg-mustard" : "bg-cream";
  return (
    <section className={`border-2 border-ink ${bg} ${className}`}>
      {(title || action) && (
        <div className="flex items-center justify-between gap-3 border-b-2 border-ink px-5 py-3">
          <h2 className="text-2xl font-black leading-none tracking-tight">{title}</h2>
          {action}
        </div>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

const BUTTONS = {
  ink: "bg-ink text-mustard hover:bg-cream hover:text-ink",
  mustard: "bg-mustard text-ink hover:bg-ink hover:text-mustard",
  plain: "bg-cream text-ink hover:bg-ink hover:text-cream",
};

export function Button({ variant = "ink", className = "", ...props }) {
  return (
    <button
      className={`rounded-none border-2 border-ink px-4 py-3 font-black transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${BUTTONS[variant]} ${FOCUS} ${className}`}
      {...props}
    />
  );
}

export const inputClass =
  "w-full rounded-none border-2 border-ink bg-cream px-3 py-3 text-lg font-bold placeholder:font-medium placeholder:text-ink/40 focus:outline-4 focus:outline-ink";

export function Field({ label, children }) {
  return (
    <label className="flex flex-col gap-1.5 text-base font-bold">
      {label}
      {children}
    </label>
  );
}

const NOTICES = { ok: "bg-forest text-cream", err: "bg-tomato text-cream" };

export function Notice({ tone = "ok", children }) {
  return (
    <p
      role={tone === "err" ? "alert" : "status"}
      className={`border-2 border-ink px-3 py-2 font-bold ${NOTICES[tone]}`}
    >
      {children}
    </p>
  );
}

const BADGES = {
  forest: "bg-forest text-cream",
  tomato: "bg-tomato text-cream",
  mustard: "bg-mustard text-ink",
  outline: "bg-cream text-ink",
};

export function Badge({ tone = "outline", children }) {
  return (
    <span className={`inline-block border-2 border-ink px-2 py-0.5 text-sm font-black ${BADGES[tone]}`}>
      {children}
    </span>
  );
}

const CARD_HEAD = {
  cream: "bg-cream",
  mustard: "bg-mustard",
  forest: "bg-forest text-cream",
  tomato: "bg-tomato text-cream",
};

/** Centered single-message card (login states, empty/error states). */
export function StatusCard({ tone = "cream", title, children }) {
  return (
    <Shell center maxWidth="max-w-md">
      <div className="border-2 border-ink bg-cream">
        <h1 className={`border-b-2 border-ink px-5 py-4 text-3xl font-black leading-tight tracking-tight ${CARD_HEAD[tone]}`}>
          {title}
        </h1>
        {children && <div className="p-5 font-bold">{children}</div>}
      </div>
    </Shell>
  );
}
