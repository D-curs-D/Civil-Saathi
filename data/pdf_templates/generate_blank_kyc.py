"""Generate a fillable AcroForm PDF template (bank_kyc_update.pdf) using PyMuPDF."""

from pathlib import Path
import fitz  # PyMuPDF


FIELD_SPECS = [
    ("full_name", "Full Name (as per Bank Account / ID)", 50, 130, 500, 22),
    ("father_or_spouse_name", "Father's / Spouse's Name", 50, 175, 500, 22),
    ("date_of_birth", "Date of Birth (DD/MM/YYYY)", 50, 220, 220, 22),
    ("senior_citizen_flag", "Senior Citizen (60+/70+)? (Yes/No)", 300, 220, 250, 22),
    ("account_number", "Bank Account Number", 50, 265, 250, 22),
    ("ifsc_code", "IFSC Code", 330, 265, 220, 22),
    ("bank_name", "Bank Name", 50, 310, 250, 22),
    ("branch_name", "Branch Name", 330, 310, 220, 22),
    ("mobile_number", "Registered Mobile Number", 50, 355, 220, 22),
    ("id_type", "OVD / ID Document Type (Aadhaar / Voter ID / PAN)", 300, 355, 250, 22),
    ("id_number_last4", "ID Number (or Last 4 Digits)", 50, 400, 220, 22),
    ("kyc_update_reason", "Reason for KYC Update", 300, 400, 250, 22),
    ("village_or_locality", "Village / Mohalla / Locality", 50, 445, 250, 22),
    ("tehsil", "Tehsil / Block", 330, 445, 220, 22),
    ("district", "District", 50, 490, 220, 22),
    ("state", "State", 300, 490, 150, 22),
    ("pincode", "PIN Code", 470, 490, 80, 22),
    ("declaration_date", "Declaration Date (DD/MM/YYYY)", 50, 560, 220, 22),
]


def build_kyc_template(output_path: Path) -> Path:
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)  # A4

    # Header
    page.insert_text(
        (50, 50),
        "BANK KYC / SENIOR CITIZEN RE-KYC UPDATE FORM",
        fontsize=15,
        fontname="helv",
        color=(0.05, 0.15, 0.35),
    )
    page.insert_text(
        (50, 70),
        "Under RBI Master Direction - Know Your Customer (KYC) | Free of Cost Submission",
        fontsize=9.5,
        fontname="helv",
        color=(0.3, 0.3, 0.3),
    )
    page.draw_line((50, 82), (550, 82), color=(0.1, 0.2, 0.4), width=1.5)

    for name, label, x, y, w, h in FIELD_SPECS:
        page.insert_text((x, y - 4), label, fontsize=8.5, fontname="helv", color=(0.15, 0.15, 0.15))
        widget = fitz.Widget()
        widget.field_name = name
        widget.field_type = fitz.PDF_WIDGET_TYPE_TEXT
        widget.rect = fitz.Rect(x, y, x + w, y + h)
        widget.border_color = (0.3, 0.3, 0.3)
        widget.border_width = 0.8
        widget.fill_color = (0.97, 0.98, 1.0)
        widget.text_fontsize = 10
        widget.text_color = (0, 0, 0)
        page.add_widget(widget)

    # Declaration text
    decl = (
        "Declaration: I hereby declare that the details furnished above are true and correct to the best of my\n"
        "knowledge and belief. I request the bank to update my KYC records / reactivate my account without\n"
        "any charges as per RBI KYC Master Directions."
    )
    page.insert_text((50, 620), decl, fontsize=9, fontname="helv", color=(0.1, 0.1, 0.1))
    page.insert_text((380, 700), "Signature / Thumb Impression", fontsize=9.5, fontname="helv")
    page.draw_line((360, 685), (545, 685), color=(0.2, 0.2, 0.2), width=0.8)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path))
    doc.close()
    return output_path


if __name__ == "__main__":
    target = Path(__file__).resolve().parent / "bank_kyc_update.pdf"
    out = build_kyc_template(target)
    print(f"Generated AcroForm template at: {out}")
