"""Generate a clean, universally parseable 10-slide 16:9 PDF presentation with real WinAnsi page text."""

from pathlib import Path
import pymupdf


SLIDE_W = 960
SLIDE_H = 540

# Color palette (0-1 RGB)
NAVY = (0.043, 0.122, 0.302)       # #0B1F4D
ROYAL = (0.0, 0.20, 0.60)          # #003399
SAFFRON = (0.95, 0.55, 0.12)       # #F28C1F
GREEN = (0.075, 0.533, 0.031)      # #138808
CRIMSON = (0.69, 0.0, 0.125)       # #B00020
BG_LIGHT = (0.976, 0.980, 0.992)   # #F9FAFD
CARD_BG = (1.0, 1.0, 1.0)
CARD_ALT = (0.933, 0.957, 1.0)     # #EEF4FF
SUCCESS_BG = (0.92, 0.976, 0.92)   # #EBF9EB
BORDER = (0.80, 0.84, 0.90)
TEXT_DARK = (0.08, 0.10, 0.14)
TEXT_MUTED = (0.32, 0.36, 0.44)
WHITE = (1.0, 1.0, 1.0)


def _draw_rounded_box(
    page: pymupdf.Page,
    rect: pymupdf.Rect,
    fill: tuple[float, float, float] = CARD_BG,
    stroke: tuple[float, float, float] | None = BORDER,
    stroke_width: float = 1.0,
    radius: float = 0.05,
) -> None:
    shape = page.new_shape()
    shape.draw_rect(rect, radius=radius)
    shape.finish(color=stroke, fill=fill, width=stroke_width if stroke else 0)
    shape.commit()


def _tb(
    page: pymupdf.Page,
    rect: pymupdf.Rect,
    text: str,
    fontsize: float = 10.5,
    fontname: str = "helv",
    color: tuple[float, float, float] = TEXT_DARK,
    lineheight: float = 1.32,
    align: int = pymupdf.TEXT_ALIGN_LEFT,
) -> float:
    return page.insert_textbox(
        rect,
        text,
        fontsize=fontsize,
        fontname=fontname,
        color=color,
        lineheight=lineheight,
        align=align,
    )


def _add_header_footer(
    page: pymupdf.Page,
    title: str,
    subtitle: str,
    slide_num: int,
    total_slides: int,
    tag: str,
) -> None:
    page.draw_rect(pymupdf.Rect(0, 0, SLIDE_W, SLIDE_H), color=None, fill=BG_LIGHT)
    page.draw_rect(pymupdf.Rect(0, 0, SLIDE_W, 6), color=None, fill=NAVY)
    page.draw_rect(pymupdf.Rect(0, 6, 320, 9), color=None, fill=SAFFRON)
    page.draw_rect(pymupdf.Rect(320, 6, 640, 9), color=None, fill=WHITE)
    page.draw_rect(pymupdf.Rect(640, 6, SLIDE_W, 9), color=None, fill=GREEN)

    page.insert_text((36, 30), tag, fontsize=9.5, fontname="hebo", color=ROYAL)
    page.insert_text((36, 56), title, fontsize=21, fontname="hebo", color=NAVY)
    page.insert_text((36, 75), subtitle, fontsize=11, fontname="helv", color=TEXT_MUTED)
    page.draw_line((36, 86), (SLIDE_W - 36, 86), color=BORDER, width=1.0)

    page.draw_line((36, SLIDE_H - 30), (SLIDE_W - 36, SLIDE_H - 30), color=BORDER, width=0.8)
    page.insert_text(
        (36, SLIDE_H - 13),
        "Vernacular Voice-First Rights & Paperwork Copilot (V1 - Hindi Belt) | Sovereign AI4Bharat + RB-IOS 2026",
        fontsize=8.5,
        fontname="helv",
        color=TEXT_MUTED,
    )
    page.insert_text(
        (SLIDE_W - 88, SLIDE_H - 13),
        f"Slide {slide_num} / {total_slides}",
        fontsize=9,
        fontname="hebo",
        color=NAVY,
    )


def _draw_card(
    page: pymupdf.Page,
    rect: pymupdf.Rect,
    heading: str,
    paragraphs: list[str],
    accent: tuple[float, float, float] = ROYAL,
    fill: tuple[float, float, float] = CARD_BG,
    heading_size: float = 12.5,
    body_size: float = 10.0,
) -> None:
    _draw_rounded_box(page, rect, fill=fill, stroke=BORDER, stroke_width=1.0, radius=0.04)
    page.draw_rect(pymupdf.Rect(rect.x0, rect.y0, rect.x0 + 5, rect.y1), color=None, fill=accent)
    _tb(
        page,
        pymupdf.Rect(rect.x0 + 14, rect.y0 + 10, rect.x1 - 12, rect.y0 + 44),
        heading,
        fontsize=heading_size,
        fontname="hebo",
        color=NAVY,
    )
    body = "\n".join(paragraphs)
    _tb(
        page,
        pymupdf.Rect(rect.x0 + 14, rect.y0 + 40, rect.x1 - 12, rect.y1 - 10),
        body,
        fontsize=body_size,
        fontname="helv",
        color=TEXT_DARK,
        lineheight=1.32,
    )


