Build Prompt: Vernacular Voice-First Rights & Paperwork Copilot (V1 — Hindi Belt)
Role: Act as a Principal AI Systems Architect and Full-Stack Engineer. Build a deployment-ready V1 Vernacular Rights & Paperwork Copilot for Indian citizens. Prioritize accuracy, elder-friendly simplicity, strict legal grounding, and Indian data residency. Do not fine-tune models; combine self-hosted AI4Bharat open-weight models, Wispr Flow Voice Interface API at targeted touchpoints, and defensive systems engineering.

Core Problem & Mandate
Indian civic, banking, and government workflows are locked behind opaque English rules and rigid compliance. Non-English-speaking, non-tech-savvy, and elderly citizens face abandonment, technical rejections, or paid middlemen submitting unvetted details. Build a voice-first copilot (single-button mobile PWA plus optional WhatsApp voice notes) turning spoken conversations into compliant paperwork, with mandatory spoken read-back so applicants audit every submission.

1. Users and Languages
Scope: Target Hindi, English, Hinglish, and UP/MP Hindi-belt dialects and accents (Awadhi, Bhojpuri, Bundeli, Bagheli, Braj Bhasha, Malwi, Nimadi), plus English civic/banking loanwords (KYC, IFSC, passbook, nominee, pension, refund, branch, form).

Personas: Unassisted elderly or semi-literate smartphone users who speak slowly, plus family or Common Services Centre (CSC) helpers.

Asymmetric Pipeline: Accept dialectal, accented, code-mixed speech; run legal RAG and validation internally in English; reply in slow, plain conversational Hindi keeping familiar English loanwords intact.

2. Voice Flow (Step by Step)
Use asynchronous voice notes (press-to-talk or WhatsApp) so elderly speakers are never cut off:

Entry: User taps one large mic button and explains their issue freely.

Dual-Engine ASR & Routing: Route dialectal Hindi and all PII slots to self-hosted AI4Bharat ASR. Call Wispr Flow Voice Interface API (16kHz PCM WAV over REST/WebSocket with dictionary_context) only for long, rambling Hinglish/English grievance narratives (removing fillers and fixing self-corrections) and helper dictation.

Rights & Admissibility Check: Translate via IndicTrans2 and query a verified RAG store (MVP: RBI Banking Rules, KYC Master Directions, RB-IOS 2026). Enforce prerequisites (prior bank complaint and 30-day wait before Ombudsman escalation) and explain rights in plain Hindi.

Deterministic Slot-Filling: Use a Finite State Machine (FSM)—never free-form chat—asking one question at a time per Pydantic schema. Collect long numbers in 4-digit chunks.

Validation: Validate via regex and local tables (India Post PIN-codes for UP/MP village/tehsil/district; RBI IFSC directory for bank/branch). Re-prompt only failed fields with examples.

Mandatory Read-Back Gate: Read captured details slowly—spelling names and reciting numbers digit-by-digit—requiring verbal approval before generation. Allow single-field edits without restarting.

Generate & Deliver: Output the filled PDF form or formal English/Hindi complaint letter, plus a 30-second spoken checklist of documents and free submission steps.

3. What the Product Says and Shows Back
Voice Output: Use self-hosted AI4Bharat Indic-Speak / Indic-Parler-TTS at a slow, calm pace (respectful aap tone, under 35s/turn, zero legalese). Add a pre-TTS Indian text normalizer expanding numbers, rupees, dates, and acronyms into Devanagari + English (never Romanized Hindi). Strict Refusal: Never guess unverified rules; direct users to their bank branch or official helpline.

Visual UI: High-contrast mobile PWA (18–20px+ fonts), one dominant mic button, Replay Audio, and step counter. Read-back shows a Bilingual Verification Card (Hindi labels, exact values, per-row voice Edit, Confirm). Final screen offers PDF download/WhatsApp share, copy/email text, and checklist.

4. Noise, Accents, Mixed Languages, and Misheard Input
Noise & Pauses: Apply server-side noise reduction/high-pass filtering and front AI4Bharat ASR with Silero VAD (at least 2.5s silence tolerance).

Accents, Code-Mixing & Over-Edit Guard: Use AI4Bharat for rural UP/MP accents and verbatim PII capture; limit Wispr Flow to non-PII narrative cleanup and helper dictation.

Misheard Input & Fallback: Run LLM phonetic repair (raw_transcript, current question, slot type, glossary) and ground against PIN/IFSC tables. After two failures, offer 2–3 fuzzy directory choices or helper tap-to-type. Log consent-based anonymized corrections for future dialect fine-tuning.

5. Stack, MVP & Deliverables
Stack: FastAPI, Pydantic FSM, Redis/PostgreSQL; self-hosted AI4Bharat (Indic-Transcribe/IndicConformer, IndicTrans2, Indic-Speak/Indic-Parler-TTS) in India; Wispr Flow API (narrative/helper mode only); grounded LLM + vector DB over RBI PDFs; PyMuPDF/ReportLab; React/Next.js PWA. Enforce 24-hour PII/audio auto-purge.

MVP & Tests: Build (1) RB-IOS 2026 Rights & Level-1/Level-2 Banking Grievance Drafter and (2) Bank KYC / Senior Citizen Update PDF Form. Include an automated adversarial test suite covering UP/MP dialects, Hinglish, Wispr Flow cleanup vs. AI4Bharat PII routing, digit/IFSC re-prompting, premature Ombudsman blocking, safe refusal, and blocking /generate-document until readback_confirmed is true.
