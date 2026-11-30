# Juara Kelas: Hybrid AI Study Explanations

**#BuildHybridAI 2026 Submission**  
**Platform:** Web (Google Chrome)  
**License:** MIT

- **Live application:** https://bryannoels-juara-kelas.web.app
- **Demo video:** [YouTube link]
- **Source code:** [GitHub repository link]

---

## 1. Overview

Juara Kelas is an AI-powered daily study coach designed for high school students in Indonesia.

Students complete timed quizzes generated from their own class materials. When they answer a question incorrectly or leave it unanswered, they can request a personalized explanation by selecting **"Jelaskan kesalahan ini"** (Explain this mistake).

Rather than providing a generic answer key, Juara Kelas uses AI to explain the student's specific mistake, demonstrate the correct approach, and offer guidance to help them understand the underlying concept.

The submission focuses on one feature: **hybrid AI-powered mistake explanations using Firebase AI Logic.**

The application uses Firebase AI Logic's hybrid inference capability with `mode: "prefer_on_device"`. It attempts on-device inference when supported and falls back to a cloud model when necessary.

## 2. The Problem

Students often study under inconsistent internet conditions, particularly when accessing learning materials outside school.

Traditional AI-powered learning applications frequently depend on cloud inference. This creates several limitations:

- Students cannot access AI explanations when they are offline.
- Cloud inference introduces network dependency and additional latency.
- Students using devices without supported on-device models may have limited access to local AI features.

At the same time, generic answer keys do not necessarily help students understand why their individual answers were incorrect.

Juara Kelas addresses both challenges by combining personalized AI explanations with hybrid inference.

## 3. The Solution: Hybrid AI Inference

Every time a student requests an explanation, the application invokes Firebase AI Logic through a shared frontend helper.

The model is configured with:

```javascript
mode: "prefer_on_device";
```

The runtime selects the appropriate inference path:

**On-device inference**

- When Gemini Nano is available and supported in the browser, the explanation can be generated locally.
- The application identifies this path and displays a **📱 Lokal** badge.

**Cloud inference**

- When on-device inference is unavailable, Firebase AI Logic can route the request to the configured Gemini cloud model.
- The application displays a **☁️ Cloud** badge.

**Offline without an available local model**

- If neither inference path can complete the request, the application displays an error message.
- The student can continue using the rest of the application.

Both successful paths return an explanation in Bahasa Indonesia.

## 4. Why Hybrid Inference?

The goal is to make personalized learning assistance more accessible across different devices and network conditions.

| Approach          | Limitation                                   |
| ----------------- | -------------------------------------------- |
| Cloud-only AI     | Requires network connectivity                |
| On-device-only AI | Depends on device and model availability     |
| Hybrid inference  | Uses the available inference path at runtime |

Hybrid inference provides a single application-level integration while allowing the underlying inference environment to determine which execution path is available.

This approach is particularly relevant for students who use different devices and have inconsistent internet access.

## 5. Value Proposition

**For students**

- Personalized explanations based on their actual answers.
- Step-by-step guidance instead of simply revealing the correct answer.
- Potential access to explanations through on-device inference.

**For parents and teachers**

- Supports a learning process focused on understanding mistakes.
- Encourages students to review and learn from incorrect answers.
- Demonstrates how on-device AI can support more accessible educational experiences.

**For the platform**

- One hybrid inference integration.
- No separate application-level implementation for local and cloud inference.
- AI explanation requests can run directly from the browser without an additional application-backend round trip.

## 6. How Firebase AI Logic Is Used

Firebase AI Logic is integrated directly into the React frontend.

| Component                                       | Implementation                                        |
| ----------------------------------------------- | ----------------------------------------------------- |
| Firebase initialization and App Check           | `frontend/src/lib/firebase.js`                        |
| Hybrid model configuration                      | `frontend/src/lib/hybridAI.js`                        |
| Personalized explanation generation             | `explainMistake()` in `hybridAI.js`                   |
| Loading, error, and inference-source indicators | `ExplainPanel` in `frontend/src/pages/ResultPage.jsx` |

The browser invokes `getGenerativeModel` and `generateContent` when a student requests an explanation.

The configured inference mode is `prefer_on_device`, allowing Firebase AI Logic to use the supported on-device or cloud inference path.

Firebase App Check with reCAPTCHA is configured to help verify requests to Firebase AI Logic.

## 7. Architecture

