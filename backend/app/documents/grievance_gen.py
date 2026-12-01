"""Jinja2 generator for formal English & Hindi RB-IOS complaint letters + 30s spoken checklist."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import fitz
from jinja2 import Template

from app.core.schemas import RBIOSGrievanceForm


ENGLISH_LETTER_TEMPLATE = Template(
    """{% if is_level2 %}To,
The RBI Ombudsman,
Centralised Receipt and Processing Centre (CRPC),
Reserve Bank of India, 4th Floor, Sector 17, Chandigarh - 160017
(Filed under Reserve Bank - Integrated Ombudsman Scheme, 2026)
{% else %}To,
The Branch Manager / Principal Nodal Officer,
{{ form.bank_name }}, {{ form.branch_name }} (IFSC: {{ form.ifsc_code }})
(Level-1 Written Banking Grievance under RB-IOS 2026 Clause 10)
{% endif %}
Date: {{ today }}

Subject: Formal Banking Grievance - Account {{ form.account_number }} | {{ form.full_name }}

Respected Sir/Madam,

I, {{ form.full_name }} (Mobile: {{ form.mobile_number }}, PIN: {{ form.pincode }}), hold Account Number {{ form.account_number }} with {{ form.bank_name }}, {{ form.branch_name }} (IFSC: {{ form.ifsc_code }}).

Grievance Details:
{{ form.grievance_summary }}
{% if form.disputed_amount_inr > 0 %}
Disputed Amount: Rs. {{ "%.2f"|format(form.disputed_amount_inr) }}
{% endif %}
{% if is_level2 %}
Prior Bank Complaint Reference: {{ form.prior_complaint_reference or "Submitted to Branch" }} (Date: {{ form.prior_complaint_date or "Over 30 days ago" }}, Status: {{ form.bank_reply_status }}).
As 30 days have elapsed / the bank's response was unsatisfactory under RB-IOS 2026 Clause 10, I respectfully request resolution and compensation under Clause 14.
{% else %}
I request you to resolve this matter within 30 days and issue a written acknowledgement/complaint reference number, failing which I shall escalate this matter to the RBI Ombudsman under RB-IOS 2026 Clause 10.
{% endif %}

Yours faithfully,
{{ form.full_name }}
Mobile: {{ form.mobile_number }}
"""
)

HINDI_LETTER_TEMPLATE = Template(
    """{% if is_level2 %}सेवा में,
आरबीआई लोकपाल (RBI Ombudsman),
केंद्रीकृत प्राप्ति एवं प्रसंस्करण केंद्र (CRPC), सेक्टर 17, चंडीगढ़ - 160017
{% else %}सेवा में,
शाखा प्रबंधक (Branch Manager),
{{ form.bank_name }}, {{ form.branch_name }} (IFSC: {{ form.ifsc_code }})
{% endif %}
दिनांक: {{ today }}

विषय: बैंकिंग शिकायत पत्र - खाता संख्या {{ form.account_number }} | {{ form.full_name }}

महोदय/महोदया,

मैं {{ form.full_name }} (मोबाइल: {{ form.mobile_number }}, PIN: {{ form.pincode }}), आपकी शाखा {{ form.branch_name }} (IFSC: {{ form.ifsc_code }}) का खाताधारक हूँ।

मेरी समस्या:
{{ form.grievance_summary }}
{% if form.disputed_amount_inr > 0 %}
विवादित राशि: ₹{{ "%.2f"|format(form.disputed_amount_inr) }}
{% endif %}

कृपया RBI के नियमों के अनुसार मेरी शिकायत का शीघ्र समाधान करें और मुझे लिखित रसीद/शिकायत नंबर प्रदान करें।

