# Session State Ledger
- **Project**: Vernacular Voice-First Rights & Paperwork Copilot (V1 — Hindi Belt)
- **Current Phase**: Phase 2 Hardened & Verified
- **Last Verified Milestone**:
  - Added `pytest.ini` (`pythonpath = backend`, `testpaths = backend/tests`, `asyncio_default_fixture_loop_scope = function`)
  - Upgraded `data/rbi_pdfs/` (`rbios_2026_scheme.md`, `rbi_kyc_master_directions.md`)
  - Hardened `rag/ingest.py` & `rag/retriever.py` (BM25+cosine hybrid, 0.72 threshold, Clause 10/14/16 admissibility & 90-day limitation)
  - Hardened `documents/pdf_filler.py` (Unicode Devanagari font detection + Latin fallback, `copilot_artifacts/{session_id}/`, flattened non-editable PDF) & `documents/grievance_gen.py`
  - `backend/.venv/bin/pytest -v`: **16/16 passed** in 1.80s
