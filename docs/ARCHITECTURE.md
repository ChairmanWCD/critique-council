# Architecture

The Critique Council v2.1 — system architecture and data flow.

## Overview

```
┌─────────────┐   ┌─────────────┐   ┌───────────────────┐
│   INPUT     │   │   AGENTS    │   │      OUTPUT        │
│             │   │ (concurrent)│   │                    │
│  Artwork    │──▶│  Student    │──▶│  Structured critique│
│  (vision)   │   │  Professor  │   │  ElevenLabs TTS     │
│  Prompt     │   │  Critic     │   │  Visual feedback    │
│  (optional) │   │             │   │  Export report      │
└─────┬───────┘   └─────▲───────┘   └────────────────────┘
      │                 │
      ▼                 │
┌─────────────┐         │
│ Shared      │─────────┘
│ dynamic     │   same rubric fed to all agents
│ JSON schema │
└─────────────┘

Response cache · deduplication on image hash + prompt · asyncio.gather() concurrency
```

## Data flow

1. **Input.** Student's artwork is converted to a base64 data URI (web) or image bytes (Python). An optional focus prompt is captured.
2. **Shared rubric.** A JSON schema instructs each agent to identify critique categories **specific to what it observes** — not generic buckets. This keeps output structured, comparable, and exportable across three different models/personas.
3. **Concurrent agents.** Three critics process the same input simultaneously.
   - *Python:* `asyncio.gather()` over three coroutines.
   - *Web:* `Promise.all` over three fetch calls.
4. **Parsing.** Each agent returns structured JSON. A **regex fallback** extracts action items when the API returns malformed output.
5. **Structured response.** Each critic returns `score`, `strengths`, `push`, `actions`, `summary`.
6. **Output layer.**
   - Voice: ElevenLabs TTS, a distinct voice per critic.
   - Visual: top action items → Nano Banana 2 for before/after examples.
   - Export: timestamped report.

## Concurrency rationale

Three frontier models running sequentially would produce wait times that break the classroom experience. Concurrent execution caps total response time at the **slowest individual agent** rather than the sum of all three — a complete three-voice critique in roughly **4–5 seconds**.

## Key design principles

- **Intentional disagreement is a feature.** One critic flattens feedback into consensus; three differentiated agents train students to navigate real juries.
- **Contextual feedback.** The rubric never dictates *what* the feedback says, only *how* it's structured.
- **Resilience.** Regex fallback + response caching so the system fails gracefully, not visibly.
- **Human in the loop, always.** The tool creates conditions for learning; it never replaces the professor or the jury.