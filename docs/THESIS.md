# The Critique Council — Thesis

**White Crane Labs · 2024–2026 · Ongoing refinement**
**Creative Infrastructure · AI × Design · Creative Culture**

---

## Abstract

The Critique Council is a multi-agent AI system designed to address a fundamental gap in creative education: students rarely get enough practice presenting to a jury of people who disagree on what matters.

## 01 — The problem

Design schools prepare students for the work, not for the room. The critique is one of the most formative moments in a student's education — and the most underpracticed. Students spend weeks on a project and then present it, cold, to a panel of reviewers with different standards, different reference points, and different levels of patience. Most students experience this format fewer than a dozen times before they graduate.

Presenting and defending creative work under pressure is a **learned capability**: hearing contradictory feedback simultaneously, holding your position on intentional decisions while remaining genuinely open on weaker ones, and articulating the rationale behind your choices in real time. These skills don't develop without practice, and practice requires repetition in conditions that approximate the real thing.

A single professor's critique — even a rigorous one — can't close that gap. Real juries don't agree.

> The multi-agent design isn't a technical flourish. It's a pedagogy decision.

## 02 — System architecture

The system accepts a student's artwork as a multimodal image input alongside an optional focus question. Both feed into a **shared rubric** — a dynamic JSON schema that instructs each agent to identify critique categories specific to what it actually observes, rather than defaulting to generic buckets like "composition" or "color" on every run. An abstract work and a portrait will generate different rubric categories. That specificity is intentional: it teaches students that feedback is always contextual, not universal.

From there, three distinct critic agents process the same input **concurrently via `asyncio.gather()`**, keeping total response time tolerable for classroom use regardless of model latency. Each agent returns a structured JSON object: strengths, areas for improvement, prioritized action items, a numeric rating, and a summary.

The output layer passes each critique through ElevenLabs TTS with a distinct voice profile per critic, extracts the top action items and sends them to Nano Banana 2 for visual before/after example generation, and packages everything into a timestamped exportable report. A **response cache layer** deduplicates on image hash and prompt to prevent redundant API calls when students iterate.

**Input** → Artwork · Prompt · Shared rubric
**Agents (concurrent)** → Student · Professor · Critic
**Output** → Structured critique · ElevenLabs TTS · Nano Banana 2 visuals · Export

## 03 — Agent design decisions

The most consequential design decision has nothing to do with code: **build intentional disagreement into the architecture**. A single AI critic flattens feedback into a consensus that doesn't exist in real professional critique. Three agents with different standards, tones, and thresholds train students to navigate something closer to the actual experience.

- **Student Peer Critic** — Peer-level feedback. Constructive, accessible, focused on shared learning. The encouragement here isn't softness — it's pedagogically accurate: peers give different feedback than authorities, and that difference is the point.
- **Studio Professor Critic** — Balanced authority. Concept and technique held in productive tension. Holds students accountable for their ideas while pointing toward better work. The system's anchor.
- **Industry Art Critic** — No filter. Direct. Contextual over encouraging. Reads the image with genuine visual reasoning — harsh feedback that is specific and defensible rather than generically critical.

The model choice per agent was deliberate, matching the cognitive profile each persona requires.

## 04 — Technical stack

- GPT-5 mini · Claude Opus 4.5 · Gemini 3 Pro
- Nano Banana 2 (image generation) · ElevenLabs (TTS)
- Python · asyncio · Gradio · PIL · aiohttp
- Dynamic JSON schema · response cache layer · regex fallback parser

**Concurrency is what makes it usable in a classroom.** Three frontier models running sequentially would break the experience. `asyncio.gather()` fires all three simultaneously, capping total response time at the slowest individual agent — a complete three-voice critique in roughly four to five seconds.

## 05 — Honest lessons

1. **The image generation layer is the most brittle part of the system.** The distance between "action item extracted from JSON" and "useful educational image" is longer than it looks. This layer will always need human review before formal teaching use.
2. **Voice differentiation has more pedagogical impact than anticipated.** When each critic sounds like a different person, students process the feedback differently. Not a cosmetic upgrade — it's what makes the persona architecture feel real.
3. **JSON parsing failures will surface in front of students if you don't plan for them.** Always build the regex fallback before you need it.
4. **The SSL certificate workaround is a deployment detail that matters.** Test on the actual hardware the end users will run it on.
5. **This system simulates critique. It cannot replace it.** A rehearsal tool, not a substitute. Being precise about what AI can and cannot do is a design principle.

## 06 — Status & validation

- **Validated in practice:** three agents delivering differentiated feedback creates productive dissonance. Students report feeling more prepared for formal critiques. Voice differentiation matters. Concurrency keeps response times reasonable.
- **From educators & professors:** Pratt faculty see potential for curriculum integration, particularly where students give public presentations. Institutional validation that the pedagogical gap is real.
- **Professional application (exploratory):** solo practitioners and small creative teams want a variant for pre-client stress-testing. A separate brief is ongoing.
- **Still open:** longitudinal impact on student confidence; institutional integration patterns; generalization beyond visual design to writing, music, performance.
- **Next direction:** deeper integration at Pratt with structured outcome tracking; professional variant exploration.

## 07 — What I'd build differently today

The architecture is the same. The ceiling is higher. A rebuilt version in 2026 routes the student agent through GPT-5 mini, the professor to Claude Opus 4.5, the critic to Gemini 3 Pro, replaces DALL-E 3 with Nano Banana 2, and upgrades the voice layer to ElevenLabs.

That's the stewardship lesson: not rebuilding every time the frontier moves, but knowing when a component swap will meaningfully improve the experience — and articulating exactly why.

## 08 — Wider implications

The Critique Council is a case study in applying AI to a genuinely hard pedagogical problem rather than a convenient one. Design education has a resource problem: the high-quality, differentiated feedback that helps students grow most is also the most expensive to produce. The Council doesn't replace the professor — it gives the student ten more rehearsals before the professor critique happens.

**Human in the loop, always.** The tool creates the conditions. The professor, the student, and the jury do the rest.