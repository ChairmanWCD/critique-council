# The Critique Council

A multi-agent AI system for art and design education. Students upload a piece of work, optionally focus the conversation, and receive honest, differentiated feedback from **three concurrent AI critics** — a Student Peer, a Studio Professor, and an Industry Art Critic.

> **Research thesis (2024–2026).** Addresses a fundamental gap in creative education: students rarely get enough practice presenting to a jury of people who disagree on what matters. The multi-agent design is a pedagogy decision, not a technical flourish.

## The problem

Design critiques are among the most formative moments in a student's education — and the most underpracticed. Students present cold, once or twice a semester, to reviewers with different standards, references, and patience. A single professor's critique can't close that gap. The Critique Council gives students unlimited rehearsals before a real jury, so they arrive prepared to actually receive and use feedback.

## How it works

1. **Upload** artwork (multimodal image input).
2. **Optionally focus** the conversation with a prompt.
3. **Select** which critics to run.
4. All selected agents process the same input **concurrently** (`asyncio.gather()` in Python; `Promise.all` in the web prototype) and return structured JSON feedback.

Each critic returns:
- **score** — numeric rating out of 100
- **strengths** — what's working (context-specific, not generic)
- **push** — where to improve (context-specific)
- **actions** — prioritized, actionable steps
- **summary** — honest takeaway in 2–3 sentences

The system is driven by a **shared dynamic rubric** — a JSON schema that instructs every agent to identify categories specific to what it actually observes (a portrait and an abstract piece generate different feedback buckets). This teaches that feedback is always contextual.

## Repo layout

```
critique-council/
├── README.md            # this file
├── requirements.txt     # Python dependencies
├── .gitignore
├── docs/
│   ├── THESIS.md        # the full thesis write-up
│   ├── ARCHITECTURE.md  # system architecture & data flow
│   └── SCHEMA.md        # the shared JSON rubric schema
├── web/
│   └── index.html       # self-contained live browser prototype (OpenAI)
└── src/
    └── app.py           # Python/Gradio reference implementation
```

## Getting started

### Web prototype (no install)

**Live demo:** https://chairmanwcd.github.io/whitecranelabs.com/Critique_Council_Live.html

Or open [`web/index.html`](web/index.html) locally in a browser, add your OpenAI API key, upload an image, and run. All logic is inline — no build step. Runs directly against the OpenAI Chat Completions API (vision + JSON mode).

### Python reference app (Gradio)

```bash
pip install -r requirements.txt
python src/app.py     # set OPENAI_API_KEY first
```

## The 2026 stack

| Layer | Previous | 2026 |
|-------|----------|------|
| Student agent | `gpt-4o-mini` | GPT-5 mini |
| Professor agent | `gpt-4o` | Claude Opus 4.5 |
| Critic agent | `gpt-4o` | Gemini 3 Pro |
| Visual feedback | DALL-E 3 | Nano Banana 2 |
| Voice | OpenAI TTS-1 | ElevenLabs |

The architecture has not changed — every component now runs on a model meaningfully more capable at its specific task. That's the stewardship lesson of the project: upgrade components, don't rebuild.

## Honest lessons

1. The **image generation layer is the most brittle** — prompts built from critique text are inherently noisy. Always requires human review before formal teaching use.
2. **Voice differentiation has more pedagogical impact than expected** — distinct voices make the personas feel real rather than mechanical.
3. **JSON parsing failures surface at the worst moments** — always build the regex fallback before you need it.
4. **SSL workarounds are deployment details that matter** on the hardware end users actually run.
5. **This simulates critique; it cannot replace it.** A rehearsal tool, not a substitute. That ceiling is a design principle.

## Design philosophy

**Human in the loop. Always.** The tool creates the conditions; the professor, the student, and the jury do the rest. AI as infrastructure for learning rather than a substitute for teaching.

---

© 2026 · White Crane Labs · whitecranelabs.com