def build_presentation(output_path: Path) -> Path:
    doc = pymupdf.open()
    total_slides = 10

    # -------------------------------------------------------------------------
    # SLIDE 1: TITLE & EXECUTIVE SUMMARY
    # -------------------------------------------------------------------------
    p1 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    p1.draw_rect(pymupdf.Rect(0, 0, SLIDE_W, SLIDE_H), color=None, fill=NAVY)
    p1.draw_rect(pymupdf.Rect(0, 0, 14, SLIDE_H), color=None, fill=SAFFRON)
    p1.draw_rect(pymupdf.Rect(14, 0, 22, SLIDE_H), color=None, fill=GREEN)

    p1.insert_text((64, 86), "EXECUTIVE SUMMARY, ARCHITECTURE, DEPENDENCIES & LAUNCH PLAN", fontsize=10.5, fontname="hebo", color=SAFFRON)
    _tb(
        p1,
        pymupdf.Rect(64, 108, 890, 215),
        "Vernacular Voice-First Rights &\nPaperwork Copilot (V1 - Hindi Belt)",
        fontsize=33,
        fontname="hebo",
        color=WHITE,
        lineheight=1.18,
    )
    _tb(
        p1,
        pymupdf.Rect(64, 225, 870, 305),
        "A sovereign, voice-first banking and civic paperwork copilot that turns slow, dialectal spoken\n"
        "conversations into compliant Indian banking forms and RBI Ombudsman complaints -- governed by\n"
        "a deterministic Python Finite State Machine, strict legal citations, and mandatory spoken read-back.",
        fontsize=13.5,
        fontname="helv",
        color=(0.86, 0.90, 0.98),
        lineheight=1.4,
    )

    badges = [
        ("The Problem", "Opaque English forms, paid middlemen & rejections"),
        ("Target Users", "Elderly & rural Hindi-belt citizens + CSC helpers"),
        ("Current Build", "Full V1 monorepo, React PWA & 16/16 passing tests"),
        ("Dependencies & Plan", "AI4Bharat, Wispr Flow, Redis, Qdrant & 3-phase rollout"),
    ]
    bx = 64
    for title_b, sub_b in badges:
        r = pymupdf.Rect(bx, 340, bx + 200, 428)
        _draw_rounded_box(p1, r, fill=(0.08, 0.18, 0.42), stroke=(0.25, 0.40, 0.72), stroke_width=1.2, radius=0.07)
        _tb(p1, pymupdf.Rect(bx + 12, 352, bx + 188, 376), title_b, fontsize=11.5, fontname="hebo", color=SAFFRON)
        _tb(p1, pymupdf.Rect(bx + 12, 378, bx + 188, 420), sub_b, fontsize=9.8, fontname="helv", color=WHITE)
        bx += 212

    p1.insert_text(
        (64, 488),
        "Repository: vernacular-rights-copilot  |  Stack: FastAPI, Pydantic v2, Redis, Qdrant, PyMuPDF, Jinja2, React + Vite + TypeScript",
        fontsize=10,
        fontname="helv",
        color=(0.72, 0.79, 0.92),
    )

    # -------------------------------------------------------------------------
    # SLIDE 2: THE PROBLEM
    # -------------------------------------------------------------------------
    p2 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p2,
        "The Problem: Why Millions Are Locked Out of Basic Banking Rights",
        "Critical civic and banking workflows fail non-English, elderly, and rural citizens",
        2,
        total_slides,
        "01 - THE PROBLEM",
    )

    _draw_card(
        p2,
        pymupdf.Rect(36, 104, 468, 300),
        "Structural Barriers in Indian Banking Workflows",
        [
            "- Opaque English Compliance: RBI Ombudsman portals (CMS), KYC update forms, and branch grievance rules demand formal English, exact IFSC/PIN codes, and legal structure.",
            "- Unforgiving UX for Slow Speakers: Traditional web forms use small fonts and fast voice IVRs cut off elderly citizens who pause mid-thought.",
            "- Costly Middlemen Exploitation: Citizens pay touts and agents for workflows that RBI mandates as 100% free of cost (periodic Re-KYC and RB-IOS complaints).",
            "- Non-Appealable Rejections: Under RB-IOS 2026 Clause 16(1), filing directly with the Ombudsman without a prior bank complaint and 30-day wait leads to non-appealable rejection.",
        ],
        accent=CRIMSON,
    )
    _draw_card(
        p2,
        pymupdf.Rect(492, 104, 924, 300),
        "Why Generic LLM Chatbots Fail Here",
        [
            "- Hallucinated Legal Rules: Unconstrained chatbots invent RBI deadlines or compensation limits, exposing citizens to legal harm.",
            "- Skipping Mandatory Fields: Free-form chat drops digits from 12-16 digit account numbers or mishears IFSC codes without grounding.",
            "- Privacy & Data Residency Risk: Sending Aadhaar/ID digits, phone numbers, or bank account numbers to foreign APIs violates Indian data-residency expectations.",
            "- No Audit Gate: Generating a PDF without slow, digit-by-digit spoken confirmation results in incorrect submissions.",
        ],
        accent=SAFFRON,
    )

    _draw_rounded_box(p2, pymupdf.Rect(36, 318, 924, 490), fill=CARD_ALT, stroke=ROYAL, stroke_width=1.2, radius=0.04)
    p2.insert_text((54, 340), "Our Core Mandate: Deterministic Voice-to-Paperwork Architecture", fontsize=13, fontname="hebo", color=NAVY)
    _tb(
        p2,
        pymupdf.Rect(54, 354, 906, 480),
        "1. Asymmetric Language Pipeline: Accept slow, dialectal Hindi/Hinglish speech -> run legal RAG and validation strictly in English -> respond in calm, respectful Hindi ('aap' tone, under 35s/turn) keeping familiar English banking loanwords intact (KYC, IFSC, passbook, pension, refund).\n"
        "2. Zero Unconstrained Flow: A deterministic Python Finite State Machine (FSM) controls every prompt, validation retry, and document unlock.\n"
        "3. Free Citizen Empowerment: Eliminate middlemen by generating print-ready KYC PDFs, formal English/Hindi complaint letters, and a 30-second spoken submission checklist.",
        fontsize=10.5,
        fontname="helv",
        color=TEXT_DARK,
        lineheight=1.38,
    )

    # -------------------------------------------------------------------------
    # SLIDE 3: YOUR USERS
    # -------------------------------------------------------------------------
    p3 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p3,
        "Your Users: Personas, Dialects & Accessibility Design",
        "Designed for elderly, rural, and semi-literate citizens in the UP & MP Hindi Belt plus CSC helpers",
        3,
        total_slides,
        "02 - TARGET USERS",
    )

    _draw_card(
        p3,
        pymupdf.Rect(36, 104, 318, 340),
        "Persona 1: Unassisted Elderly Citizen",
        [
            "- Profile: Senior citizens (60-80+ yrs) in UP & MP managing pension accounts, Re-KYC freezes, or failed biometric fingerprint scans.",
            "- Pain Points: Small smartphone text, hurried timers, difficulty typing English IFSC/PIN codes.",
            "- Copilot Fit: 20px+ high-contrast UI, single large tap-to-speak mic button, >= 2.5s pause tolerance, 4-digit account chunking, and slow digit-by-digit spoken read-back.",
        ],
        accent=ROYAL,
    )
    _draw_card(
        p3,
        pymupdf.Rect(338, 104, 622, 340),
        "Persona 2: Rural / Semi-Literate User",
        [
            "- Profile: Farmers, pensioners, and DBT beneficiaries speaking regional Hindi-belt accents and mixed Hinglish.",
            "- Pain Points: Unexplained bank debits, abrupt KYC account freezes, fear of losing money to touts.",
            "- Copilot Fit: Plain conversational Hindi ('aap' tone) with zero legalese, clear explanations of free RBI rights, and 30-second spoken action checklists.",
        ],
        accent=GREEN,
    )
    _draw_card(
        p3,
        pymupdf.Rect(642, 104, 924, 340),
        "Persona 3: Family & CSC Helpers",
        [
            "- Profile: Children, village volunteers, or Common Services Centre (CSC) operators assisting applicants.",
            "- Pain Points: Re-entering entire forms when one field is wrong; transcribing long, rambling stories.",
            "- Copilot Fit: Helper dictation mode in DIAGNOSE, top-3 fuzzy PIN/IFSC candidate picker after 2 failures, tap-to-type fallback, and single-row Edit on the Bilingual Verification Card.",
        ],
        accent=SAFFRON,
    )

    _draw_card(
        p3,
        pymupdf.Rect(36, 356, 924, 490),
        "Linguistic & Geographic Scope (V1 Hindi Belt)",
        [
            "- Dialects & Accents Supported: Hindi, English, Hinglish, Awadhi, Bhojpuri, Bundeli, Bagheli, Braj Bhasha, Malwi, and Nimadi.",
            "- Seeded Geography (UP & MP): 29 verified PIN-code entries across Lucknow, Varanasi, Kanpur, Prayagraj, Bhopal, Indore, Jabalpur, Gwalior + surrounding rural tehsils/villages, plus 21 RBI IFSC branches (SBI, PNB, BOB, Union Bank, Canara Bank).",
        ],
        accent=NAVY,
        fill=CARD_ALT,
        body_size=10.2,
    )

    # -------------------------------------------------------------------------
    # SLIDE 4: FIVE SAFETY INVARIANTS & DETERMINISTIC FSM
    # -------------------------------------------------------------------------
    p4 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p4,
        "Core Architecture: Five Safety Invariants & 5-State FSM",
        "Non-negotiable engineering guardrails enforced across backend/app/core/ and speech/",
        4,
        total_slides,
        "03 - ARCHITECTURE & SAFETY",
    )

    fsm_steps = [
        ("1. DIAGNOSE", "Classify KYC vs RB-IOS; retrieve cited RBI rules; safe refusal if score < 0.72.", ROYAL),
        ("2. RIGHTS_EXPLAIN", "Explain verified rights in plain Hindi with citations; ask permission to start.", SAFFRON),
        ("3. SLOT_FILL", "One slot at a time (9 KYC / 10 RB-IOS); 4-digit chunking; PIN/IFSC lookup.", GREEN),
        ("4. READBACK_GATE", "Spell names & read digits one-by-one; single-field Edit; verbal confirm.", CRIMSON),
        ("5. GENERATE", "Unlocked ONLY if readback_confirmed=True; outputs PDF + checklist.", NAVY),
    ]
    fx = 36
    for idx, (ft, fb, fc) in enumerate(fsm_steps):
        r = pymupdf.Rect(fx, 104, fx + 166, 248)
        _draw_rounded_box(p4, r, fill=CARD_BG, stroke=fc, stroke_width=1.5, radius=0.05)
        _draw_rounded_box(p4, pymupdf.Rect(fx, 104, fx + 166, 134), fill=fc, stroke=None, radius=0.03)
        _tb(p4, pymupdf.Rect(fx + 6, 111, fx + 160, 132), ft, fontsize=10, fontname="hebo", color=WHITE, align=pymupdf.TEXT_ALIGN_CENTER)
        _tb(p4, pymupdf.Rect(fx + 10, 142, fx + 156, 242), fb, fontsize=9.5, fontname="helv", color=TEXT_DARK)
        if idx < 4:
            p4.insert_text((fx + 169, 178), "->", fontsize=12, fontname="hebo", color=NAVY)
        fx += 181

    _draw_card(
        p4,
        pymupdf.Rect(36, 266, 468, 490),
        "PII Air-Gap & Mandatory Read-Back Hard Gate",
        [
            "- PII Air-Gap (speech/router.py): Self-hosted AI4Bharat ASR handles ALL turns in SLOT_FILL, READBACK_GATE, GENERATE, and any turn collecting PII (names, DOB, account number, IFSC, mobile, PIN, ID last 4). Wispr Flow API is strictly limited to DIAGNOSE (long_narrative) or non-PII helper_dictation.",
            "- 403 Hard Gate (main.py): POST /api/v1/generate-document returns HTTP 403 Forbidden unless session.readback_confirmed is True and state == 'GENERATE'.",
            "- 24h Ephemeral Auto-Purge (session_store.py): Redis enforces 86400s TTL; DELETE /api/v1/session/{id} wipes Redis state and copilot_artifacts/{id}/ immediately.",
        ],
        accent=CRIMSON,
        body_size=9.7,
    )
    _draw_card(
        p4,
        pymupdf.Rect(492, 266, 924, 490),
        "Voice Preprocessing, Phonetic Repair & TTS Normalizer",
        [
            "- Audio Prep (audio_prep.py): Converts audio to 16kHz mono PCM WAV, applies 80 Hz high-pass noise filter, and enforces >= 2.5s silence tolerance.",
            "- Phonetic Repair (phonetic_repair.py): Uses (raw_transcript, question_prompt, slot_type, glossary) to fix spoken digits and bank prefixes (e.g. spoken 'SBIN' / '226001').",
            "- Pre-TTS Normalizer (tts_normalizer.py): Deterministically expands currency ('Rs 1,500' -> '1500 rupaye' in Devanagari), dates ('15/08/2026' -> Devanagari month), 4-18 digit numbers digit-by-digit, and acronyms ('KYC', 'RBI') before Indic-Parler-TTS (never Romanized Hindi).",
        ],
        accent=ROYAL,
        body_size=9.7,
    )

    # -------------------------------------------------------------------------
    # SLIDE 5: GROUNDED LEGAL RAG & RB-IOS ADMISSIBILITY
    # -------------------------------------------------------------------------
    p5 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p5,
        "Grounded Legal RAG & RB-IOS 2026 Admissibility Interceptor",
        "Zero-hallucination citations (score >= 0.72) and upfront Clause 10 / 16(1) protection",
        5,
        total_slides,
        "04 - LEGAL GROUNDING",
    )

    _draw_card(
        p5,
        pymupdf.Rect(36, 104, 468, 300),
        "Authoritative RBI Knowledge Base (data/rbi_pdfs/)",
        [
            "- rbios_2026_scheme.md (4 Clauses):",
            "  * Clause 3: 100% cost-free filing (no lawyer/middleman), official RBI CMS portal & Toll-Free 14448.",
            "  * Clause 10: Mandatory prior written bank complaint + 30-day wait (or rejection) + 90-day escalation window.",
            "  * Clause 14: Binding Award + compensation up to Rs. 3 lakh for harassment, expenses, and loss of time.",
            "  * Clause 16(1): Non-appealable rejection if Clause 10 fails.",
            "- rbi_kyc_master_directions.md (3 Sections): Periodic KYC (10/8/2 yrs), self-declaration when unchanged, 70+ doorstep/V-CIP/assisted KYC, 3-month notice before freeze.",
        ],
        accent=ROYAL,
        body_size=9.5,
    )
    _draw_card(
        p5,
        pymupdf.Rect(36, 316, 468, 490),
        "Hybrid Retrieval & 0.72 Safe Refusal (rag/)",
        [
            "- Hybrid Engine (ingest.py & retriever.py): Combines Qdrant vector search with deterministic BM25 lexical + cosine similarity fallback for offline CPU reliability.",
            "- Strict 0.72 Threshold: Out-of-scope queries (e.g. land registry or passport renewal) score < 0.72 -> returns is_refusal=True, citations=[], and deterministic Hindi safe refusal directing to the bank branch or RBI 14448.",
        ],
        accent=CRIMSON,
        body_size=9.8,
    )

    _draw_card(
        p5,
        pymupdf.Rect(492, 104, 924, 490),
        "RB-IOS Clause 10 / 16(1) Admissibility Decision Matrix",
        [
            "check_rbios_admissibility() prevents premature, non-appealable Clause 16(1) rejections:",
            "",
            "1. CASE A - Blocked / Auto-Downgraded (LEVEL_1_BANK_BRANCH):",
            "   Trigger: No prior written bank complaint OR < 30 days elapsed without a bank reply.",
            "   Action: Explains Clause 10 in plain Hindi and drafts a Level-1 Written Complaint to the Bank Branch Manager.",
            "",
            "2. CASE B - Approved (LEVEL_2_RBI_OMBUDSMAN):",
            "   Trigger: >= 30 days elapsed with no reply OR bank gave a rejection/unsatisfactory reply (within 90 days).",
            "   Action: Approves Level-2 Ombudsman letter citing Clause 10 and Clause 14 (up to Rs. 3 lakh compensation).",
            "",
            "3. CASE C - Statutory Limitation Warning (> 90 Days Elapsed):",
            "   Trigger: > 90 days elapsed since bank complaint/reply.",
            "   Action: Flags a bilingual 90-day statutory deadline warning so citizens attach a condonation-of-delay explanation and submit immediately.",
        ],
        accent=GREEN,
        fill=SUCCESS_BG,
        body_size=9.8,
    )

    # -------------------------------------------------------------------------
    # SLIDE 6: CURRENT BUILD — WORKFLOWS, DOCUMENT ENGINE & PWA
    # -------------------------------------------------------------------------
    p6 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p6,
        "Current Build: Document Engine, APIs & Elder-Friendly PWA",
        "Implemented V1 deliverables verified with 16/16 passing tests and clean frontend production build",
        6,
        total_slides,
        "05 - CURRENT WORK & FEATURES",
    )

    _draw_card(
        p6,
        pymupdf.Rect(36, 104, 468, 490),
        "Backend Workflows & Document Engine (backend/)",
        [
            "- Workflow 1 - Bank KYC / Senior Citizen Update PDF (pdf_filler.py): Fills 18 AcroForm fields in bank_kyc_update.pdf, detects Devanagari fonts (with clean Latin transliteration fallback to prevent blank glyph boxes), and flattens pages into non-editable PDFs under copilot_artifacts/{session_id}/.",
            "- Workflow 2 - RB-IOS 2026 Grievance Package (grievance_gen.py): Renders tailored English letters (LEVEL_1_BANK_BRANCH vs LEVEL_2_RBI_OMBUDSMAN), plain-Hindi summary copy, printable PDF, and TTS-normalized 30-second spoken checklist.",
            "- 10 FastAPI Endpoints (main.py): /health, /session (POST/GET/DELETE), /voice-turn, /edit-field, /confirm-readback, /generate-document, /documents/{sid}/{file}, /consent-log.",
            "- Test Suite (pytest -v): 16/16 passing tests in 1.80s across FSM gates, ASR air-gap, TTS normalizer, RB-IOS 10/32/95-day rules, 0.72 safe refusal, and flattened PDFs.",
        ],
        accent=ROYAL,
        body_size=9.6,
    )
    _draw_card(
        p6,
        pymupdf.Rect(492, 104, 924, 490),
        "Elder-Friendly React + Vite + TypeScript PWA (frontend/)",
        [
            "- Accessible High-Contrast UI: 20px+ base typography, #0A0A0A text on #FFFDF5 background, 112px tall dominant mic button, and 5-step progress indicator.",
            "- Voice & Audio Controls: Press-to-talk MediaRecorder, Replay Audio button on every turn, and 'Long Narrative (Hinglish)' toggle strictly scoped to DIAGNOSE.",
            "- Bilingual Verification Card (READBACK_GATE): Shows Hindi field labels with exact captured values, per-row Edit button (no restart needed), and explicit Confirm & Generate button.",
            "- Helper & Fallback Controls: Displays top-3 fuzzy PIN/IFSC candidate buttons and tap-to-type input after 2 validation failures.",
            "- Final Delivery & Privacy Wipe: One-tap PDF Download, WhatsApp Share, Copy Letter Text, and always-visible header Delete Data button.",
            "- Build Status: tsc -b && vite build passed with 0 errors (496ms).",
        ],
        accent=SAFFRON,
        body_size=9.6,
    )

    # -------------------------------------------------------------------------
    # SLIDE 7: WHAT IT DEPENDS ON (DEPENDENCIES & PREREQUISITES)
    # -------------------------------------------------------------------------
    p7 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p7,
        "What It Depends On: Technical, Model, Data & Operational Dependencies",
        "Explicit external services, sovereign infrastructure, and datasets required to run V1 -> Production",
        7,
        total_slides,
        "06 - DEPENDENCIES",
    )

    deps = [
        (
            "1. Sovereign AI Models (Indian Hosting)",
            [
                "- Self-hosted AI4Bharat stack on Indian GPU nodes (for PROVIDER_MODE=live): IndicConformer (600M ASR), IndicTrans2 (200M/1B translation), and Indic-Parler-TTS.",
                "- Optional grounded LLM endpoint for phonetic_repair.py (never controls FSM).",
                "- Offline dev/CI runs CPU-only via deterministic mock_providers.py.",
            ],
            CRIMSON,
        ),
        (
            "2. External APIs & Cloud Infrastructure",
            [
                "- Wispr Flow Voice Interface API (WISPR_FLOW_API_KEY / JWT secret): Used strictly for non-PII long_narrative cleanup in DIAGNOSE or helper_dictation.",
                "- Redis 7 (24h / 86400s TTL ephemeral state) & Qdrant Vector DB (local container or managed cluster), both orchestrated via docker-compose.yml.",
            ],
            ROYAL,
        ),
        (
            "3. Authoritative Data & Regulatory Sources",
            [
                "- RBI Rulebooks: Official RB-IOS 2026 Scheme & RBI Master Direction on KYC (stored and versioned in data/rbi_pdfs/).",
                "- Address & Branch Registries: India Post PIN-code directory and RBI IFSC directory (seeded with 29 UP/MP PINs and 21 IFSCs; full national sync needed for pan-India rollout).",
            ],
            GREEN,
        ),
        (
            "4. Client & Field Ecosystem Dependencies",
            [
                "- Citizen / Helper Device: Smartphone browser with microphone permission (HTTPS required for MediaRecorder in production) or WhatsApp Business API for voice notes.",
                "- Physical Submission & Fonts: NotoSansDevanagari TTF bundled in production Docker image; access to a home/CSC printer for physical branch copies.",
            ],
            SAFFRON,
        ),
    ]

    coords = [
        pymupdf.Rect(36, 104, 468, 286),
        pymupdf.Rect(492, 104, 924, 286),
        pymupdf.Rect(36, 304, 468, 490),
        pymupdf.Rect(492, 304, 924, 490),
    ]
    for rect, (hd, body, acc) in zip(coords, deps):
        _draw_card(p7, rect, hd, body, accent=acc, body_size=9.7)

    # -------------------------------------------------------------------------
    # SLIDE 8: LAUNCH PLAN — PHASED GO-TO-MARKET & ROLLOUT
    # -------------------------------------------------------------------------
    p8 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p8,
        "Launch Plan: 3-Phase Rollout from Controlled Pilot to Pan-India Scale",
        "Structured deployment balancing safety audits, live GPU bring-up, and field adoption via CSCs",
        8,
        total_slides,
        "07 - LAUNCH PLAN",
    )

    phases = [
        (
            "Phase 1: Controlled Alpha (Weeks 1-4)",
            [
                "- Scope: Deploy current V1 stack (FastAPI + Redis + Qdrant + React PWA) in Docker with PROVIDER_MODE=mock -> staged live AI4Bharat endpoints.",
                "- Geography: 8 UP/MP cities & rural tehsils (Lucknow, Varanasi, Kanpur, Prayagraj, Bhopal, Indore, Jabalpur, Gwalior).",
                "- Activities: Bundle NotoSansDevanagari font, integrate ONNX Silero VAD + ffmpeg codec transcoding, and run usability sessions with 20-30 elderly volunteers & CSC operators.",
                "- Exit Gate: 100% pass on adversarial safety tests, < 3s end-to-end turn latency, zero PII leakage.",
            ],
            ROYAL,
        ),
        (
            "Phase 2: Assisted CSC Beta (Months 2-3)",
            [
                "- Scope: Partner with 10-25 Common Services Centres (CSCs) / Bank Mitras in UP & MP for real-world assisted KYC & RB-IOS grievance drafting.",
                "- Engineering: Sync full India Post PIN directory (~1.5 lakh offices) & RBI IFSC registry (~1.6 lakh branches); launch WhatsApp Voice-Note channel.",
                "- Activities: Collect opt-in anonymized dialect corrections (/api/v1/consent-log) to improve Awadhi/Bhojpuri/Bundeli/Malwi recognition.",
                "- Exit Gate: >= 90% first-pass slot accuracy, zero premature Clause 16(1) Ombudsman filings.",
            ],
            SAFFRON,
        ),
        (
            "Phase 3: Public & Pan-India Scale (Months 4-6+)",
            [
                "- Scope: Open self-serve mobile PWA + WhatsApp bot across Hindi Belt, then expand to 22 scheduled Indian languages via AI4Bharat.",
                "- Compliance & Partnerships: Complete CERT-In security audit & DPDP Act privacy review; align outputs with RBI CMS & CPGRAMS formats.",
                "- Success KPIs: Number of free KYC/RB-IOS forms generated, middleman fees saved, and verified resolution rate within 30 days.",
            ],
            GREEN,
        ),
    ]

    px = 36
    for hd, body, acc in phases:
        _draw_card(p8, pymupdf.Rect(px, 104, px + 286, 490), hd, body, accent=acc, heading_size=11.5, body_size=9.5)
        px += 296

    # -------------------------------------------------------------------------
    # SLIDE 9: FUTURE SCOPE — TECHNICAL & PRODUCT EXPANSION
    # -------------------------------------------------------------------------
    p9 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p9,
        "Future Scope: Technical Hardening & New Civic Workflows",
        "Extending the deterministic FSM + grounded RAG engine to high-impact citizen pain points",
        9,
        total_slides,
        "08 - FUTURE SCOPE",
    )

    _draw_card(
        p9,
        pymupdf.Rect(36, 104, 468, 290),
        "Near-Term Engineering Upgrades",
        [
            "- Live GPU Serving: Host IndicConformer 600M, IndicTrans2 1B, and Indic-Parler-TTS on Indian GPU clouds with autoscaling and health circuit-breakers.",
            "- Robust Audio Pipeline: Real ONNX Silero VAD + ffmpeg Opus/WebM -> 16kHz PCM WAV transcoding for low-end Android phones.",
            "- Automated Dialect Evals: Build synthetic noise + UP/MP accent benchmark datasets from opt-in consent logs.",
        ],
        accent=ROYAL,
        body_size=9.8,
    )
    _draw_card(
        p9,
        pymupdf.Rect(492, 104, 924, 290),
        "Omnichannel Access (WhatsApp & Offline)",
        [
            "- WhatsApp Business Voice Bot: Enable asynchronous voice-note intake, slow Hindi read-back voice notes, and PDF delivery inside WhatsApp.",
            "- Offline-Resilient CSC Mode: Service-worker caching for rural low-bandwidth centres with zero-retention local wipe.",
            "- Direct Portal Export: Generate JSON/attachment bundles compatible with RBI CMS and CPGRAMS portals.",
        ],
        accent=GREEN,
        body_size=9.8,
    )
    _draw_card(
        p9,
        pymupdf.Rect(36, 306, 924, 490),
        "New Citizen Paperwork & Rights Workflows (V2 - V3 Roadmap)",
        [
            "- UPI & Cyber Fraud Rapid Triage: Guided voice intake for unauthorized debit reversals (NPCI/RBI zero-liability rules) and Cyber Crime Helpline 1930.",
            "- Senior Citizen Pension & Life Certificate: Doorstep banking requests and Jeevan Pramaan / pension grievance drafter.",
            "- Welfare & DBT Grievances: PM-KISAN payment failure, MGNREGA wage delay, and Ration Card (NFSA) appeals.",
            "- EPFO & Insurance Ombudsman: Expand grounded RAG knowledge base to EPFO withdrawal disputes and Bima Lokpal rules across 22 languages.",
        ],
        accent=SAFFRON,
        fill=CARD_ALT,
        body_size=10.0,
    )

    # -------------------------------------------------------------------------
    # SLIDE 10: SUMMARY & VERIFICATION PROOF
    # -------------------------------------------------------------------------
    p10 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p10,
        "Verification Summary & Repository Readiness",
        "All V1 code, tests, PDF generators, and React PWA are implemented and verified in Git",
        10,
        total_slides,
        "09 - VERIFICATION & SUMMARY",
    )

    rows = [
        ("Deterministic FSM & Validators", "fsm.py, schemas.py, validators.py", "5 states, 4-digit chunking, 29 UP/MP PINs, 21 IFSCs"),
        ("PII Air-Gap & Speech Pipeline", "router.py, audio_prep.py, tts_normalizer.py", "AI4Bharat for all PII; Wispr Flow only in DIAGNOSE/helper"),
        ("Hybrid RAG & RB-IOS Rules", "ingest.py, retriever.py, data/rbi_pdfs/", "BM25+cosine, 0.72 safe refusal, Clause 10/14/16(1)"),
        ("Unicode PDF & Grievance Gen", "pdf_filler.py, grievance_gen.py", "Flattened KYC PDFs in copilot_artifacts/, 30s checklist"),
        ("FastAPI & Ephemeral Store", "main.py, session_store.py, docker-compose.yml", "10 endpoints, 403 readback gate, 24h TTL & DELETE wipe"),
        ("High-Contrast React PWA", "frontend/src/App.tsx, api.ts, styles.css", "tsc -b && vite build passed (0 errors, 496ms)"),
    ]

    ty = 104
    _draw_rounded_box(p10, pymupdf.Rect(36, ty, 924, ty + 28), fill=NAVY, stroke=None, radius=0.02)
    p10.insert_text((48, ty + 18), "Component", fontsize=10, fontname="hebo", color=WHITE)
    p10.insert_text((295, ty + 18), "Key Modules", fontsize=10, fontname="hebo", color=WHITE)
    p10.insert_text((560, ty + 18), "Verified Capabilities", fontsize=10, fontname="hebo", color=WHITE)

    ry = ty + 30
    for idx, (c1, c2, c3) in enumerate(rows):
        row_bg = WHITE if idx % 2 == 0 else CARD_ALT
        _draw_rounded_box(p10, pymupdf.Rect(36, ry, 924, ry + 32), fill=row_bg, stroke=BORDER, stroke_width=0.6, radius=0.01)
        p10.insert_text((48, ry + 20), c1, fontsize=9.5, fontname="hebo", color=NAVY)
        p10.insert_text((295, ry + 20), c2, fontsize=9.0, fontname="cour", color=TEXT_DARK)
        p10.insert_text((560, ry + 20), c3, fontsize=9.0, fontname="helv", color=GREEN)
        ry += 33

    _draw_card(
        p10,
        pymupdf.Rect(36, 344, 468, 490),
        "Automated Verification (pytest -v)",
        [
            "- 16 / 16 tests PASSED in 1.80s (pytest.ini configured).",
            "- Verified: HTTP 403 gate before read-back, 0.72 safe refusal on out-of-scope queries, Hinglish Wispr->AI4Bharat air-gap, 10/32/95-day RB-IOS rules, non-editable flattened KYC PDF, and session wipe.",
        ],
        accent=GREEN,
        fill=SUCCESS_BG,
        body_size=9.8,
    )
    _draw_card(
        p10,
        pymupdf.Rect(492, 344, 924, 490),
        "How to Run Locally Today",
        [
            "- Copy env: cp .env.example .env (PROVIDER_MODE=mock runs offline on CPU).",
            "- Backend: PYTHONPATH=backend backend/.venv/bin/uvicorn app.main:app --reload",
            "- Frontend: npm --prefix frontend run dev  (or docker compose up --build).",
        ],
        accent=ROYAL,
        fill=CARD_ALT,
        body_size=9.8,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path), deflate=True)
    doc.close()
    return output_path


if __name__ == "__main__":
    out_file = Path(__file__).resolve().parent / "Vernacular_Rights_Copilot_Presentation.pdf"
    result = build_presentation(out_file)
    print(f"Generated presentation PDF: {result}")
