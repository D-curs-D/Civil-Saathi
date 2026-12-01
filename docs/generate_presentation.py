"""Generate a 10-slide 16:9 widescreen PDF presentation for Vernacular Rights Copilot (V1)."""

import html as html_lib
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
WHITE = (1.0, 1.0, 1.0)


def _hex(rgb: tuple[float, float, float]) -> str:
    return "#{:02x}{:02x}{:02x}".format(
        int(round(rgb[0] * 255)),
        int(round(rgb[1] * 255)),
        int(round(rgb[2] * 255)),
    )


def _draw_rounded_box(
    page: pymupdf.Page,
    rect: pymupdf.Rect,
    fill: tuple[float, float, float] = CARD_BG,
    stroke: tuple[float, float, float] | None = BORDER,
    stroke_width: float = 1.0,
    radius: float = 0.06,
) -> None:
    shape = page.new_shape()
    shape.draw_rect(rect, radius=radius)
    shape.finish(
        color=stroke,
        fill=fill,
        width=stroke_width if stroke else 0,
    )
    shape.commit()


def _htmlbox(
    page: pymupdf.Page,
    rect: pymupdf.Rect,
    body_html: str,
    css: str = "",
) -> None:
    base_css = (
        "* { font-family: sans-serif; margin: 0; padding: 0; box-sizing: border-box; }\n"
        "code { font-family: monospace; background: #eef2f8; padding: 1px 3px; border-radius: 3px; font-size: 92%; }\n"
        "ul { margin-left: 14px; margin-top: 2px; }\n"
        "li { margin-bottom: 4px; line-height: 1.32; }\n"
    )
    page.insert_htmlbox(rect, body_html, css=base_css + css, scale_low=0.85)


def _add_header_footer(
    page: pymupdf.Page,
    title: str,
    subtitle: str,
    slide_num: int,
    total_slides: int,
    tag: str = "VERNACULAR RIGHTS COPILOT • V1",
) -> None:
    page.draw_rect(pymupdf.Rect(0, 0, SLIDE_W, SLIDE_H), color=None, fill=BG_LIGHT)
    page.draw_rect(pymupdf.Rect(0, 0, SLIDE_W, 6), color=None, fill=NAVY)
    page.draw_rect(pymupdf.Rect(0, 6, 320, 9), color=None, fill=SAFFRON)
    page.draw_rect(pymupdf.Rect(320, 6, 640, 9), color=None, fill=WHITE)
    page.draw_rect(pymupdf.Rect(640, 6, SLIDE_W, 9), color=None, fill=GREEN)

    _htmlbox(
        page,
        pymupdf.Rect(36, 18, SLIDE_W - 36, 86),
        f"<div style='font-size:9.5px;font-weight:bold;color:{_hex(ROYAL)};letter-spacing:0.6px;'>{html_lib.escape(tag)}</div>"
        f"<div style='font-size:21px;font-weight:bold;color:{_hex(NAVY)};margin-top:2px;'>{html_lib.escape(title)}</div>"
        f"<div style='font-size:11.5px;color:#525c70;margin-top:2px;'>{html_lib.escape(subtitle)}</div>",
    )
    page.draw_line((36, 88), (SLIDE_W - 36, 88), color=BORDER, width=1.0)

    page.draw_line((36, SLIDE_H - 30), (SLIDE_W - 36, SLIDE_H - 30), color=BORDER, width=0.8)
    _htmlbox(
        page,
        pymupdf.Rect(36, SLIDE_H - 25, SLIDE_W - 120, SLIDE_H - 6),
        "<div style='font-size:8.8px;color:#525c70;'>Vernacular Voice-First Rights &amp; Paperwork Copilot (Hindi Belt) • Sovereign AI4Bharat + RB-IOS 2026</div>",
    )
    _htmlbox(
        page,
        pymupdf.Rect(SLIDE_W - 110, SLIDE_H - 25, SLIDE_W - 36, SLIDE_H - 6),
        f"<div style='font-size:9.2px;font-weight:bold;color:{_hex(NAVY)};text-align:right;'>Slide {slide_num} / {total_slides}</div>",
    )


def _draw_card(
    page: pymupdf.Page,
    rect: pymupdf.Rect,
    heading: str,
    body_html: str,
    accent: tuple[float, float, float] = ROYAL,
    fill: tuple[float, float, float] = CARD_BG,
    heading_size: float = 13,
    body_size: float = 10.2,
) -> None:
    _draw_rounded_box(page, rect, fill=fill, stroke=BORDER, stroke_width=1.0, radius=0.04)
    stripe = pymupdf.Rect(rect.x0, rect.y0, rect.x0 + 5, rect.y1)
    page.draw_rect(stripe, color=None, fill=accent)

    _htmlbox(
        page,
        pymupdf.Rect(rect.x0 + 14, rect.y0 + 10, rect.x1 - 12, rect.y0 + 36),
        f"<div style='font-size:{heading_size}px;font-weight:bold;color:{_hex(NAVY)};'>{heading}</div>",
    )
    _htmlbox(
        page,
        pymupdf.Rect(rect.x0 + 14, rect.y0 + 36, rect.x1 - 12, rect.y1 - 10),
        f"<div style='font-size:{body_size}px;color:#141923;line-height:1.36;'>{body_html}</div>",
    )


