"""Jinja2 generator for formal English & Hindi RB-IOS 2026 letters + 30s spoken checklist."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Optional
import fitz
from jinja2 import Template

from app.config import settings
from app.core.schemas import RBIOSGrievanceForm
from app.documents.pdf_filler import find_devanagari_font, transliterate_devanagari_to_latin
from app.speech.tts_normalizer import normalize_for_tts


ENGLISH_LETTER_TEMPLATE = Template(
    """{% if escalation_level == "LEVEL_2_RBI_OMBUDSMAN" %}To,
The RBI Ombudsman,
Centralised Receipt and Processing Centre (CRPC),
Reserve Bank of India, 4th Floor, Sector 17, Chandigarh - 160017
(Filed free of cost under Reserve Bank - Integrated Ombudsman Scheme, 2026)
{% else %}To,
The Branch Manager / Principal Nodal Officer,
{{ form.bank_name }}, {{ form.branch_name }} (IFSC: {{ form.ifsc_code }})
(Level-1 Written Banking Grievance under RB-IOS 2026 Clause 10)
{% endif %}
Date: {{ today }}

Subject: {% if escalation_level == "LEVEL_2_RBI_OMBUDSMAN" %}Formal Escalation under RB-IOS 2026 (Clause 10 & Clause 14){% else %}Formal Written Banking Grievance (RB-IOS 2026 Clause 10 Prerequisite){% endif %} — Account {{ form.account_number }} | {{ form.full_name }}

Respected Sir/Madam,

I, {{ form.full_name }} (Mobile: {{ form.mobile_number }}, PIN: {{ form.pincode }}), hold Account Number {{ form.account_number }} with {{ form.bank_name }}, {{ form.branch_name }} (IFSC: {{ form.ifsc_code }}).

Chronology & Grievance Details:
- Account & Branch: {{ form.bank_name }}, {{ form.branch_name }} (IFSC: {{ form.ifsc_code }})
- Prior Bank Complaint Status: {{ form.bank_reply_status }}{% if form.prior_complaint_date %} (Filed on: {{ form.prior_complaint_date }}){% endif %}{% if form.prior_complaint_reference %} (Ref: {{ form.prior_complaint_reference }}){% endif %}
- Summary of Deficiency in Service: {{ form.grievance_summary }}
{% if form.disputed_amount_inr > 0 %}- Disputed Amount: Rs. {{ "%.2f"|format(form.disputed_amount_inr) }}{% endif %}

Cited Regulatory Provisions & Requested Relief:
{% if escalation_level == "LEVEL_2_RBI_OMBUDSMAN" %}Under RB-IOS 2026 Clause 10, I previously submitted a written complaint to the Regulated Entity and 30 days have elapsed without resolution / the bank's reply was unsatisfactory. Under Clause 14, I respectfully request an Award directing the bank to resolve the deficiency in service, restore/refund any disputed amount (Rs. {{ "%.2f"|format(form.disputed_amount_inr) }}), and grant compensation up to Rs. 3,00,000 (Rs. 3 lakh) for loss of time, expenses, and harassment.
{% else %}Under RB-IOS 2026 Clause 10, this written complaint is submitted to the Regulated Entity as a mandatory prerequisite. Kindly resolve this grievance within 30 days and issue a written acknowledgement/reference number. Failing resolution within 30 days, I shall escalate this matter free of cost to the RBI Ombudsman (cms.rbi.org.in / Toll-Free 14448).
{% endif %}

Yours faithfully,
{{ form.full_name }}
Mobile: {{ form.mobile_number }}
"""
)

HINDI_SUMMARY_TEMPLATE = Template(
    """{% if escalation_level == "LEVEL_2_RBI_OMBUDSMAN" %}आरबीआई लोकपाल शिकायत सारांश (Level-2 — RB-IOS 2026)
{% else %}बैंक शाखा लिखित शिकायत सारांश (Level-1 — RB-IOS 2026 Clause 10)
{% endif %}दिनांक: {{ today }}

शिकायतकर्ता: {{ form.full_name }} (मोबाइल: {{ form.mobile_number }}, PIN: {{ form.pincode }})
बैंक व शाखा: {{ form.bank_name }}, {{ form.branch_name }} (IFSC: {{ form.ifsc_code }})
खाता संख्या: {{ form.account_number }}
{% if form.disputed_amount_inr > 0 %}विवादित राशि: ₹{{ "%.2f"|format(form.disputed_amount_inr) }}{% endif %}

समस्या का विवरण:
{{ form.grievance_summary }}

