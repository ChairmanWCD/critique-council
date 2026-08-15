# Shared Rubric — JSON Schema

The shared rubric is the design decision that makes feedback educationally coherent across three different models and personas. Every agent receives the same schema instruction, but each identifies categories specific to what it actually observes.

The rubric doesn't dictate *what* the feedback will say — it dictates *how* it will be structured. That structure is what makes the output comparable and exportable.

## Response contract

Each critic returns an object with this shape:

```json
{
  "score": 74,
  "strengths": [
    { "area": "<context-specific area>", "text": "<2-3 sentence observation>" },
    { "area": "<context-specific area>", "text": "<2-3 sentence observation>" }
  ],
  "push": [
    { "area": "<context-specific area>", "text": "<2-3 sentence observation>" },
    { "area": "<context-specific area>", "text": "<2-3 sentence observation>" }
  ],
  "actions": [
    "<specific, actionable step 1>",
    "<specific, actionable step 2>",
    "<specific, actionable step 3>"
  ],
  "summary": "<2-3 sentence honest summary>"
}
```

## Field definitions

| Field | Type | Description |
|-------|------|-------------|
| `score` | `number` | Rating out of 100, based on the agent's assessment. |
| `strengths` | `array[{area, text}]` | Genuine strengths observed. `area` is short and specific. |
| `push` | `array[{area, text}]` | Where the student should push/improve. `area` is short and specific. |
| `actions` | `array[string]` | 3 specific, actionable steps. |
| `summary` | `string` | 2–3 sentence honest takeaway. |

## Dynamic categories rule

Do **not** use generic categories. `area` values must be determined from the specific artwork:

- **Abstract piece** → e.g. "Color Harmony", "Gestural Movement", "Emotional Impact"
- **Portrait** → e.g. "Facial Proportions", "Lighting", "Expression"
- **Landscape** → e.g. "Composition", "Atmospheric Perspective", "Value Structure"

This teaches students that feedback is always contextual, never universal.

## Legacy (Python) field mapping

The original Python (`src/app.py`) used slightly different field names. The web prototype (`web/index.html`) uses the schema above.

| Python (`app.py`) | Web (`index.html`) |
|-------------------|--------------------|
| `rating` (0–100)  | `score` (0–100)     |
| `strengths`       | `strengths`         |
| `weaknesses`      | `push`              |
| `action_items`    | `actions`           |
| `summary`         | `summary`           |

## Fallback parsing

APIs do not always return clean structured output. A **regex fallback** extracts action items from unstructured text when JSON parsing fails:

- Attempt `JSON.parse` / `json.loads` on the raw response (strip ``` fences).
- On failure, scan lines for bulleted/numbered entries under an "action items" / "suggestions" heading.
- Return up to the top 3 suggestions.

Always build the fallback before you need it.