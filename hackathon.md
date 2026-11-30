# Juara Kelas: Hybrid AI Study Explanations

**#BuildHybridAI 2026 submission · Platform: Web (Chrome)**

**Live app:** https://bryannoels-juara-kelas.web.app
**Demo video:** [YouTube link]
**Repository:** [GitHub link]
**License:** MIT

---

## What it does

Juara Kelas is a daily study coach for high school students in Indonesia. Each evening a student takes a timed quiz built from their own class material. After submitting, a student who gets a question wrong can tap **"Jelaskan kesalahan ini"** and receive a tailored explanation of why their specific answer was wrong, written in Bahasa Indonesia.

The explanation is generated through **Firebase AI Logic hybrid inference**:

- The model runs with `mode: "prefer_on_device"`. If the browser has Gemini Nano, the explanation is produced on the device.
- If not, the same call falls back to a Gemini cloud model through Firebase AI Logic.
- The UI shows **📱 Lokal** or **☁️ Cloud**, based on the path that actually ran.
- If the device is offline and has no local model, the feature shows a clear message and the rest of the page keeps working.

## Why hybrid

Students study at night, on uneven connections, and on whatever device they have. A cloud-only explanation fails offline. An on-device-only one fails on phones without the model. Hybrid inference keeps one code path and picks the best engine at runtime.

## Value proposition

- **For students:** an explanation for the exact mistake they made, not a generic answer key.
- **For parents and teachers:** a study loop where explanations run on the device when possible.
- **For the product:** a fast, low-cost explanation step that needs no backend round trip.

## How Firebase AI Logic is used

| What                                                    | Where                                                |
| ------------------------------------------------------- | ---------------------------------------------------- |
| Firebase app and App Check (reCAPTCHA) setup            | `frontend/src/lib/firebase.js`                       |
| Hybrid model with `prefer_on_device` and cloud fallback | `frontend/src/lib/hybridAI.js` (`explainMistake`)    |
| Button, loading, error and badge UI                     | `frontend/src/pages/ResultPage.jsx` (`ExplainPanel`) |

The call runs in the browser at runtime through `getGenerativeModel` and `generateContent`, every time a student taps the button.

## Architecture

```mermaid
flowchart TB
    subgraph Browser["Student browser (Chrome)"]
        UI[React result page<br/>ResultPage.jsx]
        HY[hybridAI.js<br/>explainMistake]
        NANO[(Gemini Nano<br/>on-device, if installed)]
        UI --> HY
        HY -- prefer on device --> NANO
    end

    subgraph Firebase["Firebase"]
        AIL[Firebase AI Logic<br/>cloud model route]
        APPCHK[App Check<br/>reCAPTCHA verification]
        HOST[Firebase Hosting]
    end

    subgraph GCP["Google Cloud"]
        GEM[Gemini API<br/>Flash-Lite model]
        RUN[Cloud Run<br/>FastAPI backend]
        FS[(Firestore)]
    end

    HOST -- serves app --> UI
    HY -- fallback request --> AIL
    APPCHK -. verifies requests .-> AIL
    AIL --> GEM
    UI -- /api/* --> RUN
    RUN --> FS
```

## User flow

```mermaid
flowchart LR
    A[Student finishes quiz] --> B[Result page<br/>/kuis/hasil]
    B --> C{Answer correct?}
    C -- yes --> D[Explanation only]
    C -- no or skipped --> E["Button: Jelaskan kesalahan ini"]
    E --> F[Hybrid explanation<br/>Firebase AI Logic]
    F --> G{Which path ran?}
    G -- on-device --> H[Badge: Lokal]
    G -- cloud --> I[Badge: Cloud]
    F -- offline and no model --> J[Friendly error message]
    H --> K[Explanation in Bahasa Indonesia]
    I --> K
```

## Hybrid decision