The application separates the student-facing experience, hybrid AI inference, and backend services.

```mermaid
flowchart TB
    subgraph Browser["Student Browser (Chrome)"]
        UI["React Result Page"]
        HY["hybridAI.js"]
        NANO[("Gemini Nano<br/>On-device, if available")]
        UI --> HY
        HY -->|"prefer_on_device"| NANO
    end

    subgraph Firebase["Firebase"]
        AIL["Firebase AI Logic"]
        APPCHK["App Check<br/>reCAPTCHA"]
        HOST["Firebase Hosting"]
    end

    subgraph GCP["Google Cloud"]
        GEM["Gemini Cloud Model<br/>Flash-Lite"]
        RUN["Cloud Run<br/>FastAPI Backend"]
        FS[("Firestore")]
    end

    HOST -->|"Serves application"| UI
    HY -->|"Cloud fallback"| AIL
    APPCHK -.->|"Request verification"| AIL
    AIL --> GEM
    UI -->|"/api/*"| RUN
    RUN --> FS
```

The hybrid explanation feature runs in the browser. The existing FastAPI backend remains responsible for the application's other services, including student data and quiz functionality.

## 8. Student Experience

The workflow is designed to make reviewing mistakes a natural part of completing a quiz.

```mermaid
flowchart LR
    A["Student completes quiz"] --> B["Result page"]
    B --> C{"Answer correct?"}
    C -->|"Yes"| D["Review correct answer"]
    C -->|"No or unanswered"| E["Request AI explanation"]
    E --> F["Firebase AI Logic"]
    F --> G{"Inference path"}
    G -->|"On-device"| H["📱 Lokal"]
    G -->|"Cloud"| I["☁️ Cloud"]
    H --> J["Explanation in Bahasa Indonesia"]
    I --> J
    F --> K["Error message if inference fails"]
```

A student can request an explanation for an incorrect or unanswered question. The explanation considers:

- The original question.
- Available answer choices.
- The student's submitted answer.
- The correct answer.

The AI then explains the mistake and provides a short, structured solution.

## 9. Hybrid Inference Decision Flow

The following diagram illustrates the intended runtime behavior.

```mermaid
flowchart TD
    A["Student requests explanation"] --> B["getGenerativeModel"]
    B --> C["mode: prefer_on_device"]
    C --> D{"On-device inference available?"}
    D -->|"Yes"| E["Generate locally"]
    D -->|"No"| F["Use cloud inference"]
    E --> G["inferenceSource: on_device"]
    F --> H["inferenceSource: cloud"]
    G --> I["Display Lokal badge"]
    H --> J["Display Cloud badge"]
    F --> K{"Cloud request succeeds?"}
    K -->|"No"| L["Display error and allow retry"]
```

The application uses the inference source returned by the execution path to determine which badge to display.

This makes the indicator meaningful: it reflects the path that actually completed the request rather than simply showing the configured preference.

## 10. Request Sequence

```mermaid
sequenceDiagram
    actor S as Student
    participant R as ResultPage
    participant H as hybridAI.js
    participant N as Gemini Nano
    participant A as Firebase AI Logic
    participant G as Gemini Cloud Model

    S->>R: Tap "Jelaskan kesalahan ini"
    R->>H: explainMistake(question, options, answers)
    H->>N: Attempt on-device inference

    alt On-device inference succeeds
        N-->>H: Explanation text
        H-->>R: Explanation and on-device source
    else On-device inference unavailable
        H->>A: Cloud fallback request
        A->>A: Verify App Check
        A->>G: Forward prompt
        G-->>A: Explanation text
        A-->>H: Explanation text
        H-->>R: Explanation and cloud source
    end

    R-->>S: Display explanation and source badge
```

## 11. User Interface States

The explanation component supports the following states:

| State             | User experience                                          |
| ----------------- | -------------------------------------------------------- |
| Idle              | Student can request an explanation                       |
| Loading           | Button indicates that the explanation is being generated |
| On-device success | Explanation appears with a Lokal badge                   |
| Cloud success     | Explanation appears with a Cloud badge                   |
| Inference failure | Friendly error message with retry option                 |

The explanation feature is isolated within the result page. A failed AI request does not prevent students from reviewing their quiz results.

## 12. Deployment Architecture

The application uses Firebase Hosting for the frontend and Google Cloud Run for the FastAPI backend.

GitHub Actions automates the deployment process.

