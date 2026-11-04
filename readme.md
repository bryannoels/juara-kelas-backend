# Juara Kelas

> **Juara Kelas** (Indonesian: _"top of the class"_) is an AI-powered daily study coach for high school students. Each evening it generates a timed quiz, emails a one-click link, and adapts tomorrow's plan based on how the student actually performed.

---

## Table of Contents

- [The Name](#the-name)
- [The Problem](#the-problem)
- [The Idea](#the-idea)
- [How It Works](#how-it-works)
- [Agentic AI Design](#agentic-ai-design)
- [System Architecture](#system-architecture)
- [Daily Automation Timeline](#daily-automation-timeline)
- [Technology Stack](#technology-stack)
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
- **One-size-fits-all.** Practice materials do not adjust to what the student got wrong yesterday.
- **Blind spots in memory.** Students rarely practice recall without notes, so they feel prepared when they are not.

---

## The Idea

Juara Kelas turns studying into a small, daily loop:

1. **Plan** what to study, based on upcoming exams, past results and teacher or parent notes.
2. **Practice** with a timed multiple-choice quiz each evening.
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

1. **Open the magic link.** No password. The link creates a session that lasts until 01:00.
2. **See tonight's card.** Subjects, number of questions, open or closed book, and the time window.
3. **Take the quiz.** A 60-minute timer enforced by the server, one question at a time.
4. **Read the explanations.** Each answer comes with step-by-step reasoning, with math rendered through KaTeX.
5. **Preview tomorrow.** Once tonight's quiz is submitted, tomorrow's plan locks so the student can prepare.

### Admin experience

- **Student switcher** and per-student tabs: Today, Calendar, Results, Notes, Settings.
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
- Generates questions in batches of 10 with Gemini's structured JSON output, so each question has a fixed shape: text, four options, a correct answer and an explanation
- Carries forward the questions already asked, so batches do not repeat themselves
- Checks that each answer key matches one of the options

### Insight step: Telegram analysis

When a quiz is submitted, a separate Gemini call reads only the wrong answers and returns a three-part diagnosis:

- **Pattern:** the concept where mistakes cluster
- **Type:** conceptual gap, calculation slip, or misreading the question
- **Next step:** one concrete action for tomorrow

A perfect score skips the AI call entirely.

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
        SM[Secret Manager]
        FS[(Cloud Firestore<br/>juara-kelas)]
        BUILD[Cloud Build]
    end

    subgraph External["External services"]
        GEM[Gemini API<br/>Structured output]
        SMTP[Gmail SMTP<br/>Magic links and reminders]
        TG[Telegram Bot API<br/>Alerts and commands]
    end

    UI -- "HTTPS /api/*" --> RUN
    SCHED -- "POST /api/cron/tick<br/>X-Cron-Key" --> RUN
    RUN --> FS
    RUN --> SM
    RUN --> GEM
    RUN --> SMTP
    RUN <--> TG
    BUILD -. deploys .-> RUN
```

### Backend structure

backend/
├── main.py App factory, CORS, router registration
├── config.py Settings, timezone, quiz timing rules
├── db.py Firebase initialisation
├── security.py Admin tokens, student sessions, rate limiting
├── schemas.py API models and AI output schemas
├── agents/
│ ├── planner.py LangGraph: gather → draft → guardrail → persist
│ ├── guardrail.py Deterministic rules (no AI)
│ └── quiz_generator.py
├── services/ Repository, grading, email, Gemini, insights, Telegram
├── cron/
│ ├── dispatcher.py Runs due jobs once, with catch-up
│ └── jobs.py Generate, email, remind, cutoff
├── routers/ Student, admin, cron and Telegram endpoints
└── tests/ Deterministic tests for the guardrail

### Frontend structure

frontend/src/
├── pages/ Start, Home, Quiz, Result, Admin, Admin login
├── components/
│ ├── student/ Pastel theme, dark mode, responsive layout
│ └── admin/ Editorial “riso print” theme, calendar, tabs
├── hooks/ Data fetching for the dashboard
└── lib/ API client, date helpers

---

## Daily Automation Timeline

Every job runs from a single hourly tick. Each job records its completion per date and student, so a late or repeated tick never sends a duplicate email or regenerates a quiz. A job that is still waiting (for example, an email before its quiz exists) is retried on the next tick.

```mermaid
timeline
    title One day in Juara Kelas (Asia/Jakarta)
    13.00 : Tonight's quiz is generated and locked
    14.00 : Magic link emailed, quiz window opens
    19.00 : Evening reminder for students who have not opened the quiz
    00.00 : Midnight warning for students who are still stuck
    01.00 : Window closes, missed quizzes reset the streak, planner re-runs
```

---

## Technology Stack

| Layer                | Technology                                         | Why                                                        |
| -------------------- | -------------------------------------------------- | ---------------------------------------------------------- |
| **Frontend**         | React 19, Vite, Tailwind CSS v4                    | Fast builds, utility-first design, two distinct themes     |
| **Math rendering**   | KaTeX                                              | Clean formulas in questions and explanations               |
| **Routing**          | React Router                                       | Protected admin routes and student flows                   |
| **Backend**          | Python 3.12, FastAPI, Pydantic                     | Typed APIs with automatic validation and docs              |
| **AI orchestration** | LangGraph                                          | Explicit state machines with retry loops                   |
| **AI model**         | Google Gemini (Flash family)                       | Structured JSON output, low cost                           |
| **Database**         | Cloud Firestore                                    | Serverless, scales to zero                                 |
| **Compute**          | Cloud Run                                          | Container deployment, scales to zero, no servers to manage |
| **Scheduling**       | Cloud Scheduler                                    | Managed cron in a specific timezone                        |
| **Secrets**          | Secret Manager                                     | No credentials in code or images                           |
| **Build and deploy** | Cloud Build, GitHub Actions                        | Source deploys, CI tests, deploy on push to main           |
| **Identity for CI**  | Workload Identity Federation                       | GitHub deploys to GCP without stored keys                  |
| **Hosting**          | Firebase Hosting                                   | Global CDN, automatic HTTPS, rewrites `/api` to Cloud Run  |
| **Email**            | Gmail SMTP                                         | Magic links and reminders                                  |
| **Alerts**           | Telegram Bot API                                   | Push notifications and admin commands                      |
| **Auth**             | HMAC-signed admin tokens, httpOnly session cookies | Stateless admin access, secure student sessions            |
| **Testing**          | pytest                                             | Unit tests for the guardrail rules                         |

### Skills demonstrated

- **Software engineering:** layered architecture, separation of concerns, typed APIs, idempotent background jobs, unit-tested business rules.
- **Agentic AI:** multi-step LangGraph workflows, structured output contracts, self-correcting retry loops, deterministic guardrails around probabilistic models, prompt design for pedagogy.
- **Cloud and deployment (GCP):** Cloud Run, Firestore, Cloud Scheduler, Secret Manager, Cloud Build, Firebase Hosting, IAM service accounts with least privilege, Workload Identity Federation, timezone-aware scheduling.
- **DevOps:** GitHub Actions pipelines with test and build gates, keyless deployment, environment-based configuration.
- **Forward-deployed engineering:** shipped to a live user, configured cloud infrastructure end to end, debugged production issues across cookies, timezones, webhooks, quota limits and CI permissions, and iterated on feedback from real use.
- **Product thinking:** translated learning science into system behaviour, designed for two real students and one admin, and kept the scope small enough to run on free tiers.

---

## Engineering Highlights

- **Timezone correctness.** Quiz windows are defined in Asia/Jakarta. Cookie expiry is converted to UTC before it is sent to the browser.
- **Exactly-once background work.** The cron dispatcher records each job per date and student, retries jobs that are waiting on data, and catches up after missed ticks.
- **Server-side timing.** The 60-minute limit is enforced with a recorded start time, not the browser clock. Answers and explanations are returned only after submission.
- **Plan integrity.** Locked days are enforced in code, not just in the prompt.
- **Secure by default.** Admin password login with rate limiting, signed expiring tokens, httpOnly cookies, a secret header for cron, and a chat-ID check for the Telegram bot.
- **Graceful degradation.** If Gemini is unavailable, the planner keeps the previous plan and the quiz job retries on the next tick. If the AI summary fails, the Telegram alert still sends with the score.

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
- **Backend:** built from source with Cloud Build and deployed to Cloud Run, with `--no-cpu-throttling` so the background planner finishes after a response is sent.
- **Frontend:** built with Vite and served from Firebase Hosting, which forwards `/api/**` to Cloud Run. Students and admins share one origin, so session cookies work without cross-site workarounds.
- **Secrets:** Gemini, SMTP, admin, cron and Telegram credentials live in Secret Manager and are injected at runtime.
- **Scheduling:** one Cloud Scheduler job calls the hourly tick. Cloud Run scales to zero when idle.

---

## Real-World Pilot

Juara Kelas is in a live pilot with two high school students and one administrator.

**What is being observed**

- Whether daily consistency improves compared with the student's previous study pattern
- Whether open-book and closed-book days produce a visible difference in recall scores
- How often AI proposals pass the guardrails on the first attempt
- Whether the Telegram analysis leads to a concrete change in what the student studies
- Reliability of scheduled jobs, emails and streak logic under real timing

**What is being adjusted based on what is learned**

- Question counts and time budgets per subject
- How strongly weak topics are prioritised
- Tone and wording of prompts, emails and feedback
- The balance between open-book and closed-book difficulty

Early results will be shared once there is enough data to be meaningful. Small samples mean the findings are directional, not conclusive.

---

## Roadmap

- **Document uploads.** Teachers' slides and notes turned into quiz material, with text extraction stored in Firestore.
- **Multilingual quizzes.** Indonesian as the base, English for English classes, and Mandarin with Indonesian explanations.
- **Richer visuals.** Diagrams for biology and physics questions.
- **Adaptive difficulty.** Question difficulty adjusted per topic, not per day.
- **Multi-student admin.** Onboarding for more students with per-student plans.

---

## Getting Started

### Prerequisites

- Python 3.12, Node.js 20+
- A Google Cloud project with Firestore, Cloud Run and Scheduler enabled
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

### Run the tests

```bash
cd backend
pytest tests/ -v
```

### Deploy

Deployment runs automatically through GitHub Actions on every push to `main`. For a manual deploy:

```bash
gcloud run deploy juara-kelas-api --source backend --region asia-southeast2 --no-cpu-throttling --timeout 900
firebase deploy --only hosting
```

---

## Author

**Bryan Noel** · Software Engineer · Singapore

Open to conversations about Agentic AI systems, cloud-native product engineering, and forward-deployed roles.

---

_Juara Kelas is a personal project built for two students. Learning outcomes are still being measured, and the product changes often as the evidence comes in._