लागू RBI नियम:
{% if escalation_level == "LEVEL_2_RBI_OMBUDSMAN" %}RB-IOS 2026 Clause 10 के तहत बैंक शिकायत के बाद यह आवेदन RBI लोकपाल (Level-2) के लिए तैयार है। Clause 14 के अंतर्गत ₹3 लाख तक का मुआवज़ा मांगा गया है। शिकायत बिल्कुल मुफ्त है (cms.rbi.org.in या टोल-फ्री 14448)।
{% else %}RB-IOS 2026 Clause 10 के तहत पहले बैंक शाखा में लिखित शिकायत देना अनिवार्य है। कृपया इसकी मुहर लगी रसीद/शिकायत नंबर जरूर लें। यदि 30 दिन में समाधान न हो, तो मुफ्त में RBI लोकपाल (14448) में शिकायत करें।
{% endif %}
"""
)


@dataclass
class GrievancePackage:
    level: str
    escalation_level: str
    english_letter: str
    hindi_letter: str
    hindi_summary_text: str
    checklist_hi: str
    checklist_en: str
    checklist_tts_text: str
    pdf_path: Path


def _write_text_pdf(text: str, output_path: Path, title: str) -> Path:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    deva_font = find_devanagari_font()
    if deva_font is not None:
        page.insert_font(fontname="deva", fontfile=str(deva_font))
        fontname = "deva"
        render_text = text
    else:
        fontname = "helv"
        render_text = transliterate_devanagari_to_latin(text)

    page.insert_text((50, 45), title, fontsize=12.5, fontname="helv", color=(0.05, 0.15, 0.35))
    page.draw_line((50, 58), (545, 58), color=(0.1, 0.2, 0.4), width=1.0)
    rect = fitz.Rect(50, 72, 545, 800)
    page.insert_textbox(rect, render_text, fontsize=10, fontname=fontname, lineheight=1.35)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path), deflate=True)
    doc.close()
    return output_path


def generate_grievance_package(
    form: RBIOSGrievanceForm,
    is_level2: bool,
    output_dir: Optional[Path] = None,
    session_id: Optional[str] = None,
) -> GrievancePackage:
    if output_dir is None:
        sid = session_id or "default"
        output_dir = settings.ARTIFACTS_DIR / sid

    escalation_level = "LEVEL_2_RBI_OMBUDSMAN" if is_level2 else "LEVEL_1_BANK_BRANCH"
    today = datetime.now().strftime("%d/%m/%Y")
    en_text = ENGLISH_LETTER_TEMPLATE.render(form=form, escalation_level=escalation_level, today=today)
    hi_text = HINDI_SUMMARY_TEMPLATE.render(form=form, escalation_level=escalation_level, today=today)

    if is_level2:
        checklist_hi = (
            "आपका RBI लोकपाल शिकायत पत्र तैयार है। जमा करने के 3 मुफ्त कदम: "
            "1. पहचान पत्र (आधार/वोटर कार्ड), पासबुक की कॉपी, बैंक शिकायत रसीद और लेनदेन का स्क्रीनशॉट साथ रखें। "
            "2. इसे cms.rbi.org.in पर मुफ्त अपलोड करें या crpc@rbi.org.in पर भेजें। "
            "3. किसी एजेंट को पैसे न दें; मदद के लिए RBI टोल-फ्री 14448 पर कॉल करें।"
        )
        checklist_en = (
            "Your RBI Ombudsman (LEVEL_2_RBI_OMBUDSMAN) complaint is ready. 3 free steps: "
            "1. Attach ID proof, passbook copy, prior bank complaint receipt/acknowledgment, and transaction screenshot. "
            "2. Submit free at cms.rbi.org.in or email crpc@rbi.org.in. "
            "3. Pay no middleman; call RBI Toll-Free 14448."
        )
        legacy_level = "LEVEL_2_OMBUDSMAN"
        pdf_title = "RBI INTEGRATED OMBUDSMAN SCHEME (RB-IOS 2026) - LEVEL 2 COMPLAINT"
    else:
        checklist_hi = (
            "आपका बैंक शाखा शिकायत पत्र (Level-1) तैयार है। जमा करने के 3 मुफ्त कदम: "
            "1. इस पत्र की 2 कॉपी प्रिंट करें और पहचान पत्र, पासबुक कॉपी व लेनदेन का स्क्रीनशॉट लगाएं। "
            "2. बैंक शाखा में जमा कर मुहर लगी रसीद या शिकायत नंबर जरूर लें। "
            "3. यदि 30 दिन में समाधान न हो, तो cms.rbi.org.in या टोल-फ्री 14448 पर मुफ्त शिकायत करें।"
        )
        checklist_en = (
            "Your Bank Branch Complaint (LEVEL_1_BANK_BRANCH) is ready. 3 free steps: "
            "1. Print 2 copies with ID proof, passbook copy, and transaction screenshot. "
            "2. Submit at your bank branch and collect a stamped receipt/reference number. "
            "3. If unresolved after 30 days, escalate free at cms.rbi.org.in or call 14448."
        )
        legacy_level = "LEVEL_1_BANK"
        pdf_title = "BANK BRANCH WRITTEN GRIEVANCE (LEVEL 1 - RB-IOS 2026 CLAUSE 10)"

    checklist_tts_text = normalize_for_tts(checklist_hi)
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "grievance_en.txt").write_text(en_text, encoding="utf-8")
    (output_dir / "grievance_hi.txt").write_text(hi_text, encoding="utf-8")
    pdf_path = _write_text_pdf(en_text, output_dir / "grievance_letter.pdf", pdf_title)

    return GrievancePackage(
        level=legacy_level,
        escalation_level=escalation_level,
        english_letter=en_text,
        hindi_letter=hi_text,
        hindi_summary_text=hi_text,
        checklist_hi=checklist_hi,
        checklist_en=checklist_en,
        checklist_tts_text=checklist_tts_text,
        pdf_path=pdf_path,
    )
