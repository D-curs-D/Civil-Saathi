"""Regex validators, UP/MP PIN & RBI IFSC directory grounders, 4-digit chunking, and fuzzy matcher."""

from dataclasses import dataclass, field
from datetime import datetime
from difflib import SequenceMatcher
import json
from pathlib import Path
import re
from typing import Any, Optional

from app.config import settings


@dataclass
class ValidationResult:
    valid: bool
    normalized_value: Any = None
    error_hi: str = ""
    error_en: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)
    candidates: list[dict[str, Any]] = field(default_factory=list)


class DirectoryStore:
    """Loads local UP/MP PIN-code and RBI IFSC lookup tables."""

    def __init__(self, data_dir: Optional[Path] = None):
        base = data_dir or settings.DATA_DIR
        self.pincodes_path = base / "directories" / "up_mp_pincodes.json"
        self.ifsc_path = base / "directories" / "rbi_ifsc.json"
        self._pincodes: list[dict[str, Any]] = []
        self._ifscs: list[dict[str, Any]] = []
        self._load()

    def _load(self) -> None:
        if self.pincodes_path.exists():
            self._pincodes = json.loads(self.pincodes_path.read_text(encoding="utf-8"))
        if self.ifsc_path.exists():
            self._ifscs = json.loads(self.ifsc_path.read_text(encoding="utf-8"))

    def lookup_pincode(self, pincode: str) -> Optional[dict[str, Any]]:
        for row in self._pincodes:
            if row["pincode"] == pincode:
                return row
        return None

    def lookup_ifsc(self, ifsc: str) -> Optional[dict[str, Any]]:
        target = ifsc.strip().upper()
        for row in self._ifscs:
            if row["ifsc"].upper() == target:
                return row
        return None

    def fuzzy_pincode_candidates(self, query: str, limit: int = 3) -> list[dict[str, Any]]:
        q = query.strip().lower()
        scored: list[tuple[float, dict[str, Any]]] = []
        for row in self._pincodes:
            searchable = f"{row['pincode']} {row['village_or_locality']} {row['tehsil']} {row['district']}".lower()
            if q and q in searchable:
                score = 0.95
            else:
                score = max(
                    SequenceMatcher(None, q, row["pincode"]).ratio(),
                    SequenceMatcher(None, q, row["district"].lower()).ratio(),
                    SequenceMatcher(None, q, row["village_or_locality"].lower()).ratio(),
                )
            scored.append((score, row))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored[:limit]]

    def fuzzy_ifsc_candidates(self, query: str, limit: int = 3) -> list[dict[str, Any]]:
        q = query.strip().lower()
        scored: list[tuple[float, dict[str, Any]]] = []
        for row in self._ifscs:
            searchable = f"{row['ifsc']} {row['bank']} {row['branch']} {row['city']}".lower()
            if q and q in searchable:
                score = 0.95
            else:
                score = max(
                    SequenceMatcher(None, q, row["ifsc"].lower()).ratio(),
                    SequenceMatcher(None, q, f"{row['bank']} {row['branch']}".lower()).ratio(),
                    SequenceMatcher(None, q, row["city"].lower()).ratio(),
                )
            scored.append((score, row))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored[:limit]]


_DIRECTORY = DirectoryStore()


def get_directory_store() -> DirectoryStore:
    return _DIRECTORY


def validate_pincode(raw: str, directory: Optional[DirectoryStore] = None) -> ValidationResult:
    dir_store = directory or _DIRECTORY
    digits = re.sub(r"\D", "", str(raw))
    if not re.fullmatch(r"\d{6}", digits):
        return ValidationResult(
            valid=False,
            error_hi="कृपया 6 अंकों का सही PIN कोड बताएं, जैसे 2 2 6 0 0 1।",
            error_en="Please provide a valid 6-digit PIN code, e.g. 226001.",
            candidates=dir_store.fuzzy_pincode_candidates(str(raw), limit=3),
        )
    entry = dir_store.lookup_pincode(digits)
    if entry is None:
        return ValidationResult(
            valid=False,
            error_hi=f"PIN कोड {digits} हमारी UP/MP सूची में नहीं मिला। कृपया सही PIN कोड या शहर का नाम बताएं।",
            error_en=f"PIN code {digits} was not found in our UP/MP directory.",
            candidates=dir_store.fuzzy_pincode_candidates(digits, limit=3),
        )
    return ValidationResult(valid=True, normalized_value=digits, metadata=entry)


