"""PyMuPDF AcroForm filler with Unicode Devanagari font detection + Latin fallback & flattening."""

from datetime import datetime
from pathlib import Path
import re
import sys
from typing import Optional
import fitz  # PyMuPDF

from app.config import settings
from app.core.schemas import KYCUpdateForm


CANDIDATE_DEVANAGARI_FONTS = [
    Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"),
    Path("/usr/share/fonts/truetype/freefont/FreeSans.ttf"),
]

_DEVA_CONSONANTS = {
    "क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "ng",
    "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "ny",
    "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n",
    "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
    "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m",
    "य": "y", "र": "r", "ल": "l", "व": "v",
    "श": "sh", "ष": "sh", "स": "s", "ह": "h",
    "क़": "q", "ख़": "kh", "ग़": "gh", "ज़": "z", "फ़": "f", "ड़": "r", "ढ़": "rh",
}

_DEVA_VOWELS = {
    "अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo",
    "ऋ": "ri", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
}

_DEVA_MATRAS = {
    "ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo",
    "ृ": "ri", "े": "e", "ै": "ai", "ो": "o", "ौ": "au",
    "ं": "n", "ँ": "n", "ः": "h", "्": "",
}

_DEVA_DIGITS = {
    "०": "0", "१": "1", "२": "2", "३": "3", "४": "4",
    "५": "5", "६": "6", "७": "7", "८": "8", "९": "9",
}


def find_devanagari_font() -> Optional[Path]:
    for p in CANDIDATE_DEVANAGARI_FONTS:
        if p.exists():
            return p
    fonts_root = Path("/usr/share/fonts")
    if fonts_root.exists():
        for p in fonts_root.rglob("*Devanagari*.ttf"):
            return p
    return None


def transliterate_devanagari_to_latin(text: str) -> str:
    """Clean fallback transliteration when no Unicode Devanagari font is installed on disk."""
    if not re.search(r"[\u0900-\u097f]", text):
        return text

    out: list[str] = []
    i = 0
    n = len(text)
    while i < n:
        ch = text[i]
        if ch in _DEVA_DIGITS:
            out.append(_DEVA_DIGITS[ch])
        elif ch in _DEVA_VOWELS:
            out.append(_DEVA_VOWELS[ch])
        elif ch in _DEVA_CONSONANTS:
            base = _DEVA_CONSONANTS[ch]
            nxt = text[i + 1] if i + 1 < n else ""
            if nxt == "्":  # virama suppresses inherent 'a'
                out.append(base)
                i += 1
            elif nxt in _DEVA_MATRAS:
                out.append(base + _DEVA_MATRAS[nxt])
                i += 1
            else:
                out.append(base + "a")
        elif ch in _DEVA_MATRAS:
            out.append(_DEVA_MATRAS[ch])
        elif ch == "।":
            out.append(".")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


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
    output_path: Optional[Path] = None,
    session_id: Optional[str] = None,
    template_path: Optional[Path] = None,
) -> Path:
    """
    Fill AcroForm fields from KYCUpdateForm using a Unicode Devanagari font (or clean
    Latin transliteration fallback) and flatten into a non-editable print-ready PDF.
    """
    if output_path is None:
        sid = session_id or "default"
        output_path = settings.ARTIFACTS_DIR / sid / "kyc_update_filled.pdf"

    tpl = _ensure_template(template_path or (settings.DATA_DIR / "pdf_templates" / "bank_kyc_update.pdf"))
    doc = fitz.open(str(tpl))
    deva_font = find_devanagari_font()

    raw_values = {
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
        if deva_font is not None:
            page.insert_font(fontname="deva", fontfile=str(deva_font))

        for widget in page.widgets():
            if widget.field_name in raw_values:
                val = str(raw_values[widget.field_name])
                if deva_font is None:
                    val = transliterate_devanagari_to_latin(val)
                else:
                    widget.text_font = "deva"
                widget.field_value = val
                widget.field_flags |= fitz.PDF_FIELD_IS_READ_ONLY
                widget.update()

        if hasattr(page, "bake"):
            page.bake()

    if hasattr(doc, "bake"):
        doc.bake()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_path), deflate=True)
    doc.close()
    return output_path
