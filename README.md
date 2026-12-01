# Vernacular Voice-First Rights & Paperwork Copilot (V1 — Hindi Belt)

A voice-first, elder-friendly banking & civic paperwork copilot for Indian citizens (Hindi, English, Hinglish, and UP/MP Hindi-belt dialects). Prioritizes **deterministic state control, strict legal grounding, Indian data residency, and accessibility** over unconstrained chatbot behavior.

## Core Architecture & Safety Invariants

1. **Deterministic Finite State Machine (`backend/app/core/fsm.py`)**
   - Strictly governs every turn: `DIAGNOSE -> RIGHTS_EXPLAIN -> SLOT_FILL -> READBACK_GATE -> GENERATE`.
   - Collects long numbers (account numbers) in 4-digit chunks, grounds PIN codes against UP/MP directories and IFSC codes against RBI branch tables, and offers fuzzy directory candidates or tap-to-type after 2 validation failures.
2. **PII Air-Gap on External APIs (`backend/app/speech/router.py`)**
   - Self-hosted **AI4Bharat** (`IndicConformer`, `IndicTrans2`, `Indic-Parler-TTS`) is the sovereign backbone.
   - **Wispr Flow Voice Interface API** is restricted strictly to `DIAGNOSE` (`long_narrative` mode) or non-PII `helper_dictation`. Any turn in `SLOT_FILL` or `READBACK_GATE`, or any PII slot, routes exclusively to AI4Bharat.
3. **Mandatory Spoken Read-Back Hard Gate (`POST /api/v1/generate-document`)**
   - Returns `403 Forbidden` unless `session.readback_confirmed is True` and `session.state == "GENERATE"`.
   - Supports single-field edits (`POST /api/v1/edit-field`) without restarting the flow.
4. **Zero-Hallucination Legal Grounding (`backend/app/rag/`)**
   - Retrieves RBI RB-IOS 2026 & KYC Master Direction clauses with mandatory citations (`document_name`, `clause_id`, `effective_date`).
   - Triggers safe refusal directing users to their bank branch or RBI Toll-Free `14448` if top retrieval score `< 0.72`.
   - Enforces RB-IOS Clause 10/16 admissibility (prior bank complaint + 30-day wait before Level-2 Ombudsman escalation).
5. **Ephemeral Citizen Data (`backend/app/core/session_store.py`)**
   - Strict `24h` (`86400s`) Redis TTL auto-purge (with in-memory fallback) and immediate `DELETE /api/v1/session/{session_id}` wipe.

## Supported V1 Workflows

- **Bank KYC / Senior Citizen Update Form**: Generates a flattened, print-ready AcroForm PDF (`PyMuPDF`) from `data/pdf_templates/bank_kyc_update.pdf`.
- **RB-IOS 2026 Banking Grievance Drafter**: Generates formal English & Hindi Level-1 (Bank Branch) or Level-2 (RBI Ombudsman) complaint letters + PDF + 30-second spoken submission checklist (`Jinja2` + `PyMuPDF`).

## Monorepo Structure

```text
vernacular-rights-copilot/
├── data/
│   ├── directories/        # UP/MP PIN codes & RBI IFSC branch lookup tables
│   ├── pdf_templates/      # AcroForm KYC template generator & blank PDF
│   └── rbi_pdfs/           # RB-IOS 2026 & RBI KYC Master Direction rulebooks
├── backend/
│   ├── app/
│   │   ├── core/           # Schemas, validators, deterministic FSM, ephemeral session store
│   │   ├── documents/      # PyMuPDF AcroForm filler & Jinja2 grievance generator
│   │   ├── providers/      # Base interfaces, mock CPU providers, AI4Bharat & Wispr Flow adapters
│   │   ├── rag/            # Qdrant ingestion & cited retriever with 0.72 threshold refusal
│   │   ├── speech/         # 16kHz audio prep, Dual-ASR router, phonetic repair, TTS normalizer
│   │   └── main.py         # FastAPI endpoints
│   └── tests/              # FSM gates, ASR routing, TTS normalizer, RB-IOS & adversarial tests
├── frontend/               # High-contrast, elder-friendly React + Vite + TypeScript PWA
├── docker-compose.yml      # FastAPI + Redis + Qdrant + Frontend
└── .env.example
```

## Quick Start (Local Development)

### 1. Configure Environment
```bash
cp .env.example .env
```
*(Uses `PROVIDER_MODE=mock` by default for offline CPU execution with in-memory Redis/Qdrant fallbacks.)*

### 2. Backend Setup & Run
```bash
python3 -m venv backend/.venv
backend/.venv/bin/pip install -r backend/requirements.txt
PYTHONPATH=backend backend/.venv/bin/uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 3. Frontend PWA Setup & Run
```bash
npm --prefix frontend install
npm --prefix frontend run dev
```
Open `http://localhost:5173`.

### 4. Run Automated Tests
```bash
PYTHONPATH=backend backend/.venv/bin/pytest -v -p no:cacheprovider backend/tests
```

### 5. Docker Compose
```bash
docker compose up --build
```