def validate_ifsc(raw: str, directory: Optional[DirectoryStore] = None) -> ValidationResult:
    dir_store = directory or _DIRECTORY
    cleaned = re.sub(r"\s+", "", str(raw)).upper()
    if not re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", cleaned):
        return ValidationResult(
            valid=False,
            error_hi="कृपया 11 अक्षरों का सही IFSC कोड बताएं, जैसे S B I N 0 0 0 0 1 2 5।",
            error_en="Please provide a valid 11-character IFSC code (e.g. SBIN0000125).",
            candidates=dir_store.fuzzy_ifsc_candidates(str(raw), limit=3),
        )
    entry = dir_store.lookup_ifsc(cleaned)
    if entry is None:
        return ValidationResult(
            valid=False,
            error_hi=f"IFSC कोड {cleaned} हमारी बैंक शाखा सूची में नहीं मिला। कृपया शाखा का नाम या सही IFSC बताएं।",
            error_en=f"IFSC code {cleaned} was not found in our branch directory.",
            candidates=dir_store.fuzzy_ifsc_candidates(cleaned, limit=3),
        )
    return ValidationResult(valid=True, normalized_value=cleaned, metadata=entry)


def validate_mobile(raw: str) -> ValidationResult:
    digits = re.sub(r"\D", "", str(raw))
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    if not re.fullmatch(r"[6-9]\d{9}", digits):
        return ValidationResult(
            valid=False,
            error_hi="कृपया 10 अंकों का सही मोबाइल नंबर बताएं (जो 6, 7, 8 या 9 से शुरू हो)।",
            error_en="Please provide a valid 10-digit Indian mobile number.",
        )
    return ValidationResult(valid=True, normalized_value=digits)


def validate_dob(raw: str) -> ValidationResult:
    text = str(raw).strip().replace("-", "/")
    if not re.fullmatch(r"\d{2}/\d{2}/\d{4}", text):
        return ValidationResult(
            valid=False,
            error_hi="कृपया जन्म तिथि DD/MM/YYYY में बताएं, जैसे 15/08/1955।",
            error_en="Please provide date of birth in DD/MM/YYYY format, e.g. 15/08/1955.",
        )
    try:
        dt = datetime.strptime(text, "%d/%m/%Y")
        if dt.year < 1900 or dt > datetime.now():
            raise ValueError("out of range")
    except ValueError:
        return ValidationResult(
            valid=False,
            error_hi="यह जन्म तिथि सही नहीं लगती। कृपया दिन, महीना और साल फिर से बताएं।",
            error_en="Invalid calendar date for date of birth.",
        )
    age = (datetime.now() - dt).days // 365
    return ValidationResult(
        valid=True,
        normalized_value=text,
        metadata={"age_years": age, "is_senior_citizen": age >= 60},
    )


def validate_account_chunk(raw: str) -> ValidationResult:
    digits = re.sub(r"\D", "", str(raw))
    if not (1 <= len(digits) <= 6):
        return ValidationResult(
            valid=False,
            error_hi="कृपया एक बार में 4 अंक बोलें, जैसे 1 2 3 4।",
            error_en="Please speak 4 digits at a time, e.g. 1234.",
        )
    return ValidationResult(valid=True, normalized_value=digits)


def validate_account_number(raw: str) -> ValidationResult:
    digits = re.sub(r"\D", "", str(raw))
    if not re.fullmatch(r"\d{9,18}", digits):
        return ValidationResult(
            valid=False,
            error_hi="खाता संख्या 9 से 18 अंकों की होनी चाहिए। कृपया दोबारा जांचें।",
            error_en="Account number must be 9 to 18 digits.",
        )
    return ValidationResult(valid=True, normalized_value=digits)


def validate_last4(raw: str) -> ValidationResult:
    digits = re.sub(r"\D", "", str(raw))
    if len(digits) > 4:
        digits = digits[-4:]
    if not re.fullmatch(r"\d{4}", digits):
        return ValidationResult(
            valid=False,
            error_hi="कृपया अपने पहचान पत्र के अंतिम 4 अंक बताएं।",
            error_en="Please provide the last 4 digits of your ID document.",
        )
    return ValidationResult(valid=True, normalized_value=digits)


def format_digits_for_readback(value: str) -> str:
    """Space out digits for slow digit-by-digit spoken read-back."""
    return " ".join(list(str(value)))


def spell_name_for_readback(name: str) -> str:
    """Spell out a name letter-by-letter for slow read-back."""
    return " ".join(ch for ch in str(name).upper() if ch != " ")