def build_presentation(output_path: Path) -> Path:
    doc = pymupdf.open()
    total_slides = 10

    # -------------------------------------------------------------------------
    # SLIDE 1: TITLE HERO
    # -------------------------------------------------------------------------
    p1 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    p1.draw_rect(pymupdf.Rect(0, 0, SLIDE_W, SLIDE_H), color=None, fill=NAVY)
    p1.draw_rect(pymupdf.Rect(0, 0, 14, SLIDE_H), color=None, fill=SAFFRON)
    p1.draw_rect(pymupdf.Rect(14, 0, 22, SLIDE_H), color=None, fill=GREEN)

    _htmlbox(
        p1,
        pymupdf.Rect(64, 78, 890, 305),
        f"<div style='font-size:11px;font-weight:bold;color:{_hex(SAFFRON)};letter-spacing:0.8px;'>PROJECT ARCHITECTURE, CURRENT BUILD &amp; FUTURE SCOPE</div>"
        "<div style='font-size:33px;font-weight:bold;color:#ffffff;line-height:1.18;margin-top:10px;'>"
        "Vernacular Voice-First Rights &amp;<br/>Paperwork Copilot (V1 — Hindi Belt)</div>"
        "<div style='font-size:14.5px;color:#dbe5fa;line-height:1.42;margin-top:16px;'>"
        "Turning slow, dialectal spoken conversations into compliant Indian banking paperwork<br/>"
        "with deterministic state control, strict RBI legal grounding, Indian data residency,<br/>"
        "and mandatory spoken read-back verification.</div>",
    )

    badges = [
        ("Deterministic 5-State FSM", "Zero unconstrained chatbot flow"),
        ("PII Air-Gap Dual ASR", "Self-hosted AI4Bharat + Wispr Flow"),
        ("RB-IOS 2026 &amp; RBI KYC", "Cited RAG + 0.72 safe refusal"),
        ("16 / 16 Tests Passing", "FastAPI + PyMuPDF + React PWA"),
    ]
    bx = 64
    for title_b, sub_b in badges:
        r = pymupdf.Rect(bx, 342, bx + 200, 424)
        _draw_rounded_box(p1, r, fill=(0.08, 0.18, 0.42), stroke=(0.25, 0.40, 0.72), stroke_width=1.2, radius=0.08)
        _htmlbox(
            p1,
            pymupdf.Rect(bx + 12, 353, bx + 188, 418),
            f"<div style='font-size:11.5px;font-weight:bold;color:{_hex(SAFFRON)};'>{title_b}</div>"
            f"<div style='font-size:10px;color:#ffffff;margin-top:6px;line-height:1.3;'>{sub_b}</div>",
        )
        bx += 212

    _htmlbox(
        p1,
        pymupdf.Rect(64, 476, 896, 505),
        "<div style='font-size:10px;color:#b8c9eb;'>Repository: vernacular-rights-copilot &nbsp;|&nbsp; Stack: FastAPI, Pydantic v2, Redis, Qdrant, PyMuPDF, Jinja2, React + Vite + TypeScript</div>",
    )

    # -------------------------------------------------------------------------
    # SLIDE 2: PROBLEM STATEMENT & CORE MANDATE
    # -------------------------------------------------------------------------
    p2 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p2,
        "Core Problem, Target Personas & Asymmetric Voice Pipeline",
        "Bridging the gap between spoken regional dialects and rigid English banking compliance",
        2,
        total_slides,
        "01 • PROBLEM & MANDATE",
    )

    _draw_card(
        p2,
        pymupdf.Rect(36, 105, 468, 296),
        "Why Citizens Get Locked Out Today",
        "<ul>"
        "<li><b>Opaque English Rules:</b> Banking &amp; RBI portals demand formal English, exact IFSC/PIN codes, and statutory prerequisites.</li>"
        "<li><b>Elderly Exclusion:</b> Fast IVRs and small web forms cut off slow speakers or cause technical rejections.</li>"
        "<li><b>Paid Middlemen:</b> Citizens pay agents for free statutory workflows (KYC updates, RB-IOS complaints).</li>"
        "<li><b>Non-Appealable Rejections:</b> Unvetted filing mistakes trigger Clause 16(1) rejections under RB-IOS.</li>"
        "</ul>",
        accent=CRIMSON,
    )
    _draw_card(
        p2,
        pymupdf.Rect(492, 105, 924, 296),
        "V1 Scope: Hindi Belt Users &amp; Dialects",
        "<ul>"
        "<li><b>Languages &amp; Accents:</b> Hindi, English, Hinglish + UP/MP dialects (Awadhi, Bhojpuri, Bundeli, Bagheli, Braj Bhasha, Malwi, Nimadi).</li>"
        "<li><b>Preserved Loanwords:</b> Retains familiar terms intact (KYC, IFSC, passbook, nominee, pension, refund, branch).</li>"
        "<li><b>Target Personas:</b> Unassisted elderly or semi-literate smartphone users + family or CSC helpers.</li>"
        "<li><b>Press-to-Talk &amp; ≥ 2.5s VAD:</b> Ensures elderly speakers are never cut off mid-sentence.</li>"
        "</ul>",
        accent=ROYAL,
    )

    _draw_rounded_box(p2, pymupdf.Rect(36, 314, 924, 488), fill=CARD_ALT, stroke=ROYAL, stroke_width=1.2, radius=0.04)
    _htmlbox(
        p2,
        pymupdf.Rect(54, 323, 900, 348),
        f"<div style='font-size:13.5px;font-weight:bold;color:{_hex(NAVY)};'>The Asymmetric Processing Pipeline</div>",
    )

    stages = [
        ("1. Citizen Speaks", "Dialectal Hindi, Hinglish, or accented speech (slow pace, pauses ≥ 2.5s)"),
        ("2. English Legal Core", "IndicTrans2 translates to EN; Hybrid RAG &amp; RB-IOS rules validated strictly in English"),
        ("3. Plain Hindi Reply", "Slow, respectful 'aap' tone (&lt; 35s/turn), zero legalese, English loanwords kept"),
        ("4. Compliant Output", "Flattened KYC PDF &amp; formal English/Hindi RB-IOS complaint letters"),
    ]
    sx = 54
    for idx, (st_t, st_b) in enumerate(stages):
        box = pymupdf.Rect(sx, 356, sx + 195, 472)
        _draw_rounded_box(p2, box, fill=WHITE, stroke=BORDER, stroke_width=1.0, radius=0.06)
        _htmlbox(
            p2,
            pymupdf.Rect(sx + 10, 366, sx + 185, 464),
            f"<div style='font-size:11px;font-weight:bold;color:{_hex(ROYAL)};'>{st_t}</div>"
            f"<div style='font-size:10px;color:#141923;margin-top:6px;line-height:1.35;'>{st_b}</div>",
        )
        if idx < 3:
            _htmlbox(
                p2,
                pymupdf.Rect(sx + 198, 402, sx + 218, 426),
                f"<div style='font-size:15px;font-weight:bold;color:{_hex(SAFFRON)};text-align:center;'>→</div>",
            )
        sx += 220

    # -------------------------------------------------------------------------
    # SLIDE 3: FIVE NON-NEGOTIABLE SAFETY INVARIANTS
    # -------------------------------------------------------------------------
    p3 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p3,
        "Five Non-Negotiable Architectural & Safety Invariants",
        "Defensive systems engineering enforced in code and verified by automated adversarial tests",
        3,
        total_slides,
        "02 • SAFETY & COMPLIANCE",
    )

    invariants = [
        (
            "1. No Unconstrained Chatbot",
            "Deterministic Python Finite State Machine (<code>backend/app/core/fsm.py</code>) governs every turn, slot prompt, validation retry, and unlock. The LLM never controls conversation flow.",
            ROYAL,
        ),
        (
            "2. PII Air-Gap on External APIs",
            "Self-hosted <b>AI4Bharat</b> handles all <code>SLOT_FILL</code>, <code>READBACK_GATE</code>, and PII turns. <b>Wispr Flow API</b> is strictly restricted to <code>DIAGNOSE</code> (<code>long_narrative</code>) or non-PII <code>helper_dictation</code>.",
            CRIMSON,
        ),
        (
            "3. Mandatory Read-Back Hard Gate",
            "<code>POST /api/v1/generate-document</code> returns HTTP <b>403 Forbidden</b> unless <code>session.readback_confirmed is True</code> and <code>session.state == 'GENERATE'</code>.",
            GREEN,
        ),
        (
            "4. Zero-Hallucination Legal Grounding",
            "Every banking/civic rule cites <code>document_name</code>, <code>clause_id</code>, and <code>effective_date</code>. Scores <b>&lt; 0.72</b> trigger deterministic safe refusal directing citizens to their bank branch or RBI Helpline <b>14448</b>.",
            SAFFRON,
        ),
        (
            "5. Ephemeral Citizen Data (24h TTL)",
            "All session state, captured PII, and generated artifacts enforce a strict <b>86400s (24h)</b> Redis TTL auto-purge, plus immediate <code>DELETE /api/v1/session/{id}</code> wipe of Redis &amp; <code>copilot_artifacts/</code>.",
            NAVY,
        ),
    ]

    for i in range(3):
        x0 = 36 + i * 302
        _draw_card(
            p3,
            pymupdf.Rect(x0, 106, x0 + 286, 286),
            invariants[i][0],
            invariants[i][1],
            accent=invariants[i][2],
            heading_size=12.5,
            body_size=10.5,
        )
    for j in range(2):
        x0 = 36 + j * 452
        _draw_card(
            p3,
            pymupdf.Rect(x0, 304, x0 + 436, 486),
            invariants[3 + j][0],
            invariants[3 + j][1],
            accent=invariants[3 + j][2],
            heading_size=13,
            body_size=10.8,
        )

    # -------------------------------------------------------------------------
    # SLIDE 4: DETERMINISTIC FSM & VOICE FLOW
    # -------------------------------------------------------------------------
    p4 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p4,
        "Deterministic 5-State Voice Flow & Validation Mechanics",
        "Structured turn-by-turn slot acquisition replacing error-prone free-form chat",
        4,
        total_slides,
        "03 • WORKFLOW ENGINE",
    )

    fsm_steps = [
        ("1. DIAGNOSE", "Classify intent (KYC vs RB-IOS Grievance); retrieve cited RBI rules; safe refusal if score &lt; 0.72.", ROYAL),
        ("2. RIGHTS_EXPLAIN", "Explain verified rights in plain respectful Hindi with citations; await verbal confirmation.", SAFFRON),
        ("3. SLOT_FILL", "One question at a time (9 KYC / 10 RB-IOS slots); 4-digit account chunking; PIN &amp; IFSC grounding.", GREEN),
        ("4. READBACK_GATE", "Spell names &amp; read numbers digit-by-digit; single-field Edit; require verbal approval.", CRIMSON),
        ("5. GENERATE", "Unlocked ONLY after <code>readback_confirmed</code>; output PDF, letters &amp; 30s checklist.", NAVY),
    ]
    fx = 36
    for idx, (ft, fb, fc) in enumerate(fsm_steps):
        r = pymupdf.Rect(fx, 106, fx + 166, 260)
        _draw_rounded_box(p4, r, fill=CARD_BG, stroke=fc, stroke_width=1.6, radius=0.06)
        _draw_rounded_box(p4, pymupdf.Rect(fx, 106, fx + 166, 138), fill=fc, stroke=None, radius=0.04)
        _htmlbox(
            p4,
            pymupdf.Rect(fx + 6, 113, fx + 160, 134),
            f"<div style='font-size:10.5px;font-weight:bold;color:#ffffff;text-align:center;'>{ft}</div>",
        )
        _htmlbox(
            p4,
            pymupdf.Rect(fx + 10, 145, fx + 156, 252),
            f"<div style='font-size:9.8px;color:#141923;line-height:1.35;'>{fb}</div>",
        )
        if idx < 4:
            _htmlbox(
                p4,
                pymupdf.Rect(fx + 166, 174, fx + 181, 198),
                f"<div style='font-size:13px;font-weight:bold;color:{_hex(NAVY)};text-align:center;'>→</div>",
            )
        fx += 181

    _draw_card(
        p4,
        pymupdf.Rect(36, 280, 468, 488),
        "Noise, Accents &amp; Misheard Input Resilience",
        "<ul>"
        "<li><b>Audio Prep (<code>audio_prep.py</code>):</b> Converts audio to 16kHz mono PCM WAV, applies 80 Hz high-pass filter, and enforces ≥ 2.5s silence tolerance.</li>"
        "<li><b>Phonetic Repair (<code>phonetic_repair.py</code>):</b> Fixes spoken digits ('दो दो छह...' → '226...') and bank prefixes ('एसबीआईएन' → 'SBIN') using slot context &amp; glossary.</li>"
        "<li><b>4-Digit Account Chunking:</b> Elderly speakers dictate 9–18 digit account numbers in calm 4-digit chunks with cumulative confirmation.</li>"
        "</ul>",
        accent=ROYAL,
    )
    _draw_card(
        p4,
        pymupdf.Rect(492, 280, 924, 488),
        "Directory Grounding &amp; 2-Failure Fallback",
        "<ul>"
        "<li><b>UP/MP PIN Directory (<code>up_mp_pincodes.json</code>):</b> 29 verified urban &amp; rural entries (Lucknow, Varanasi, Kanpur, Prayagraj, Bhopal, Indore, Jabalpur, Gwalior + tehsils).</li>"
        "<li><b>RBI IFSC Directory (<code>rbi_ifsc.json</code>):</b> 21 verified branches (SBI, PNB, BOB, Union Bank, Canara Bank); auto-fills bank &amp; branch names.</li>"
        "<li><b>Graceful Fallback:</b> After 2 validation failures on a slot, surfaces top 3 fuzzy directory matches or enables helper tap-to-type without restarting.</li>"
        "</ul>",
        accent=GREEN,
    )

    # -------------------------------------------------------------------------
    # SLIDE 5: DUAL-ASR ROUTING & PRE-TTS NORMALIZER
    # -------------------------------------------------------------------------
    p5 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p5,
        "Sovereign Dual-ASR Router & Pre-TTS Indian Normalizer",
        "Balancing narrative cleanup with strict Indian data residency and elder-friendly speech clarity",
        5,
        total_slides,
        "04 • SPEECH PIPELINE",
    )

    _draw_card(
        p5,
        pymupdf.Rect(36, 106, 472, 488),
        "Dual-ASR Routing Policy (<code>speech/router.py</code>)",
        "<b>• Self-Hosted AI4Bharat (IndicConformer 600M + IndicTrans2 + Indic-Parler-TTS):</b>"
        "<ul>"
        "<li>Mandatory for <b>ALL</b> turns in <code>SLOT_FILL</code>, <code>READBACK_GATE</code>, and <code>GENERATE</code>.</li>"
        "<li>Mandatory for <b>ANY</b> turn collecting <code>PII_SLOTS</code> (names, DOB, account number, IFSC, mobile, PIN, ID last 4).</li>"
        "<li>Preserves verbatim digits and rural UP/MP dialectal accents inside Indian infrastructure.</li>"
        "</ul>"
        "<div style='margin-top:8px;'><b>• Wispr Flow Voice Interface API (<code>wispr_flow.py</code>):</b></div>"
        "<ul>"
        "<li>Backend-minted short-lived JWT + 16kHz PCM WAV + banking <code>dictionary_context</code>.</li>"
        "<li>Permitted <b>ONLY</b> in <code>DIAGNOSE</code> (<code>long_narrative</code>) or non-PII <code>helper_dictation</code>.</li>"
        "<li>Strips fillers ('um', 'matlab') and resolves mid-sentence self-corrections ('SBI nahi PNB' → 'PNB').</li>"
        "</ul>",
        accent=CRIMSON,
        body_size=10,
    )

    _draw_card(
        p5,
        pymupdf.Rect(492, 106, 924, 336),
        "Pre-TTS Normalizer (<code>tts_normalizer.py</code>)",
        "Deterministic rules run before Indic-Parler-TTS (never Romanized Hindi):"
        "<ul style='margin-top:6px;'>"
        "<li><b>Currency:</b> '₹1,500' / 'Rs. 1500' → <b>'1500 रुपये'</b></li>"
        "<li><b>Dates:</b> '15/08/2026' → <b>'15 अगस्त 2026'</b></li>"
        "<li><b>Long Digits (4–18 digits):</b> '226001' → <b>'दो दो छह शून्य शून्य एक'</b></li>"
        "<li><b>Acronyms:</b> 'KYC' → 'के वाई सी (KYC)', 'RBI' → 'आर बी आई (RBI)'</li>"
        "</ul>",
        accent=SAFFRON,
        body_size=10.2,
    )

    _draw_card(
        p5,
        pymupdf.Rect(492, 352, 924, 488),
        "Consent-Based Dialect Learning Loop",
        "<ul>"
        "<li><b>Endpoint:</b> <code>POST /api/v1/consent-log</code> logs anonymized <code>(raw_transcript, corrected_value)</code> pairs ONLY when <code>consent_given=True</code>.</li>"
        "<li><b>Hard PII Block:</b> Any slot in <code>PII_SLOTS</code> is rejected from logging, protecting citizen privacy while enabling dialect fine-tuning.</li>"
        "</ul>",
        accent=NAVY,
        fill=CARD_ALT,
        body_size=10,
    )

    # -------------------------------------------------------------------------
    # SLIDE 6: HYBRID LEGAL RAG & RB-IOS 2026 ADMISSIBILITY
    # -------------------------------------------------------------------------
    p6 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p6,
        "Hybrid Legal RAG & RB-IOS 2026 Admissibility Interceptor",
        "Preventing hallucinations and non-appealable Ombudsman rejections under Clause 16(1)",
        6,
        total_slides,
        "05 • LEGAL GROUNDING",
    )

    _draw_card(
        p6,
        pymupdf.Rect(36, 106, 468, 302),
        "Authoritative Knowledge Base (<code>data/rbi_pdfs/</code>)",
        "<b>• <code>rbios_2026_scheme.md</code> (4 Clauses):</b>"
        "<ul>"
        "<li><b>Clause 3:</b> 100% cost-free access, no lawyer/middleman, <code>cms.rbi.org.in</code> &amp; <b>14448</b>.</li>"
        "<li><b>Clause 10:</b> Prior written bank complaint + 30-day wait / reply + 90-day escalation.</li>"
        "<li><b>Clause 14:</b> Award + compensation up to <b>₹3 lakh</b> for harassment / loss of time.</li>"
        "<li><b>Clause 16(1):</b> Non-appealable rejection if Clause 10 prerequisites fail.</li>"
        "</ul>"
        "<b>• <code>rbi_kyc_master_directions.md</code> (3 Sections):</b> Periodic KYC (10/8/2 yrs), self-declaration, 70+ doorstep/V-CIP/assisted KYC, 3-month freeze notice.",
        accent=ROYAL,
        body_size=9.5,
    )

    _draw_card(
        p6,
        pymupdf.Rect(36, 316, 468, 488),
        "Hybrid Retrieval &amp; 0.72 Safe Refusal (<code>rag/</code>)",
        "<ul>"
        "<li><b>Dual Indexing:</b> Qdrant vector search + deterministic BM25 lexical &amp; cosine fallback in offline CPU mode.</li>"
        "<li><b>Strict 0.72 Threshold:</b> Out-of-scope queries (e.g. 'जमीन की रजिस्ट्री कैसे करवाएं') score &lt; 0.72 → <code>is_refusal=True</code>, <code>citations=[]</code>, Hindi safe refusal directing to bank branch or <b>14448</b>.</li>"
        "</ul>",
        accent=CRIMSON,
        body_size=10,
    )

    _draw_card(
        p6,
        pymupdf.Rect(492, 106, 924, 488),
        "RB-IOS Clause 10 / 16(1) Admissibility Matrix",
        "<code>check_rbios_admissibility()</code> intercepts premature escalations before drafting:"
        "<div style='margin-top:8px;'><b>• CASE A — Blocked / Auto-Downgraded (<code>LEVEL_1_BANK_BRANCH</code>):</b></div>"
        "<ul><li>No prior written bank complaint OR <b>&lt; 30 days</b> elapsed without reply. → Explains Clause 10 in plain Hindi and drafts Level-1 Bank Branch letter.</li></ul>"
        "<div style='margin-top:6px;'><b>• CASE B — Approved (<code>LEVEL_2_RBI_OMBUDSMAN</code>):</b></div>"
        "<ul><li><b>≥ 30 days</b> elapsed with no reply OR rejected/unsatisfactory reply (≤ 90 days). → Cites Clause 10 &amp; Clause 14 (up to ₹3 lakh compensation).</li></ul>"
        "<div style='margin-top:6px;'><b>• CASE C — Statutory Limitation Warning (&gt; 90 Days Elapsed):</b></div>"
        "<ul><li>Flags the 90-day statutory deadline in Hindi &amp; English so citizens attach a condonation-of-delay note and escalate immediately.</li></ul>",
        accent=GREEN,
        fill=SUCCESS_BG,
        body_size=10,
    )

    # -------------------------------------------------------------------------
    # SLIDE 7: UNICODE PDF ENGINE & ELDER-FRIENDLY PWA
    # -------------------------------------------------------------------------
    p7 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p7,
        "Unicode Document Engine & Elder-Friendly Mobile PWA",
        "Print-ready flattened forms, bilingual grievance packs, and WCAG-AAA accessible UI",
        7,
        total_slides,
        "06 • OUTPUTS & FRONTEND",
    )

    _draw_card(
        p7,
        pymupdf.Rect(36, 106, 468, 488),
        "Document Generators (<code>backend/app/documents/</code>)",
        "<b>1. Bank KYC / Senior Citizen Update PDF (<code>pdf_filler.py</code>):</b>"
        "<ul>"
        "<li>Fills 18 AcroForm fields in <code>data/pdf_templates/bank_kyc_update.pdf</code>.</li>"
        "<li><b>Unicode Devanagari Fix:</b> Auto-detects <code>NotoSansDevanagari</code> / <code>FreeSans</code>; applies clean Devanagari-to-Latin transliteration fallback when absent so Helvetica never prints blank boxes (□□□).</li>"
        "<li><b>Flattening:</b> Marks widgets read-only and bakes pages (0 editable widgets remain).</li>"
        "<li><b>Ephemeral Storage:</b> Saved in <code>copilot_artifacts/{session_id}/</code> and wiped on DELETE.</li>"
        "</ul>"
        "<div style='margin-top:6px;'><b>2. RB-IOS 2026 Grievance Package (<code>grievance_gen.py</code>):</b></div>"
        "<ul>"
        "<li>Formal English letter tailored to <code>LEVEL_1_BANK_BRANCH</code> or <code>LEVEL_2_RBI_OMBUDSMAN</code> (subject, chronology, ₹ amount, cited clauses, relief).</li>"
        "<li>Plain-Hindi summary copy (<code>hindi_summary_text</code>) + printable PDF.</li>"
        "<li>30-second spoken checklist passed through <code>normalize_for_tts()</code>.</li>"
        "</ul>",
        accent=ROYAL,
        body_size=9.5,
    )

    _draw_card(
        p7,
        pymupdf.Rect(492, 106, 924, 488),
        "High-Contrast Mobile PWA (<code>frontend/</code>)",
        "Built with React 18 + Vite + TypeScript (<code>dist/</code> bundle built cleanly):"
        "<ul style='margin-top:6px;'>"
        "<li><b>Elder-Friendly Ergonomics:</b> 20px+ base font, high-contrast <code>#0A0A0A</code> on <code>#FFFDF5</code>, 112px tall dominant mic button, explicit 5-step progress badge.</li>"
        "<li><b>Audio &amp; Controls:</b> Replay Audio button for every turn; optional 'Long Narrative (Hinglish)' toggle strictly gated to <code>DIAGNOSE</code>.</li>"
        "<li><b>Bilingual Verification Card (<code>READBACK_GATE</code>):</b> Displays Hindi field labels + exact captured values with per-row <b>'बदलें (Edit)'</b> and <b>'Confirm &amp; Generate'</b>.</li>"
        "<li><b>Helper Fallback UI:</b> Surfaces clickable directory candidate buttons and tap-to-type input after validation failures.</li>"
        "<li><b>Final Action Screen:</b> One-tap PDF Download, WhatsApp Share, Copy Letter Text, and header <b>'डेटा हटाएं (Delete)'</b> privacy wipe button.</li>"
        "</ul>",
        accent=SAFFRON,
        body_size=9.9,
    )

    # -------------------------------------------------------------------------
    # SLIDE 8: CURRENT WORK STATUS & VERIFIED RESULTS
    # -------------------------------------------------------------------------
    p8 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p8,
        "Current Implementation Status & Verification Results",
        "All V1 backend modules, RAG/document hardening, and React PWA verified and committed",
        8,
        total_slides,
        "07 • CURRENT PROGRESS",
    )

    rows = [
        ("Core FSM, Schemas &amp; Validators", "fsm.py, schemas.py, validators.py", "COMPLETE — 5 states, 4-digit chunking, 29 PINs, 21 IFSCs"),
        ("Dual-ASR Router &amp; Speech", "router.py, audio_prep.py, tts_normalizer.py", "COMPLETE — PII air-gap &amp; Devanagari TTS expansion"),
        ("Hybrid RAG &amp; RB-IOS Rules", "ingest.py, retriever.py, data/rbi_pdfs/", "COMPLETE — BM25+cosine, 0.72 refusal, Clause 10/14/16"),
        ("Unicode PDF &amp; Grievance Gen", "pdf_filler.py, grievance_gen.py", "COMPLETE — Flattened PDFs in copilot_artifacts/, 30s checklist"),
        ("FastAPI &amp; Ephemeral Store", "main.py, session_store.py, docker-compose.yml", "COMPLETE — 10 endpoints, 403 gate, 24h TTL &amp; DELETE wipe"),
        ("High-Contrast React PWA", "frontend/src/App.tsx, api.ts, styles.css", "COMPLETE — tsc -b &amp;&amp; vite build passed (0 errors)"),
    ]

    ty = 104
    _draw_rounded_box(p8, pymupdf.Rect(36, ty, 924, ty + 30), fill=NAVY, stroke=None, radius=0.02)
    _htmlbox(
        p8,
        pymupdf.Rect(44, ty + 7, 916, ty + 27),
        "<table style='width:100%;border-collapse:collapse;'><tr>"
        "<td style='width:28%;font-size:10.5px;font-weight:bold;color:#ffffff;'>Component / Module</td>"
        "<td style='width:30%;font-size:10.5px;font-weight:bold;color:#ffffff;'>Key Files</td>"
        "<td style='width:42%;font-size:10.5px;font-weight:bold;color:#ffffff;'>Verification Status</td>"
        "</tr></table>",
    )

    ry = ty + 32
    for idx, (c1, c2, c3) in enumerate(rows):
        row_bg = WHITE if idx % 2 == 0 else CARD_ALT
        _draw_rounded_box(p8, pymupdf.Rect(36, ry, 924, ry + 34), fill=row_bg, stroke=BORDER, stroke_width=0.6, radius=0.01)
        _htmlbox(
            p8,
            pymupdf.Rect(44, ry + 8, 916, ry + 30),
            f"<table style='width:100%;border-collapse:collapse;'><tr>"
            f"<td style='width:28%;font-size:9.8px;font-weight:bold;color:{_hex(NAVY)};'>{c1}</td>"
            f"<td style='width:30%;font-size:9.3px;font-family:monospace;color:#141923;'>{c2}</td>"
            f"<td style='width:42%;font-size:9.3px;color:{_hex(GREEN)};font-weight:bold;'>{c3}</td>"
            f"</tr></table>",
        )
        ry += 35

    _draw_card(
        p8,
        pymupdf.Rect(36, 355, 468, 490),
        "Automated Test Suite (<code>pytest -v</code>)",
        "<ul>"
        "<li><b>Result: 16 / 16 PASSED</b> in 1.80s (configured via <code>pytest.ini</code>).</li>"
        "<li><b>Coverage:</b> 403 pre-readback block, 0.72 safe refusal, Hinglish Wispr→AI4Bharat air-gap, 10/32/95-day RB-IOS rules, flattened non-editable Devanagari+English KYC PDF, and session wipe.</li>"
        "</ul>",
        accent=GREEN,
        fill=SUCCESS_BG,
        body_size=10,
    )
    _draw_card(
        p8,
        pymupdf.Rect(492, 355, 924, 490),
        "Repository &amp; Deployment Readiness",
        "<ul>"
        "<li><b>Git History:</b> Cleanly committed on <code>main</code> (<code>bfba649</code>, <code>4392aad</code>) with tailored <code>.gitignore</code> and <code>README.md</code>.</li>"
        "<li><b>Local &amp; Docker Ready:</b> Runs CPU-only offline in <code>PROVIDER_MODE=mock</code> or via <code>docker-compose.yml</code> (FastAPI + Redis + Qdrant + Vite PWA).</li>"
        "</ul>",
        accent=ROYAL,
        fill=CARD_ALT,
        body_size=10,
    )

    # -------------------------------------------------------------------------
    # SLIDE 9: FUTURE SCOPE — PRODUCTION HARDENING
    # -------------------------------------------------------------------------
    p9 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p9,
        "Future Scope (Near-Term): Production Models & Infrastructure",
        "Transitioning from verified offline mock/CPU mode to live sovereign Indian GPU deployment",
        9,
        total_slides,
        "08 • FUTURE SCOPE (PART 1)",
    )

    near_items = [
        (
            "1. Live Sovereign AI4Bharat Cluster",
            "<ul>"
            "<li>Deploy <b>IndicConformer (600M)</b>, <b>IndicTrans2 (1B)</b>, and <b>Indic-Parler-TTS</b> on Indian GPU nodes (Yotta / E2E / NIC).</li>"
            "<li>Enable <code>PROVIDER_MODE=live</code> with circuit breakers and latency telemetry (&lt; 2.5s turnaround).</li>"
            "<li>Provision live Wispr Flow JWT credentials strictly for non-PII <code>DIAGNOSE</code> narratives.</li>"
            "</ul>",
            ROYAL,
        ),
        (
            "2. Real Silero VAD &amp; Codec Pipeline",
            "<ul>"
            "<li>Integrate ONNX <b>Silero VAD</b> in <code>audio_prep.py</code> for precise speech-end detection on noisy rural phone mics.</li>"
            "<li>Add server-side <code>ffmpeg</code> WebM/Opus/OGG → 16kHz mono PCM WAV transcoding for Android browsers &amp; WhatsApp.</li>"
            "<li>Bundle <code>NotoSansDevanagari-Regular.ttf</code> in Docker image for native Devanagari PDF glyphs.</li>"
            "</ul>",
            SAFFRON,
        ),
        (
            "3. National PIN &amp; IFSC Scale-Up",
            "<ul>"
            "<li>Expand seed tables (29 PINs, 21 IFSCs) to the full India Post PIN directory (~1.5 lakh offices) and RBI IFSC registry (~1.6 lakh branches).</li>"
            "<li>Index in Redis / SQLite FTS5 for sub-10ms fuzzy village, tehsil, and branch disambiguation.</li>"
            "</ul>",
            GREEN,
        ),
        (
            "4. Dialect Fine-Tuning &amp; Evals",
            "<ul>"
            "<li>Curate consent-logged anonymized corrections (<code>/api/v1/consent-log</code>) with zero PII.</li>"
            "<li>Benchmark WER across Awadhi, Bhojpuri, Bundeli, and Malwi elderly speech; add synthetic noise/accent CI gates.</li>"
            "</ul>",
            NAVY,
        ),
    ]

    coords = [
        pymupdf.Rect(36, 106, 468, 286),
        pymupdf.Rect(492, 106, 924, 286),
        pymupdf.Rect(36, 304, 468, 486),
        pymupdf.Rect(492, 304, 924, 486),
    ]
    for rect, (hd, bdy, acc) in zip(coords, near_items):
        _draw_card(p9, rect, hd, bdy, accent=acc, body_size=10)

    # -------------------------------------------------------------------------
    # SLIDE 10: FUTURE SCOPE — CHANNELS, WORKFLOWS & PAN-INDIA SCALE
    # -------------------------------------------------------------------------
    p10 = doc.new_page(width=SLIDE_W, height=SLIDE_H)
    _add_header_footer(
        p10,
        "Future Scope (Long-Term): Omnichannel & Pan-India Civic Expansion",
        "Scaling beyond Hindi-belt banking to WhatsApp voice notes, new welfare workflows, and 22 languages",
        10,
        total_slides,
        "09 • FUTURE SCOPE (PART 2)",
    )

    _draw_card(
        p10,
        pymupdf.Rect(36, 106, 318, 486),
        "WhatsApp &amp; CSC Channels",
        "<b>• WhatsApp Voice-Note Bot:</b>"
        "<ul>"
        "<li>Citizens send asynchronous voice notes directly on WhatsApp without installing an app.</li>"
        "<li>Receives slow Hindi voice read-back clips and filled PDFs directly in chat.</li>"
        "</ul>"
        "<div style='margin-top:8px;'><b>• CSC / Bank Mitra Mode:</b></div>"
        "<ul>"
        "<li>Queue management &amp; offline-resilient PWA caching for low-connectivity rural areas.</li>"
        "<li>One-click session handoff &amp; zero-retention privacy audit logs.</li>"
        "</ul>",
        accent=GREEN,
        body_size=10,
    )

    _draw_card(
        p10,
        pymupdf.Rect(338, 106, 622, 486),
        "New Civic &amp; Financial Workflows",
        "<ul>"
        "<li><b>UPI &amp; Cyber Fraud Rapid Triage:</b> Guided voice filing for NPCI / RBI unauthorized debit &amp; Cyber Crime Helpline <b>1930</b>.</li>"
        "<li><b>Senior Citizen Pension &amp; Life Cert:</b> Doorstep banking request &amp; Jeevan Pramaan grievance drafter.</li>"
        "<li><b>Welfare &amp; DBT Grievance Packs:</b> PM-KISAN payment failure, MGNREGA wage delay, and Ration Card (NFSA) appeals.</li>"
        "<li><b>EPFO &amp; Insurance Ombudsman:</b> Grounded RAG over EPFO &amp; Bima Lokpal rules.</li>"
        "</ul>",
        accent=ROYAL,
        body_size=10,
    )

    _draw_card(
        p10,
        pymupdf.Rect(642, 106, 924, 486),
        "Pan-India &amp; Regulatory Integration",
        "<ul>"
        "<li><b>22-Language Sovereign Stack:</b> Expand from Hindi Belt to Marathi, Bengali, Tamil, Telugu, Gujarati, Odia, and Kannada using AI4Bharat.</li>"
        "<li><b>Direct CMS / CPGRAMS Formatting:</b> Export structured JSON + attachment bundles compatible with RBI CMS &amp; CPGRAMS portals.</li>"
        "<li><b>CERT-In &amp; DPDP Act Compliance:</b> Automated PII scrubbing audits, penetration testing, and accessibility co-design with elderly user groups.</li>"
        "</ul>",
        accent=SAFFRON,
        body_size=10,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path), deflate=True)
    doc.close()
    return output_path


if __name__ == "__main__":
    out_file = Path(__file__).resolve().parent / "Vernacular_Rights_Copilot_Presentation.pdf"
    result = build_presentation(out_file)
    print(f"Generated presentation PDF: {result}")