```mermaid
flowchart TD
    A[explainMistake called] --> B["getGenerativeModel<br/>mode: prefer_on_device"]
    B --> C{Gemini Nano<br/>available in browser?}
    C -- yes --> D[Run on device]
    C -- no --> E[Fall back to cloud model<br/>via Firebase AI Logic]
    D --> F["inferenceSource = on_device"]
    E --> G["inferenceSource = cloud"]
    F --> H[UI badge: Lokal]
    G --> I[UI badge: Cloud]
    E --> J{Network reachable?}
    J -- no --> K[Error under button<br/>page keeps working]
```

## Request sequence

```mermaid
sequenceDiagram
    actor S as Student
    participant R as ResultPage
    participant H as hybridAI.js
    participant N as Gemini Nano (device)
    participant A as Firebase AI Logic
    participant G as Gemini cloud

    S->>R: Tap "Jelaskan kesalahan ini"
    R->>H: explainMistake(question, options, answers)
    H->>N: Try on-device (prefer_on_device)
    alt On-device model available
        N-->>H: Explanation text
        H-->>R: { text, path: "Lokal" }
    else Not available
        H->>A: generateContent (cloud route)
        A->>A: App Check token verified
        A->>G: Forward prompt
        G-->>A: Explanation text
        A-->>H: Explanation text
        H-->>R: { text, path: "Cloud" }
    end
    R-->>S: Explanation with badge
```

## Button states

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Loading: tap button
    Loading --> ShowLokal: on-device succeeded
    Loading --> ShowCloud: cloud succeeded
    Loading --> ErrorOffline: no network and no model
    Loading --> ErrorOther: App Check or model error
    ShowLokal --> Loading: tap "Jelaskan lagi"
    ShowCloud --> Loading: tap "Jelaskan lagi"
    ErrorOffline --> Loading: tap again when online
    ErrorOther --> Loading: retry
```

## Deployment

```mermaid
flowchart LR
    DEV[Developer] -->|git push main| GH[GitHub Actions]
    VARS["GitHub Variables<br/>VITE_FIREBASE_* public config"] -.build time.-> GH
    GH --> BUILD["npm run build<br/>Vite"]
    BUILD --> HOST[Firebase Hosting]
    GH -->|Workload Identity Federation| GCP[Google Cloud]
    GCP --> RUN[Cloud Run backend]
    HOST -->|/api/** rewrite| RUN
    SM["Secret Manager<br/>Gemini and backend secrets"] -.runtime.-> RUN
```

## Testing instructions for judges

1. Open https://bryannoels-juara-kelas.web.app and sign in with the demo student link provided in the Devpost testing notes.
2. Open the result page (`/kuis/hasil`) after the demo quiz is complete.
3. Press **"Jelaskan kesalahan ini"** under any wrong answer.
4. Expect an explanation with a **☁️ Cloud** badge. On desktop Chrome with Gemini Nano installed, the badge shows **📱 Lokal**.
5. Optional: turn off the network and press the button again to see the offline message.

No secrets or real student data are included in the repository or the testing notes.

## Existing work versus new work (disclosure)

Juara Kelas existed before the submission period and is used by a live pilot with two students.

**Existing before 11 November 2026:** the quiz platform, daily planner (LangGraph), quiz generation, timed sessions, admin console, RAG material upload, Telegram alerts, and the Pub/Sub backend.

**New during the submission period:**

- Firebase Web SDK setup, App Check configuration, and the AI Logic hybrid helper
- The "Jelaskan kesalahan ini" explanation feature and its result-page UI
- Public-configuration handling in the frontend build (GitHub Variables for the Firebase web config)
- Student calendar, quiz history with pembahasan, and exam topic editing

Only the explanation feature is the hackathon entry. The rest is disclosed as existing context.

## Honesty notes

- The on-device (Lokal) path uses the same SDK call. It was not demonstrated on the lead developer's machine, which lacked disk space for the model. The video shows the cloud path.
- App Check is used for Firebase AI Logic. Debug tokens are for local development only.

## Tech stack

Firebase AI Logic (Web SDK, hybrid inference), Firebase App Check (reCAPTCHA), Firebase Hosting, Gemini API, React 19, Vite, Python FastAPI, LangGraph, Cloud Run, Firestore, Cloud Pub/Sub, GitHub Actions.