भवदीय,
{{ form.full_name }}
मोबाइल: {{ form.mobile_number }}
"""
)


@dataclass
class GrievancePackage:
    level: str  # "LEVEL_1_BANK" | "LEVEL_2_OMBUDSMAN"
    english_letter: str
    hindi_letter: str
    checklist_hi: str
    checklist_en: str
    pdf_path: Path


def _write_text_pdf(text: str, output_path: Path, title: str) -> Path:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((50, 45), title, fontsize=13, fontname="helv", color=(0.05, 0.15, 0.35))
    page.draw_line((50, 58), (545, 58), color=(0.1, 0.2, 0.4), width=1.0)
    rect = fitz.Rect(50, 72, 545, 800)
    page.insert_textbox(rect, text, fontsize=10.5, fontname="helv", lineheight=1.35)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path), deflate=True)
    doc.close()
    return output_path


def generate_grievance_package(
    form: RBIOSGrievanceForm,
    is_level2: bool,
    output_dir: Path,
) -> GrievancePackage:
    today = datetime.now().strftime("%d/%m/%Y")
    en_text = ENGLISH_LETTER_TEMPLATE.render(form=form, is_level2=is_level2, today=today)
    hi_text = HINDI_LETTER_TEMPLATE.render(form=form, is_level2=is_level2, today=today)

    if is_level2:
        checklist_hi = (
            "आपका RBI लोकपाल शिकायत पत्र तैयार है। जमा करने के 3 आसान और मुफ्त कदम: "
            "1. पासबुक की कॉपी, आधार कार्ड और बैंक में पहले की गई शिकायत की रसीद साथ रखें। "
            "2. इसे cms.rbi.org.in पर मुफ्त अपलोड करें या crpc@rbi.org.in पर ईमेल करें। "
            "3. किसी एजेंट को पैसे न दें; मदद के लिए RBI टोल-फ्री नंबर 14448 पर कॉल करें।"
        )
        checklist_en = (
            "Your RBI Ombudsman (Level-2) complaint is ready. 3 free steps: "
            "1. Attach passbook copy, ID proof, and prior bank complaint receipt. "
            "2. Submit free at cms.rbi.org.in or email crpc@rbi.org.in. "
            "3. Pay no middleman; call RBI Toll-Free 14448 for free help."
        )
        level = "LEVEL_2_OMBUDSMAN"
        pdf_title = "RBI INTEGRATED OMBUDSMAN SCHEME (RB-IOS 2026) - LEVEL 2 COMPLAINT"
    else:
        checklist_hi = (
            "आपका बैंक शिकायत पत्र (Level-1) तैयार है। जमा करने के 3 आसान और मुफ्त कदम: "
            "1. इस पत्र की 2 कॉपी प्रिंट करें और पासबुक व आधार की कॉपी लगाएं। "
            "2. बैंक शाखा में जमा कर मुहर वाली रसीद या शिकायत नंबर जरूर लें। "
            "3. अगर 30 दिन में जवाब न मिले, तो आप RBI लोकपाल (14448) में मुफ्त शिकायत कर सकते हैं।"
        )
        checklist_en = (
            "Your Bank Branch Complaint (Level-1) is ready. 3 free steps: "
            "1. Print 2 copies with passbook and ID copy. "
            "2. Submit at your bank branch and collect a stamped receipt/reference number. "
            "3. If unresolved after 30 days, escalate free to RBI Ombudsman (14448)."
        )
        level = "LEVEL_1_BANK"
        pdf_title = "BANK BRANCH WRITTEN GRIEVANCE (LEVEL 1 - RB-IOS CLAUSE 10)"

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "grievance_en.txt").write_text(en_text, encoding="utf-8")
    (output_dir / "grievance_hi.txt").write_text(hi_text, encoding="utf-8")
    pdf_path = _write_text_pdf(en_text, output_dir / "grievance_letter.pdf", pdf_title)

    return GrievancePackage(
        level=level,
        english_letter=en_text,
        hindi_letter=hi_text,
        checklist_hi=checklist_hi,
        checklist_en=checklist_en,
        pdf_path=pdf_path,
    )
