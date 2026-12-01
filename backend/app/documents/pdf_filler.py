"""PyMuPDF AcroForm filler -> flattened print-ready Bank KYC / Senior Citizen Update PDF."""

from datetime import datetime
from pathlib import Path
from typing import Optional
import sys
import fitz  # PyMuPDF

from app.config import settings
from app.core.schemas import KYCUpdateForm


def _ensure_template(template_path: Path) -> Path:
    if template_path.exists():
        return template_path
    gen_dir = str(settings.DATA_DIR / "pdf_templates")
    if gen_dir not in sys.path:
        sys.path.insert(0, gen_dir)
    from generate_blank_kyc import build_kyc_template  # type: ignore

    return build_kyc_template(template_path)


def fill_kyc_pdf(
    form: KYCUpdateForm,
    output_path: Path,
    template_path: Optional[Path] = None,
) -> Path:
    """Fill AcroForm fields from KYCUpdateForm and flatten into a print-ready PDF."""
    tpl = _ensure_template(template_path or (settings.DATA_DIR / "pdf_templates" / "bank_kyc_update.pdf"))
    doc = fitz.open(str(tpl))

    values = {
        "full_name": form.full_name,
        "father_or_spouse_name": form.father_or_spouse_name,
        "date_of_birth": form.date_of_birth,
        "senior_citizen_flag": "Yes (Senior Citizen Priority / Doorstep)" if form.senior_citizen_flag else "No",
        "account_number": form.account_number,
        "ifsc_code": form.ifsc_code,
        "bank_name": form.bank_name or "",
        "branch_name": form.branch_name or "",
        "mobile_number": form.mobile_number,
        "id_type": form.id_type,
        "id_number_last4": f"XXXX-XXXX-{form.id_number_last4}",
        "kyc_update_reason": form.kyc_update_reason,
        "village_or_locality": form.village_or_locality or "",
        "tehsil": form.tehsil or "",
        "district": form.district or "",
        "state": form.state or "",
        "pincode": form.pincode,
        "declaration_date": datetime.now().strftime("%d/%m/%Y"),
    }

    for page in doc:
        for widget in page.widgets():
            if widget.field_name in values:
                widget.field_value = str(values[widget.field_name])
                widget.field_flags |= fitz.PDF_FIELD_IS_READ_ONLY
                widget.update()
        # Flatten annotations/widgets into static print-ready page content
        if hasattr(page, "bake"):
            page.bake()

    if hasattr(doc, "bake"):
        doc.bake()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path), deflate=True)
    doc.close()
    return output_path
