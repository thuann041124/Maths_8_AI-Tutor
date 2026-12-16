# AI4Edu Math 8

A game-like, competency-based Grade 8 math app with a step-by-step AI tutor, built in Python with Streamlit.

Students travel a **quest map** with three stations. Each station trains one core competency through curiosity-driven, real-world challenges, and the results are shown on a separate **My results** page.

The app follows Vietnam's 2018 General Education Curriculum (MoET) for Grade 8. Its three strands are Numbers and Algebra, Geometry and Measurement, and Statistics and Probability. Every exercise is tagged with the three core math competencies of the curriculum: thinking and reasoning (TR), problem solving (PS) and **mathematical modeling (MM)**, which is the main focus. These 12 indicators are aligned with Cambridge Lower Secondary *Thinking and Working Mathematically*, the CCSS Standards for Mathematical Practice used by Reveal Math, and PISA.

## What it does

| For students | For teachers |
|---|---|
| Three stations, one competency each: **Reasoning Lighthouse** (a mind-reading number trick, Nam's shortcut formula), **Problem-Solving Peak** (a shortcut across the park, measuring a flagpole with its shadow), **Modeling Harbor** (a bubble tea stall at the school fair, the Red River flood after Typhoon Yagi with real gauge data) | Class heat map of the 12 competency indicators |
| When a step is wrong, the tutor asks *"Why did you think that?"*, connects the mistake to prior knowledge, then asks a follow-up question so the student fixes it themselves | Alerts for weak indicators and for students who need support |
| Step palette, stars and XP; a results page with competency gauges, indicator chart and error types | Student profile with the reasons students gave when they were wrong |
| Learning log of every answer, reason and hint | Assign problems; suggested test weighting and support groups |

This is process-focused assessment. Every interaction is logged as data (SQLite), and the logs drive the student and teacher dashboards.

## Architecture

```
app.py          Streamlit UI: top menu, quest map, stations, play screen, results, teacher pages
quest_map.py    The quest map, drawn in code as SVG
tutor.py        Step-by-step tutoring logic (pure Python, unit tested)
ai_client.py    Optional Claude API call with structured output (Pydantic)
storage.py      SQLite learning log: events and assignments
analytics.py    Mastery model and Plotly charts
content_en.py   All English content: framework, strands, problems, UI text
content_vi.py   Vietnamese content (same structure)
test_tutor.py   pytest tests
```

The tutoring flow for one step:

1. The student answers.
2. If the answer is right, the tutor confirms it and moves on.
3. If it is wrong, the tutor focuses on the mistake and asks why the student thought so.
4. The student explains their thinking.
5. The tutor responds to that reason, links it to what they have learned, and asks a rethink question.
6. The student retries.
7. After 3 wrong attempts the tutor shows the worked step and flags it for review.

Common wrong answers are mapped to the team's error taxonomy (schema v3.1: F/P/C/W/R/A/U codes).

**AI is optional.** Without an API key the app runs in *scripted mode*, using teacher-written feedback for common mistakes. With a key, Claude reads the student's own explanation and replies to it. If the API call fails or the key is missing, the app falls back to scripted mode, so the demo always works.

## Run locally

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Run the tests with `pip install pytest` then `pytest -q`.

### Optional: live AI tutor

Create `.streamlit/secrets.toml` (this file is git-ignored and must never be committed):

```toml
ANTHROPIC_API_KEY = "your-key"
# CLAUDE_MODEL = "claude-haiku-5-5"   # optional: a cheaper model (default: claude-opus-5-5)
```

On Streamlit Community Cloud, paste the same lines into **App settings → Secrets**.

## Data notice

The 6 challenges and the other bank items in this demo were written for the demo. The competency framework text is adapted from the public curriculum. The team's 329-problem Grade 8 dataset is **not** included in this repository. Only aggregate counts from it are shown. Class 8A1 and its students are sample data.

## Credits

Modeling cycle after Nguyễn Danh Nam (2015). The split of MM1 into MM1.1–MM1.3 follows the author's undergraduate thesis on developing modeling competency through a real-context problem. Flood data come from Tuổi Trẻ and VnExpress (11 Sept 2024).
