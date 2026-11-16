# Juara Kelas

> **Juara Kelas** (Indonesian: _"top of the class"_) is an AI-powered daily study coach for high school students. Each evening it generates a timed quiz from the student's own classroom material, emails a one-click link, and adapts tomorrow's plan based on how the student actually performed.

---

## Table of Contents

- [The Name](#the-name)
- [The Problem](#the-problem)
- [The Idea](#the-idea)
- [How It Works](#how-it-works)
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

---

## The Idea

Juara Kelas turns studying into a small, daily loop:

1. **Plan** what to study, based on upcoming exams, past results and teacher or parent notes.
2. **Practice** with a timed multiple-choice quiz each evening, built from the student's own class material.
3. **Review** the explanations for every mistake the same night.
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

1. **Open the magic link.** No password. The link opens a session that lasts until 01:00 WIB, and the app keeps it for the rest of the evening.
2. **See tonight's card.** Subjects, number of questions, open or closed book, and the time window.
3. **Take the quiz.** A 60-minute timer enforced by the server, one question at a time.
4. **Read the explanations.** Each answer comes with step-by-step reasoning, with math rendered through KaTeX.
5. **Preview tomorrow.** Once tonight's quiz is submitted, tomorrow's plan locks so the student can prepare.

### Admin experience

- **Student switcher** and per-student tabs: Today, Calendar, Results, Notes, Materi, Settings.
- **Materi tab** to upload teacher material for a subject chosen from the student's own subject list. Accepts text, Markdown, slides, and PDF, including scanned pages through OCR.
- **Today tab** with the quiz state, the AI plan summary, weak topics, exam scheduling, and a **Jalankan Ulang Job** panel to rerun any daily job for a chosen date.
- **Calendar** showing completed, missed, exam, locked and planned days, with a detail panel for each date.
- **Coaching notes** that feed directly into the AI planner as high-priority input.
- **Telegram alerts** when a quiz is submitted, with score, streak and an AI-written analysis.
- **Telegram commands** `/schedule`, `/status` and `/help` for quick checks from a phone.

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

If a proposal breaks a rule, the error goes back to the model and the agent retries, up to three times. If it still fails, the last valid plan stays in place, so a bad AI response never breaks a student's day.

### Agent 2: the Quiz Generator

- Reads the locked plan entry for the day
- Retrieves the most relevant passages from the student's uploaded material for that subject (see RAG below)
- Generates questions in batches of 10 with Gemini's structured JSON output, so each question has a fixed shape: text, four options, a correct answer and an explanation
- Carries forward the questions already asked, so batches do not repeat themselves
- Shuffles answer options with a system random source, so the correct answer is not predictable by position
- Checks that each answer key matches exactly one option, and rejects the batch if it doesn't

### Insight step: Telegram analysis

When a quiz is submitted, a separate Gemini call reads only the wrong answers and returns a three-part diagnosis:

- **Pattern:** the concept where mistakes cluster
- **Type:** conceptual gap, calculation slip, or misreading the question
- **Next step:** one concrete action for tomorrow

A perfect score skips the AI call entirely.

---

## Retrieval-Augmented Generation (RAG)

Without material, the quiz generator writes questions from the model's general knowledge. That is fine for a broad topic, but it does not match what the student's teacher actually taught. RAG closes that gap: the questions are grounded in the student's own class notes.

### Why retrieval matters here

- **Relevance.** A Biology quiz on the teacher's chapter on photosynthesis uses the teacher's terms, examples and level, not a generic textbook version.
- **Less drift.** The prompt tells the model to stay within the supplied passages, which reduces invented facts.
- **Traceability.** Each chunk keeps its file name and page or slide, so the admin can see where a question came from.
- **No extra product.** The same Gemini key and the same Firestore database serve ingestion and retrieval.

### How it works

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

**Ingestion, step by step**

1. **Choose the subject.** The admin picks it from a dropdown of the student's subjects, so each file is tied to a subject name that the planner also uses.
2. **Extract.** Plain text and Markdown are decoded directly. Slides are read shape by shape, including speaker notes. PDFs use their text layer when present. A page with no text layer is rendered as an image and transcribed by Gemini.
3. **Chunk.** Text is split into overlapping pieces of about 800 characters. The overlap keeps a sentence that crosses a boundary whole in at least one chunk.
4. **Embed.** Each chunk becomes a vector with a Gemini embedding model. Chunks are stored as documents with the text, the vector, and the source location.
5. **Deduplicate.** A hash of the file content is checked first, so uploading the same file twice does not create duplicate chunks or cost.

**Retrieval, step by step**

1. **Build a query** from the day's subject and topics.
2. **Embed the query** with the same model, using a query task type.
3. **Rank** every chunk for that subject by cosine similarity and take the top five.
4. **Prompt.** The chunks are added to the prompt with their source labels, and the model is told to base questions on them.
5. **Fallback.** If a subject has no material, the generator runs exactly as before, and no search is made outside the app. Questions then come from the model's general knowledge.

### Design choices

- **Store text and vectors, not files.** Raw uploads are discarded after extraction. This keeps storage in Firestore's free tier and avoids Cloud Storage billing.
- **Exact subject matching.** Material is linked to a subject through the dropdown rather than fuzzy text matching, so a file is never attached to the wrong subject.
- **Search in the app first.** Cosine search over a subject's chunks is simple and fits a few files per student. Firestore vector search is the next step when the material grows.
- **OCR only where needed.** Text PDFs cost nothing extra. Only pages with no text layer are sent to Gemini, capped per upload.

### Limits to know

- Subjects that the planner uses but that have no material fall back to general knowledge, which may not match the local curriculum.
- The subject list comes from the student's default subject and exam subjects, so a subject with material but no exam or default won't appear in the dropdown until one of those is set.

---

## Event-Driven Architecture

Quiz generation is moving from a scheduled loop to an event-driven flow built on **Google Cloud Pub/Sub**. The aim is reliability and decoupling: each piece of work is an independent message that can be retried on its own, without holding a request open.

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

**How it works**

- **Publish.** The tick and the submit endpoint publish small messages containing only IDs, such as `{"student_id", "quiz_date"}`.
- **Deliver.** Pub/Sub pushes each message to a Cloud Run worker endpoint over HTTPS, with a Google-signed OIDC token from a dedicated invoker service account.
- **Verify.** The worker checks the token's audience and sender before doing any work, and rejects anything else with 401 or 403.
- **Process idempotently.** Pub/Sub delivers at least once, so each message ID is recorded in `processed_events`, and a redelivered message is ignored. Generation also checks for an existing quiz before writing.
- **Retry and dead-letter.** A failed attempt returns 500, so Pub/Sub retries with backoff. After five attempts the message moves to a dead-letter topic, where it can be inspected instead of lost.

**Design decisions**

- **Only background work is queued.** The student's quiz path (start, answer, submit) stays synchronous, because it needs an immediate response and a server-side timer.
- **Feature flags.** `GENERATE_VIA_QUEUE` and `SUBMIT_VIA_QUEUE` switch each path between the queue and the original direct code. Rollback is a single configuration change.
- **Serverless, low cost.** Pub/Sub's free tier covers this volume, so the event bus adds no fixed cost.

**Status**

The worker endpoints, the publisher and the dead-letter setup are deployed. Generation is being moved to the queue first and watched for a full day. Submit moves next, after the Telegram alert has a duplicate guard.

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Client (Firebase Hosting)"]
        UI[React 19 + Vite<br/>Student app and Admin console]
    end

    subgraph GCP["Google Cloud Platform"]
        direction TB
        RUN[Cloud Run<br/>FastAPI + LangGraph]
        SCHED[Cloud Scheduler<br/>Hourly tick, Asia/Jakarta]
        PS[Cloud Pub/Sub<br/>quiz-generate, quiz-submitted, DLQ]
        SM[Secret Manager]
        FS[(Cloud Firestore<br/>juara-kelas)]
        BUILD[Cloud Build]
    end

    subgraph External["External services"]
        GEM[Gemini API<br/>Generation, embedding, OCR]
        SMTP[Gmail SMTP<br/>Magic links and reminders]
        TG[Telegram Bot API<br/>Alerts and commands]
    end

    UI -- "HTTPS /api/*" --> RUN
    SCHED -- "POST /api/cron/tick<br/>X-Cron-Key" --> RUN
    RUN -- publish --> PS
    PS -- "push, OIDC" --> RUN
    RUN --> FS
    RUN --> SM
    RUN --> GEM
    RUN --> SMTP
    RUN <--> TG
    BUILD -. deploys .-> RUN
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
├── pages/                  Start, Home, Quiz, Result, Admin, Admin login
├── components/
│   ├── student/            Pastel theme, dark mode, responsive layout
│   └── admin/              Editorial "riso print" theme, calendar, tabs, materials
├── hooks/                  Data fetching for the dashboard
└── lib/                    API client, date helpers
```

---

## Daily Automation Timeline

Every job runs from a single hourly tick. Each job records its completion per date and student, so a late or repeated tick never sends a duplicate email or regenerates a quiz. A job that is still waiting (for example, an email before its quiz exists) is retried, and failed jobs retry a few times with randomised delays. With the queue enabled, the generate step is handed to Pub/Sub, which retries it independently.

```mermaid
flowchart LR
    A[11.00<br/>Quiz generated] --> B[12.00<br/>Link emailed]
    B --> C[19.00<br/>Evening reminder]
    C --> D[00.00<br/>Midnight reminder]
    D --> E[01.00<br/>Cutoff and re-plan]
```

---

## Technology Stack

| Layer                | Technology                                            | Why                                                        |
| -------------------- | ----------------------------------------------------- | ---------------------------------------------------------- |
| **Frontend**         | React 19, Vite, Tailwind CSS v4                       | Fast builds, utility-first design, two distinct themes     |
| **Math rendering**   | KaTeX                                                 | Clean formulas in questions and explanations               |
| **Routing**          | React Router                                          | Protected admin routes and student flows                   |
| **Backend**          | Python 3.12, FastAPI, Pydantic                        | Typed APIs with automatic validation and docs              |
| **AI orchestration** | LangGraph                                             | Explicit state machines with retry loops                   |
| **AI models**        | Gemini Flash-Lite family, Gemini embeddings           | Structured JSON, embeddings for retrieval, OCR, low cost   |
| **Document parsing** | pypdf, PyMuPDF, python-pptx                           | Text PDFs, page rendering for OCR, slide text              |
| **Event bus**        | Cloud Pub/Sub                                         | Push delivery, retries, dead-letter topic, serverless      |
| **Database**         | Cloud Firestore                                       | Serverless, scales to zero, stores text and vectors        |
| **Compute**          | Cloud Run                                             | Container deployment, scales to zero, no servers to manage |
| **Scheduling**       | Cloud Scheduler                                       | Managed cron in a specific timezone                        |
| **Secrets**          | Secret Manager                                        | No credentials in code or images                           |
| **Build and deploy** | Cloud Build, GitHub Actions                           | Source deploys, CI tests, deploy on push to main           |
| **Identity for CI**  | Workload Identity Federation                          | GitHub deploys to GCP without stored keys                  |
| **Hosting**          | Firebase Hosting                                      | Global CDN, automatic HTTPS, rewrites `/api` to Cloud Run  |
| **Email**            | Gmail SMTP                                            | Magic links and reminders                                  |
| **Alerts**           | Telegram Bot API                                      | Push notifications and admin commands                      |
| **Auth**             | HMAC-signed admin tokens, bearer session tokens, OIDC | Stateless admin access, student sessions, verified pushes  |
| **Testing**          | pytest                                                | Unit tests for guardrail rules, chunking and envelopes     |

---

## Cost Profile

The system is designed to run on free tiers at pilot scale. Costs are estimated from the published free quotas and current Gemini pricing, and should be rechecked against the billing console.

| Component         | What drives the cost                                         | Expected at pilot scale                                                                                          |
| ----------------- | ------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------------- |
| Cloud Run         | Requests and instance time, scales to zero                   | Within free tier                                                                                                 |
| Cloud Pub/Sub     | Messages published and delivered                             | Within free tier. About a few messages per student per day                                                       |
| Firestore         | Reads, writes, storage                                       | Within free tier. Retrieval reads one document per chunk per subject, so a 40-chunk file costs 40 reads per quiz |
| Cloud Scheduler   | Jobs                                                         | One job, within free tier                                                                                        |
| Gemini generation | Tokens per quiz and per planner run                          | Low. Flash-Lite is the lowest-cost stable text model                                                             |
| Gemini embeddings | One call per 50 chunks on upload, one per quiz for the query | Pay once per upload; duplicate uploads are skipped                                                               |
| Gemini OCR        | One call per scanned page, capped per upload                 | Only scanned pages; text PDFs cost nothing extra                                                                 |
| Cloud Storage     | Not used                                                     | $0, raw files are not stored                                                                                     |

**How the design keeps costs low**

- **Pay once per file.** The content hash stops a re-upload from re-embedding the same text.
- **Only scanned pages call OCR.** Text PDFs are read locally with no model call.
- **Bounded uploads.** A 5 MB limit and a page cap per upload keep ingestion predictable.
- **Retrieval is a small read.** Only the top five chunks enter each prompt, so generation input stays small.
- **Lightest model for the job.** Routine generation and OCR use the cheapest stable Flash-Lite model, with a larger model only as fallback.
- **Serverless messaging.** Pub/Sub replaces a broker that would bill while idle.
- **Scale to zero.** Compute and database cost nothing while idle.

---

## Engineering Highlights

- **Timezone correctness.** Quiz windows are defined in Asia/Jakarta. Cookie expiry is converted to UTC before it is sent to the browser.
- **Exactly-once effects.** The cron dispatcher records each job per date and student, and the worker records each message ID. Redelivered or repeated triggers do not duplicate quizzes or emails.
- **Event-driven retries.** Failed background work is retried by Pub/Sub with backoff and dead-lettered after five attempts, instead of being lost with the request.
- **Server-side timing.** The 60-minute limit is enforced with a recorded start time, not the browser clock. Answers and explanations are returned only after submission.
- **Plan integrity.** Locked days are enforced in code, not just in the prompt.
- **Grounded generation.** Retrieved passages are the only source the quiz is told to use, with source labels on each chunk.
- **Bias-resistant answer order.** Options are shuffled after generation, and the answer key is validated against exactly one option.
- **Secure by default.** Admin password login with rate limiting, signed expiring tokens, OIDC-verified worker requests, a secret header for cron, and a chat-ID check for the Telegram bot.
- **Feature-flagged rollout.** New paths sit behind flags that default to off, so each change can be enabled, watched, and rolled back on its own.
- **Graceful degradation.** If Gemini is unavailable, the planner keeps the previous plan, generation falls back to a second model, and the quiz job retries. If the AI summary fails, the Telegram alert still sends with the score. A subject with no material generates as before.
- **Defensive read paths.** Dashboards and summaries tolerate incomplete records, such as a completed quiz with no score, instead of failing the whole page.

---

## Cloud Deployment and CI/CD

```mermaid
flowchart LR
    DEV[Developer] -->|git push main| GH[GitHub Actions]
    GH -->|Workload Identity Federation| GCP[GCP]
    GH --> T[Backend tests<br/>pytest]
    GH --> F[Frontend build<br/>Vite]
    T --> D1[Cloud Build + Cloud Run deploy]
    F --> D2[Firebase Hosting deploy]
    D1 --> RUN[Cloud Run]
    D2 --> HOST[Firebase Hosting]
    HOST -->|/api/** rewrite| RUN
    SCHED[Cloud Scheduler] -->|hourly POST<br/>X-Cron-Key| RUN
    SM[Secret Manager] -.injected at runtime.-> RUN
    RUN --> FS[(Firestore)]
```

**Deployment summary**

- **Pipeline:** on every push, backend tests and the frontend build run. On `main`, both deploy only if the tests pass.
- **Keyless deployment:** GitHub authenticates to Google Cloud through Workload Identity Federation, so no service-account key is stored in the repository.
- **Backend:** built from source with Cloud Build and deployed to Cloud Run, with `--no-cpu-throttling` so background work finishes after a response is sent, and a 1800-second timeout for multi-job ticks and OCR uploads.
- **Frontend:** built with Vite and served from Firebase Hosting, which forwards `/api/**` to Cloud Run. Students and admins share one origin, so session tokens and cookies work without cross-site workarounds.
- **Secrets:** Gemini, SMTP, admin, cron and Telegram credentials live in Secret Manager and are injected at runtime.
- **Messaging:** Pub/Sub topics, push subscriptions, a dead-letter topic and the invoker service account are provisioned with `gcloud`, and the worker's audience is set as a Cloud Run environment variable.
- **Scheduling:** one Cloud Scheduler job calls the hourly tick. Cloud Run scales to zero when idle.

---

## Real-World Pilot

Juara Kelas is in a live pilot with two high school students and one administrator.

**What is being observed**

- Whether daily consistency improves compared with the student's previous study pattern
- Whether open-book and closed-book days produce a visible difference in recall scores
- Whether questions built from uploaded material are rated as more relevant than generic ones
- How often AI proposals pass the guardrails on the first attempt
- Whether the Telegram analysis leads to a concrete change in what the student studies
- Reliability of scheduled jobs, emails and streak logic under real timing
- Whether queued generation delivers every quiz on time, and how often a retry is needed

**What is being adjusted based on what is learned**

- Question counts and time budgets per subject
- Chunk size, overlap and the number of retrieved passages
- How strongly weak topics are prioritised
- Tone and wording of prompts, emails and feedback
- Retry and backoff settings for the queue

**Results**

RAG and the queue are newly deployed, so there are no measured results yet. The first measures will be the share of questions that trace back to an uploaded passage, whether the student's scores on that material improve over the next few weeks, and the on-time delivery rate of queued quiz generation. Small samples mean the findings are directional, not conclusive.

---

## Roadmap

- **Submit on the queue.** Move the post-submit planner and Telegram alert to Pub/Sub, after a `notified_at` guard prevents duplicate alerts.
- **Pending-event recovery.** Record failed publishes so a tick can republish them, so no grade-triggered work is lost.
- **Subject list from the planner.** Lock the planner's subject names to the student's subject list, so every planned subject can have material attached.
- **Firestore vector search.** Move retrieval from in-app cosine search to a native vector index as material grows.
- **Retrieval evaluation.** Measure how often a question is supported by the retrieved passage.
- **Multilingual quizzes.** Indonesian as the base, English for English classes, and Mandarin with Indonesian explanations.
- **Richer visuals.** Diagrams for biology and physics questions.
- **Adaptive difficulty.** Question difficulty adjusted per topic, not per day.
- **Multi-student admin.** Onboarding for more students with per-student plans.

---

## Getting Started

### Prerequisites

- Python 3.12, Node.js 20+
- A Google Cloud project with Firestore, Cloud Run, Scheduler and Pub/Sub enabled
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
npm run dev                   # http://localhost:5173
```

Queue features are off by default. Run locally without Pub/Sub, and the scheduled jobs run directly. To test the worker locally, set `GENERATE_VIA_QUEUE` and publish a message to a Pub/Sub emulator or a test topic.

### Run the tests

```bash
cd backend
pytest tests/ -v
```

### Deploy

Deployment runs automatically through GitHub Actions on every push to `main`. For a manual deploy:

```bash
gcloud run deploy juara-kelas-api --source backend --region asia-southeast2 --no-cpu-throttling --timeout 1800
firebase deploy --only hosting
```

---

## Author

**Bryan Noel** · Software Engineer · Singapore

Open to conversations about Agentic AI systems, retrieval-augmented generation, event-driven cloud architecture, and forward-deployed roles.

---

_Juara Kelas is a personal project built for two students. Learning outcomes are still being measured, and the product changes often as the evidence comes in._
