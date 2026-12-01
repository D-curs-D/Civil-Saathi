"""Deterministic pre-TTS normalizer: expands digits, ₹ amounts, dates, and acronyms into Devanagari + English."""

import re


DEVANAGARI_DIGITS = {
    "0": "शून्य",
    "1": "एक",
    "2": "दो",
    "3": "तीन",
    "4": "चार",
    "5": "पाँच",
    "6": "छह",
    "7": "सात",
    "8": "आठ",
    "9": "नौ",
}

HINDI_MONTHS = {
    "01": "जनवरी",
    "02": "फरवरी",
    "03": "मार्च",
    "04": "अप्रैल",
    "05": "मई",
    "06": "जून",
    "07": "जुलाई",
    "08": "अगस्त",
    "09": "सितंबर",
    "10": "अक्टूबर",
    "11": "नवंबर",
    "12": "दिसंबर",
}

# Keep familiar English civic/banking loanwords intact, never Romanized Hindi
ACRONYM_EXPANSIONS = {
    "KYC": "के वाई सी (KYC)",
    "IFSC": "आई एफ एस सी (IFSC)",
    "RB-IOS": "आर बी आई ओ एस (RB-IOS)",
    "RBI": "आर बी आई (RBI)",
    "PIN": "पिन (PIN)",
    "OTP": "ओ टी पी (OTP)",
    "CMS": "सी एम एस (CMS)",
}


def expand_digits_to_hindi(digits: str) -> str:
    return " ".join(DEVANAGARI_DIGITS.get(ch, ch) for ch in digits if ch.isdigit())


def normalize_for_tts(text: str) -> str:
    """
    Normalize Hindi/English text before Indic-Parler-TTS:
    - ₹1,500 or Rs 1500 -> 1500 रुपये
    - DD/MM/YYYY -> DD <Hindi Month> YYYY
    - 4+ digit sequences -> digit-by-digit Devanagari words for clear elderly read-back
    - Banking acronyms -> clear Devanagari + English
    """
    out = text

    # 1. Currency: ₹500 or ₹ 1,500 or Rs. 500 (protect amount from digit-by-digit expansion)
    def _replace_rupees(match: re.Match) -> str:
        num = match.group(1).replace(",", "")
        return f"__KEEP_{num}__ रुपये"

    out = re.sub(r"₹\s*([\d,]+(?:\.\d+)?)", _replace_rupees, out)
    out = re.sub(r"\bRs\.?\s*([\d,]+(?:\.\d+)?)", _replace_rupees, out, flags=re.IGNORECASE)

    # 2. Dates: DD/MM/YYYY -> DD <Month> YYYY (protect year from digit-by-digit expansion)
    def _replace_date(match: re.Match) -> str:
        day, month, year = match.group(1), match.group(2), match.group(3)
        month_name = HINDI_MONTHS.get(month, month)
        return f"{int(day)} {month_name} __KEEP_{year}__"

    out = re.sub(r"\b(\d{2})/(\d{2})/(\d{4})\b", _replace_date, out)

    # 3. Long digit sequences (4+ digits, e.g. PIN, mobile, account, 14448) -> Devanagari digit-by-digit
    def _replace_long_digits(match: re.Match) -> str:
        return expand_digits_to_hindi(match.group(0))

    out = re.sub(r"\b\d{4,18}\b", _replace_long_digits, out)

    # Restore protected currency amounts and calendar years
    out = re.sub(r"__KEEP_([\d.]+)__", r"\1", out)

    # 4. Acronyms
    for acr, expansion in ACRONYM_EXPANSIONS.items():
        out = re.sub(rf"\b{re.escape(acr)}\b", expansion, out)

    # 5. Clean extra spaces
    out = re.sub(r"\s{2,}", " ", out).strip()
    return out