```mermaid
flowchart LR
    DEV["Developer"] -->|"Push to main"| GH["GitHub Actions"]

    VARS["GitHub Variables<br/>VITE_FIREBASE_*"] -.->|"Build-time configuration"| GH

    GH --> BUILD["Vite production build"]
    BUILD --> HOST["Firebase Hosting"]

    GH -->|"Workload Identity Federation"| GCP["Google Cloud"]
    GCP --> RUN["Cloud Run<br/>FastAPI Backend"]

    SM["Secret Manager<br/>Backend secrets"] -.->|"Runtime configuration"| RUN

    HOST -->|"API rewrite /api/**"| RUN
```

The deployment separates frontend build-time configuration from backend runtime secrets.

- Firebase web configuration is supplied through GitHub Actions variables.
- Backend secrets are maintained separately from source code.
- GitHub Actions authenticates with Google Cloud through Workload Identity Federation.
- Firebase Hosting serves the frontend and forwards API requests through the configured rewrite to Cloud Run.

## 13. Testing Instructions for Judges

1. Open https://bryannoels-juara-kelas.web.app.
2. Sign in using the demo student access details provided in the Devpost testing notes.
3. Complete the demo quiz or open its completed result page at `/kuis/hasil`.
4. Find an incorrect or unanswered question.
5. Select **"Jelaskan kesalahan ini"**.
6. Wait for the generated explanation.

**Expected result:**

- The explanation appears in Bahasa Indonesia.
- The inference badge indicates **☁️ Cloud** when the cloud path completes.
- On a compatible Chrome environment with Gemini Nano available, the application may use the **📱 Lokal** path.
- If the cloud request cannot complete and no local model is available, the application displays an error without breaking the result page.

An offline retry can also be tested when no supported local model is available.

## 14. Existing Work vs. Hackathon Work

Juara Kelas existed before the submission period and is used in a live pilot involving two students.

For transparency, the work is divided into the following categories.

**Existing before 11 November 2026**

- Daily study planning using LangGraph.
- Quiz generation from uploaded learning materials.
- Timed quiz sessions.
- Administrative console.
- Retrieval-augmented generation (RAG) material upload.
- Telegram notifications.
- Pub/Sub-based backend infrastructure.

**Implemented during the submission period**

- Firebase Web SDK integration.
- Firebase App Check configuration.
- Firebase AI Logic hybrid inference integration.
- Personalized AI mistake-explanation functionality.
- Result-page explanation interface, including loading, error, and inference-source indicators.
- Frontend Firebase configuration through GitHub Actions variables.
- Student calendar, quiz history with explanations, and exam-topic editing.

**Hackathon entry:** The Firebase AI Logic hybrid explanation feature. The other features provide the existing application context in which it operates.

## 15. Honesty and Limitations

- The cloud inference path was demonstrated in the submitted video.
- The on-device path was not demonstrated on the lead developer's machine because there was insufficient disk space to install the required model.
- On-device availability depends on browser, device, and model support.
- The application uses the same hybrid integration rather than maintaining separate user-facing implementations for local and cloud inference.
- Firebase App Check is configured for Firebase AI Logic. Debug tokens are reserved for local development.

These limitations are disclosed so judges can distinguish implemented functionality from behavior that depends on the testing environment.

## 16. Technology Stack

| Layer                | Technology                                         |
| -------------------- | -------------------------------------------------- |
| Frontend             | React 19, Vite                                     |
| AI inference         | Firebase AI Logic, Gemini Nano, Gemini cloud model |
| Application security | Firebase App Check, reCAPTCHA                      |
| Hosting              | Firebase Hosting                                   |
| Backend              | Python, FastAPI                                    |
| AI orchestration     | LangGraph                                          |
| Database             | Firestore                                          |
| Messaging            | Google Cloud Pub/Sub                               |
| Backend deployment   | Google Cloud Run                                   |
| CI/CD                | GitHub Actions                                     |
| Cloud authentication | Workload Identity Federation                       |

## 17. Conclusion

Juara Kelas demonstrates how hybrid AI inference can make personalized educational assistance more adaptable to real-world student environments.

By combining on-device inference with cloud fallback through Firebase AI Logic, the application provides a unified way to generate explanations for individual student mistakes while accounting for differences in device capabilities and network availability.

The goal is simple: help students understand not only which answers are wrong, but why they are wrong—and make that assistance more accessible.
