# SYNORA

**Intelligence that orchestrates. Precision that executes.**

SYNORA is a multi-agent AI event planning and assurance platform. Mastermind creates strategy, Workhorse builds the operational plan, and Devil's Advocate independently challenges feasibility. Deterministic Python validators check budget arithmetic, schedule overlaps and task dependencies.

## Features
- Three role-specialized agents and an auditable workflow
- Budget validation and allocation
- Dependency-aware tasks and schedule conflict detection
- Predictive risk register and mitigations
- What-if scenario simulation
- Bounded adaptive review/recovery architecture
- Event command center and JSON export

## Run locally
Backend: `cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload`
Frontend: `cd frontend && npm install && npm run dev`

Copy `backend/.env.example` to `backend/.env`. Set `GEMINI_API_KEY` to enable Gemini. Without a key, a labelled deterministic demo mode is available.

Set `VITE_API_URL=http://localhost:8000` in `frontend/.env` if needed.

See `PROMPTS.md` for agent instructions. Never commit secrets. Update this README with the deployed URL before submission.
