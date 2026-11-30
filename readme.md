# Juara Kelas

> **Juara Kelas** (Indonesian: _"top of the class"_) is an AI-powered daily study coach for high school students. Each evening it generates a timed quiz from the student's own classroom material, emails a one-click link, and adapts tomorrow's plan based on how the student actually performed. Students can also ask for an instant explanation of any mistake, using Firebase AI Logic hybrid inference.

---

## Table of Contents

- [The Name](#the-name)
- [The Problem](#the-problem)
- [The Idea](#the-idea)
- [How It Works](#how-it-works)
- [Hybrid AI Explanations (Firebase AI Logic)](#hybrid-ai-explanations-firebase-ai-logic)
- [Agentic AI Design](#agentic-ai-design)
- [Retrieval-Augmented Generation (RAG)](#retrieval-augmented-generation-rag)
- [Event-Driven Architecture](#event-driven-architecture)
- [System Architecture](#system-architecture)
- [Daily Automation Timeline](#daily-automation-timeline)
- [Technology Stack](#technology-stack)
- [Cost Profile](#cost-profile)
- [Engineering Highlights](#engineering-highlights)
- [Cloud Deployment and CI/CD](#cloud-deployment-and-cicd)
- [Real-World Pilot](#real-world-pilot)
- [Roadmap](#roadmap)
- [Getting Started](#getting-started)

---

## The Name

**Juara Kelas** means _"top of the class"_ in Bahasa Indonesia. It reflects the goal behind the product: not a one-time cram before an exam, but steady daily progress that builds toward the top.

---

## The Problem

Many students study in bursts. They cram the night before an exam, forget most of it a week later, and rarely get honest feedback on what they actually understand. Common gaps:

- **No consistency.** Study happens when pressure peaks, not every day.
- **Late feedback.** Mistakes are discovered at the exam, when it is too late to fix them.
- **Generic practice.** Practice materials are not the ones the student's teacher taught, so drilling them builds the wrong recall.
- **Blind spots in memory.** Students rarely practice recall without notes, so they feel prepared when they are not.
- **Stuck with no explanation.** A written explanation is fixed text, so a student who still doesn't understand it has nowhere to ask.

---

## The Idea

Juara Kelas turns studying into a small, daily loop:

1. **Plan** what to study, based on upcoming exams, past results and teacher or parent notes.
2. **Practice** with a timed multiple-choice quiz each evening, built from the student's own class material.
3. **Review** the explanations for every mistake, and ask for a tailored explanation of any wrong answer.
4. **Adapt** tomorrow's plan automatically.

The method borrows ideas from machine learning and applies them to how a person learns:

| ML concept                 | How Juara Kelas applies it to studying                                                                     |
| -------------------------- | ---------------------------------------------------------------------------------------------------------- |
| **Backpropagation**        | Mistakes flow back into the plan. Wrong answers on a topic bring that topic back the next day.             |
| **Dropout**                | Mixed subjects and varied formats prevent a student from over-fitting to one pattern of study.             |
| **Pruning**                | Topics the student has clearly mastered appear less often, freeing time for weak spots.                    |
| **Reinforcement learning** | Streaks and scores reward consistency. The planner adjusts which patterns work for each student over time. |
| **Open and closed book**   | Open-book days build understanding. Closed-book days measure real recall, the way an exam does.            |

---

## How It Works

```mermaid
flowchart LR
    A[Quiz ready<br/>Planner] --> B[Magic link<br/>Email]
    B --> C[Quiz 60 min<br/>Student]
    C --> D[Results<br/>Student]
    D --> E[Tomorrow locked<br/>AI]
    E --> F[Streak updates<br/>Next day]
```

### Student experience

1. **Open the magic link.** No password. The link opens a session that lasts until 01:00 WIB.
2. **See tonight's card.** Subjects, number of questions, open or closed book, and the time window.
3. **Take the quiz.** A 60-minute timer enforced by the server, one question at a time.
4. **Read the explanations.** Each answer comes with step-by-step reasoning, with math rendered through KaTeX.
5. **Ask for help on a mistake.** On the result page, a wrong answer has a **"Jelaskan kesalahan ini"** button for a tailored explanation (see below).
6. **Review past quizzes.** The calendar and history show past results, with the full pembahasan for missed and completed quizzes.
7. **Preview tomorrow.** Once tonight's quiz is submitted, tomorrow's plan locks so the student can prepare.

### Admin experience

- **Student switcher** and per-student tabs: Today, Calendar, Results, Notes, Materi, Riwayat, Settings.
- **Materi tab** to upload teacher material for a subject chosen from the student's own subject list. Accepts text, Markdown, slides, and PDF, including scanned pages through OCR.
- **Today tab** with the quiz state, the AI plan summary, weak topics, exam scheduling (add, edit, delete), and a **Jalankan Ulang Job** panel.
- **Calendar** showing completed, missed, exam, locked and planned days.
- **Riwayat** to review any student's past quizzes with full pembahasan.
- **Coaching notes** that feed directly into the AI planner as high-priority input.
- **Telegram alerts** when a quiz is submitted, with score, streak and an AI-written analysis.

---

## Hybrid AI Explanations (Firebase AI Logic)

A student who gets a question wrong can tap **"Jelaskan kesalahan ini"**. The app explains why their particular answer was wrong, in Bahasa Indonesia, and shows a badge for the path that answered: **📱 Lokal** (on-device) or **☁️ Cloud**.

This runs in the browser through the **Firebase AI Logic** Web SDK with **hybrid inference**:

- The model is created with `mode: "prefer_on_device"`. If the browser has Gemini Nano, the explanation is generated on the device. Otherwise it falls back to a Gemini cloud model through Firebase AI Logic.
- The badge reads `result.inferenceSource`, so it shows the path that actually ran.
- **App Check** initialises before the AI instance is created, so only the genuine web app can use the model quota.
- When the device is offline and has no local model, the feature shows a clear message and the rest of the result page keeps working.

### Where it lives in the code

| File                                                                     | Role                                                                       |
| ------------------------------------------------------------------------ | -------------------------------------------------------------------------- |
| [`frontend/src/lib/firebase.js`](frontend/src/lib/firebase.js)           | Firebase app, App Check, and the AI Logic instance                         |
| [`frontend/src/lib/hybridAI.js`](frontend/src/lib/hybridAI.js)           | Hybrid model (`prefer_on_device`, cloud fallback) and the explain function |
| [`frontend/src/pages/ResultPage.jsx`](frontend/src/pages/ResultPage.jsx) | The explain button, loading, error and badge UI                            |

### Status

The cloud path is working on the live site. The on-device (Lokal) path is implemented through the same SDK call, and is demonstrated on any desktop Chrome that has the Gemini Nano model installed. On devices without the model, the explanation uses the cloud path automatically.

---

## Agentic AI Design

Juara Kelas uses two LangGraph agents, plus a small insight step, with deterministic guardrails. The AI decides what to teach and what to ask. Plain Python enforces the rules the AI must not break.

### Agent 1: the Study Planner

```mermaid
flowchart LR
    A[Gather context] --> B[Draft 14-day plan<br/>Gemini structured output]
    B --> C{Guardrail<br/>Python rules}
    C -- violations --> B
    C -- passes --> D[Persist plan]
    D --> E[(Firestore)]
```

**Inputs the agent reasons over:**

- Upcoming exams, with topics and days remaining
- The last 21 days of quiz results, including which questions were wrong
- Missed quizzes, which signal overload
- Admin coaching notes, treated as high priority
- The student's default subject and whether it is active
- Days already locked, which the agent must not change

**Decisions the agent makes:**

- Which subjects to study each day (up to two per quiz)
- Open-book or closed-book format, avoiding back-to-back closed-book days for the same subject
- How many questions, within a daily workload budget: about one minute per recall question and two and a half minutes per calculation question, capped at 50 questions
- Difficulty and mode: normal, review, cram or rest
- Topics to revisit, based on weak spots

### Guardrails: where deterministic code wins

The AI proposes; Python disposes. Every proposal is checked before anything is saved:

- The 14 dates match the horizon exactly, with no gaps or duplicates
- Each day has one or two subjects, a valid format and a legal question count
- The estimated workload stays under the daily budget
- Locked days are overwritten by their stored values in code, so the model cannot change them

If a proposal breaks a rule, the error goes back to the model and the agent retries, up to three times. If it still fails, the last valid plan stays in place.

### Agent 2: the Quiz Generator

- Reads the locked plan entry for the day
- Retrieves the most relevant passages from the student's uploaded material for that subject (see RAG below)
- Generates questions in batches of 10 with Gemini's structured JSON output: text, four options, a correct answer and an explanation
- Carries forward the questions already asked, so batches do not repeat themselves
- Shuffles answer options with a system random source, so the correct answer is not predictable by position
- Checks that each answer key matches exactly one option, and rejects the batch if it doesn't

### Insight step: Telegram analysis

When a quiz is submitted, a separate Gemini call reads only the wrong answers and returns a three-part diagnosis: the pattern, the type of mistake, and one next step. A perfect score skips the AI call.

---

## Retrieval-Augmented Generation (RAG)

Without material, the quiz generator writes questions from the model's general knowledge. RAG closes that gap: the questions are grounded in the student's own class notes.

```mermaid
flowchart LR
    subgraph Ingest["Upload (admin)"]
        U[File .txt .md .pptx .pdf] --> X[Extract text<br/>OCR for scanned pages]
        X --> CH[Split into chunks<br/>800 chars, 100 overlap]
        CH --> EM[Embed each chunk<br/>Gemini embedding]
        EM --> FS[(Firestore<br/>text + vector)]
    end

    subgraph Retrieve["Quiz generation"]
        Q[Subject and topics<br/>of the day] --> QE[Embed query]
        QE --> TOP[Top 5 chunks<br/>cosine similarity]
        FS --> TOP
        TOP --> P[Prompt with sources]
        P --> G[Gemini writes questions<br/>from the sources]
    end
```

**Ingestion**

1. **Choose the subject** from a dropdown of the student's subjects.
2. **Extract.** Text and Markdown are decoded directly. Slides include speaker notes. PDFs use their text layer, and scanned pages are transcribed by Gemini.
3. **Chunk** into overlapping pieces of about 800 characters.
4. **Embed** each chunk with a Gemini embedding model and store the text, vector and source location.
5. **Deduplicate** by content hash, so re-uploads cost nothing.

**Retrieval**

1. Build a query from the day's subject and topics.
2. Embed the query and rank the subject's chunks by cosine similarity.
3. Add the top five chunks to the prompt with their source labels.
4. If a subject has no material, the generator falls back to general knowledge.

### Design choices

- **Store text and vectors, not files.** Raw uploads are discarded after extraction.
- **Exact subject matching** through the dropdown, so a file is never attached to the wrong subject.
- **Cosine search in the app** for a few files per student. Firestore vector search is the next step as material grows.

---

## Event-Driven Architecture

Background work is moving to **Google Cloud Pub/Sub**, so each piece of work is an independent message that can be retried without holding a request open.

```mermaid
flowchart LR
    TICK[Hourly tick<br/>Cloud Scheduler] -->|publish per student| T1[(quiz-generate)]
    SUB[Quiz submitted<br/>student action] -->|publish| T2[(quiz-submitted)]
    T1 -->|push, OIDC token| W1[/api/worker/generate/]
    T2 -->|push, OIDC token| W2[/api/worker/quiz-submitted/]
    W1 --> FS[(Firestore)]
    W2 --> FS
    W2 --> TG[Telegram alert]
    T1 -. failed 5 times .-> DLQ[(juara-dlq)]
    T2 -. failed 5 times .-> DLQ
```

- **Publish** small messages containing only IDs.
- **Deliver** by push to a Cloud Run worker, with a Google-signed OIDC token from a dedicated invoker service account.
- **Verify** the token's audience and sender before any work.
- **Process idempotently.** Each message ID is recorded, so redeliveries are ignored.
- **Retry and dead-letter.** Failures retry with backoff, then move to a dead-letter topic instead of being lost.

**Design decisions:** only background work is queued. The student's quiz path stays synchronous, because it needs an immediate response and a server-side timer. Feature flags (`GENERATE_VIA_QUEUE`, `SUBMIT_VIA_QUEUE`) switch each path, so rollback is one configuration change.

**Status:** the worker, publisher and dead-letter setup are deployed. Generation is being moved to the queue first and monitored.

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Client (Firebase Hosting)"]
        UI[React 19 + Vite<br/>Student app and Admin console]
        AI[Firebase AI Logic<br/>hybrid explanations]
    end

    subgraph GCP["Google Cloud Platform"]
        direction TB
        RUN[Cloud Run<br/>FastAPI + LangGraph]
        SCHED[Cloud Scheduler<br/>Hourly tick, Asia/Jakarta]
        PS[Cloud Pub/Sub<br/>quiz-generate, quiz-submitted, DLQ]
        SM[Secret Manager]
        FS[(Cloud Firestore<br/>juara-kelas)]
        APPCHK[App Check]
    end

    subgraph External["External services"]
        GEM[Gemini API<br/>Generation, embedding, OCR]
        SMTP[Gmail SMTP<br/>Magic links and reminders]
        TG[Telegram Bot API<br/>Alerts and commands]
    end

    UI -- "HTTPS /api/*" --> RUN
    UI -- "hybrid prompt" --> AI
    AI -- "on-device or cloud" --> GEM
    APPCHK -. verifies .-> AI
    SCHED -- "POST /api/cron/tick<br/>X-Cron-Key" --> RUN
    RUN -- publish --> PS
    PS -- "push, OIDC" --> RUN
    RUN --> FS
    RUN --> SM
    RUN --> GEM
    RUN --> SMTP
    RUN <--> TG
```

### Backend structure

```
backend/
├── main.py                 App factory, CORS, router registration
├── config.py               Settings, timezone, quiz timing, feature flags
├── db.py                   Firebase initialisation
├── security.py             Admin tokens, student sessions, OIDC check, rate limiting
├── schemas.py              API models and AI output schemas
├── agents/
│   ├── planner.py          LangGraph: gather → draft → guardrail → persist
│   ├── guardrail.py        Deterministic rules (no AI)
│   └── quiz_generator.py   Retrieval, generation, option shuffling
├── services/               Repository, grading, email, Gemini, insights, Telegram
│   ├── materials.py        Extraction, OCR, chunking, embeddings, cosine search
│   └── queue.py            Pub/Sub publisher and envelope decoding
├── cron/
│   ├── dispatcher.py       Runs due jobs once, with retries; publishes when queued
│   └── jobs.py             Generate, email, remind, cutoff
├── routers/                Student, admin, cron, Telegram and worker endpoints
└── tests/                  Deterministic tests for guardrail, chunking and envelopes
```

### Frontend structure

```
frontend/src/
├── pages/                  Start, Home, Quiz, Result, History, Admin, Admin login
├── components/
│   ├── student/            Pastel theme, dark mode, calendar, responsive layout
│   └── admin/              Editorial "riso print" theme, calendar, tabs, materials, history
├── hooks/                  Data fetching for the dashboard
└── lib/
    ├── api.js              Backend API client
    ├── firebase.js         Firebase, App Check and AI Logic setup
    └── hybridAI.js         Hybrid explanation helper
```

---

## Daily Automation Timeline

Every job runs from a single hourly tick. Each job records its completion per date and student, so a late or repeated tick never sends a duplicate email or regenerates a quiz. Failed jobs retry with randomised delays, and with the queue enabled the generate step is handed to Pub/Sub.

```mermaid
flowchart LR
    A[11.00<br/>Quiz generated] --> B[12.00<br/>Link emailed]
    B --> C[19.00<br/>Evening reminder]
    C --> D[00.00<br/>Midnight reminder]
    D --> E[01.00<br/>Cutoff and re-plan]
```

---

## Technology Stack

| Layer                | Technology                                                       | Why                                                         |
| -------------------- | ---------------------------------------------------------------- | ----------------------------------------------------------- |
| **Frontend**         | React 19, Vite, Tailwind CSS v4                                  | Fast builds, utility-first design, two distinct themes      |
| **On-device AI**     | Firebase AI Logic hybrid inference (Gemini Nano)                 | Explanations on the device when the model is present        |
| **Cloud AI SDK**     | Firebase AI Logic Web SDK, App Check (reCAPTCHA)                 | Browser-side Gemini calls protected by App Check            |
| **Math rendering**   | KaTeX                                                            | Clean formulas in questions and explanations                |
| **Routing**          | React Router                                                     | Protected admin routes and student flows                    |
| **Backend**          | Python 3.12, FastAPI, Pydantic                                   | Typed APIs with automatic validation and docs               |
| **AI orchestration** | LangGraph                                                        | Explicit state machines with retry loops                    |
| **AI models**        | Gemini Flash-Lite family, Gemini embeddings                      | Structured JSON, embeddings for retrieval, OCR, low cost    |
| **Document parsing** | pypdf, PyMuPDF, python-pptx                                      | Text PDFs, page rendering for OCR, slide text               |
| **Event bus**        | Cloud Pub/Sub                                                    | Push delivery, retries, dead-letter topic, serverless       |
| **Database**         | Cloud Firestore                                                  | Serverless, scales to zero, stores text and vectors         |
| **Compute**          | Cloud Run                                                        | Container deployment, scales to zero                        |
| **Scheduling**       | Cloud Scheduler                                                  | Managed cron in a specific timezone                         |
| **Secrets**          | Secret Manager, GitHub Variables for public config               | No credentials in code or images                            |
| **Build and deploy** | Cloud Build, GitHub Actions                                      | Source deploys, CI tests, deploy on push to main            |
| **Identity for CI**  | Workload Identity Federation                                     | GitHub deploys to GCP without stored keys                   |
| **Hosting**          | Firebase Hosting                                                 | Global CDN, automatic HTTPS, rewrites `/api` to Cloud Run   |
| **Email**            | Gmail SMTP                                                       | Magic links and reminders                                   |
| **Alerts**           | Telegram Bot API                                                 | Push notifications and admin commands                       |
| **Auth**             | HMAC-signed admin tokens, bearer session tokens, OIDC, App Check | Stateless admin access, student sessions, verified requests |
| **Testing**          | pytest                                                           | Unit tests for guardrail rules, chunking and envelopes      |

---

## Cost Profile

The system is designed to run on free tiers at pilot scale. Costs are estimates and should be rechecked against the billing console.

| Component         | What drives the cost                                         | Expected at pilot scale                              |
| ----------------- | ------------------------------------------------------------ | ---------------------------------------------------- |
| Cloud Run         | Requests and instance time, scales to zero                   | Within free tier                                     |
| Cloud Pub/Sub     | Messages published and delivered                             | Within free tier                                     |
| Firestore         | Reads, writes, storage                                       | Within free tier                                     |
| Cloud Scheduler   | Jobs                                                         | One job, within free tier                            |
| Gemini generation | Tokens per quiz, planner run and explanation                 | Low. Flash-Lite is the lowest-cost stable text model |
| Gemini embeddings | One call per 50 chunks on upload, one per quiz for the query | Pay once per upload; duplicate uploads are skipped   |
| Gemini OCR        | One call per scanned page, capped per upload                 | Only scanned pages                                   |
| Explanations      | One short call per tapped mistake, through Firebase AI Logic | Negligible at pilot scale                            |
| Cloud Storage     | Not used                                                     | $0, raw files are not stored                         |

Note: Gemini billing for Firebase AI Logic requires an active billing account on the project that runs the calls.

---

## Engineering Highlights

- **Timezone correctness.** Quiz windows are defined in Asia/Jakarta. Cookie expiry is converted to UTC before it is sent to the browser.
- **Exactly-once effects.** The cron dispatcher records each job per date and student, and the worker records each message ID.
- **Event-driven retries.** Failed background work is retried by Pub/Sub and dead-lettered after five attempts.
- **Server-side timing.** The 60-minute limit is enforced with a recorded start time, not the browser clock.
- **Plan integrity.** Locked days are enforced in code, not just in the prompt.
- **Grounded generation.** Retrieved passages are the only source the quiz is told to use.
- **Bias-resistant answer order.** Options are shuffled after generation, and the answer key is validated.
- **Hybrid inference.** One model call chooses on-device or cloud at runtime, and the UI reports which path ran.
- **Layered AI protection.** App Check guards browser-side model calls; backend secrets stay in Secret Manager.
- **Secure by default.** Signed expiring tokens, OIDC-verified worker requests, a secret header for cron, and a chat-ID check for Telegram.
- **Feature-flagged rollout.** New paths sit behind flags that default to off.
- **Graceful degradation.** If the cloud model is unreachable, the explanation shows a clear message and the page keeps working.

---

## Cloud Deployment and CI/CD

```mermaid
flowchart LR
    DEV[Developer] -->|git push main| GH[GitHub Actions]
    GH -->|Workload Identity Federation| GCP[GCP]
    GH --> T[Backend tests<br/>pytest]
    GH --> F[Frontend build<br/>Vite with public config]
    T --> D1[Cloud Build + Cloud Run deploy]
    F --> D2[Firebase Hosting deploy]
    D1 --> RUN[Cloud Run]
    D2 --> HOST[Firebase Hosting]
    HOST -->|/api/** rewrite| RUN
    SCHED[Cloud Scheduler] -->|hourly POST<br/>X-Cron-Key| RUN
    SM[Secret Manager] -.injected at runtime.-> RUN
    RUN --> FS[(Firestore)]
```

- **Pipeline:** tests and the frontend build run on every push; deploys run only on `main` after they pass.
- **Keyless deployment:** GitHub authenticates through Workload Identity Federation, so no service-account key is stored.
- **Public configuration:** Firebase web config and the reCAPTCHA site key are GitHub Variables, injected at build time. They are public by design; protection comes from App Check and quotas.
- **Secrets:** Gemini, SMTP, admin, cron and Telegram credentials live in Secret Manager.
- **Backend:** Cloud Run with `--no-cpu-throttling` and a 1800-second timeout.
- **Frontend:** Firebase Hosting, forwarding `/api/**` to Cloud Run on the same origin.

---

## Real-World Pilot

Juara Kelas is in a live pilot with two high school students and one administrator.

**What is being observed**

- Whether daily consistency improves compared with the student's previous study pattern
- Whether open-book and closed-book days produce a visible difference in recall scores
- Whether questions built from uploaded material are rated as more relevant than generic ones
- How often students ask for an explanation, and whether it leads to a correct retry
- Reliability of scheduled jobs, emails and streak logic under real timing

**Results**

The pilot is new, so there are no measured results yet. Small samples mean any findings will be directional, not conclusive.

---

## Roadmap

- **On-device hybrid by default.** Test the Lokal path on more devices, and cache explanations per question.
- **Submit on the queue.** Move the post-submit planner and Telegram alert to Pub/Sub, after a duplicate-alert guard.
- **Pending-event recovery.** Republish failed publishes so no grade-triggered work is lost.
- **Firestore vector search.** Move retrieval to a native vector index as material grows.
- **Multilingual quizzes.** Indonesian base, English for English classes, and Mandarin with Indonesian explanations.
- **Adaptive difficulty.** Question difficulty adjusted per topic, not per day.

---

## Getting Started

### Prerequisites

- Python 3.12, Node.js 20+
- A Google Cloud project with Firestore, Cloud Run, Scheduler and Pub/Sub enabled
- A Firebase project with AI Logic and App Check enabled
- A Gemini API key, a Gmail app password and a Telegram bot token

### Run locally

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # fill in your keys
uvicorn main:app --reload --port 8000

# Frontend
cd frontend
npm install
cp .env.example .env.local    # fill in the VITE_FIREBASE_* values
npm run dev                   # http://localhost:5173
```

Queue features are off by default. Never commit `.env`, `.env.local` or `serviceAccountKey.json`.

### Run the tests

```bash
cd backend
pytest tests/ -v
```

### Deploy

Deployment runs automatically through GitHub Actions on every push to `main`. For a manual deploy:

```bash
gcloud run deploy juara-kelas-api --source backend --region asia-southeast2 --no-cpu-throttling --timeout 1800
cd frontend && npm run build && firebase deploy --only hosting
```

---

## License

Released under the MIT License. See [LICENSE](LICENSE).

---

## Author

**Bryan Noel** · Software Engineer · Singapore

Open to conversations about Agentic AI systems, retrieval-augmented generation, Firebase AI Logic, event-driven cloud architecture, and forward-deployed roles.

---

_Juara Kelas is a personal project built for two students. Learning outcomes are still being measured, and the product changes often as the evidence comes in._
