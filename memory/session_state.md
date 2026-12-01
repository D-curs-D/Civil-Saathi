# Session State Ledger
- **Project**: Vernacular Voice-First Rights & Paperwork Copilot (V1 — Hindi Belt)
- **Current Phase**: Ready for Launch / Evaluation
- **Last Verified Milestone**:
  - Generated 10-slide 16:9 plain-text PDF presentation (`docs/Vernacular_Rights_Copilot_Presentation.pdf`, 70KB, 0 links/XObjects)
  - Configured `docker-compose.yml` exposing React PWA on port `3000:3000` via Nginx proxy with zero secret keys required (`PROVIDER_MODE=mock`)
  - `backend/.venv/bin/pytest -v`: **16/16 passed** (`2.67s`)
  - `npm --prefix frontend run build`: `tsc -b && vite build` passed (`488ms`)
