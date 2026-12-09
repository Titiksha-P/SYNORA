# SYNORA

**Complexity-aware. Human-centred. Experience-led.**

SYNORA is an adaptive, multi-agent event intelligence platform. It goes beyond generating event checklists: it brings four complementary lenses to the design, planning and stress-testing of real-world experiences.

## The four intelligences

| Intelligence | Discipline | What SYNORA considers |
|---|---|---|
| **Entropy** | Complexity science | Uncertainty, instability, cascading changes, dependency sensitivity and resilience. |
| **Beauty** | Aesthetic intelligence | Visual identity, spatial composition, atmosphere and sensory coherence. |
| **Behaviour** | Behavioural and cognitive science | Attention, cognitive load, decision-making, social connection, accessibility and memory. |
| **Emergence** | Complex adaptive systems | How individual interactions and decisions combine into collective experience and feedback loops. |

These are the product's conceptual design pillars. They should not be mistaken for fully validated predictive models: each needs explicit data, measurable criteria and evaluation before claims of prediction are made.

## Multi-agent planning loop

1. **Mastermind** creates the strategic event draft.
2. **Workhorse** turns it into an operational plan with tasks, schedules and budget allocations.
3. **Devil's Advocate** independently challenges assumptions, feasibility and risk.
4. **Deterministic validation and bounded recovery** check constraints and feed corrections back into the plan.

## Current capabilities

- Three role-specialised Gemini agents (when `GEMINI_API_KEY` is configured)
- Labelled deterministic demo mode when no API key is available
- Budget validation and allocation
- Dependency-aware tasks and schedule conflict detection
- Risk register and mitigations
- What-if scenario simulation
- Bounded review/recovery architecture
- Event command centre and JSON export

## Product direction and implementation status

The four intelligence pillars inform the experience and future roadmap. The current API implements the multi-agent planning, validation and scenario workflow; it does **not yet** implement standalone quantitative entropy modelling, computer-vision aesthetic scoring, psychometric inference or an emergence simulator. Those capabilities should be built and tested as explicit modules rather than implied by marketing language.

## Run locally

Backend: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`

Frontend: `cd frontend && npm install && npm run dev`

Copy `backend/.env.example` to `backend/.env`. Set `GEMINI_API_KEY` to enable Gemini. Without a key, a labelled deterministic demo mode is available.

Set `VITE_API_URL=http://localhost:8000` in `frontend/.env` if needed.

See `PROMPTS.md` for agent instructions. Never commit secrets.
