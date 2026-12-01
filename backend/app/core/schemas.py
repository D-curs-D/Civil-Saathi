"""Strict Pydantic v2 schemas for KYC Update, RB-IOS Grievance, and FSM Session State."""

from enum import Enum
import time
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator
import re


class FSMState(str, Enum):
    DIAGNOSE = "DIAGNOSE"
    RIGHTS_EXPLAIN = "RIGHTS_EXPLAIN"
    SLOT_FILL = "SLOT_FILL"
    READBACK_GATE = "READBACK_GATE"
    GENERATE = "GENERATE"


class WorkflowType(str, Enum):
    BANK_KYC_UPDATE = "BANK_KYC_UPDATE"
    RBIOS_GRIEVANCE = "RBIOS_GRIEVANCE"


class Citation(BaseModel):
    document_name: str
    clause_id: str
    effective_date: str
    score: float
    excerpt: str


class KYCUpdateForm(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    father_or_spouse_name: str = Field(..., min_length=2, max_length=120)
    date_of_birth: str = Field(..., pattern=r"^\d{2}/\d{2}/\d{4}$")
    account_number: str = Field(..., pattern=r"^\d{9,18}$")
    ifsc_code: str = Field(..., pattern=r"^[A-Z]{4}0[A-Z0-9]{6}$")
    bank_name: Optional[str] = None
    branch_name: Optional[str] = None
    mobile_number: str = Field(..., pattern=r"^[6-9]\d{9}$")
    pincode: str = Field(..., pattern=r"^\d{6}$")
    village_or_locality: Optional[str] = None
    tehsil: Optional[str] = None
    district: Optional[str] = None
    state: Optional[str] = None
    id_type: Literal["Aadhaar", "Voter ID", "PAN", "Senior Citizen Card"] = "Aadhaar"
    id_number_last4: str = Field(..., pattern=r"^\d{4}$")
    senior_citizen_flag: bool = False
    kyc_update_reason: str = "Periodic Re-KYC"

    @field_validator("ifsc_code", mode="before")
    @classmethod
    def normalize_ifsc(cls, v: str) -> str:
        return re.sub(r"\s+", "", str(v)).upper()


class RBIOSGrievanceForm(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    mobile_number: str = Field(..., pattern=r"^[6-9]\d{9}$")
    bank_name: str = Field(..., min_length=2, max_length=120)
    branch_name: str = Field(..., min_length=2, max_length=120)
    ifsc_code: str = Field(..., pattern=r"^[A-Z]{4}0[A-Z0-9]{6}$")
    account_number: str = Field(..., pattern=r"^\d{9,18}$")
    pincode: str = Field(..., pattern=r"^\d{6}$")
    prior_complaint_filed: bool = False
    prior_complaint_date: Optional[str] = None
    prior_complaint_reference: Optional[str] = None
    bank_reply_status: Literal["no_reply", "rejected", "unsatisfactory", "not_filed"] = "not_filed"
    disputed_amount_inr: float = Field(default=0.0, ge=0.0)
    grievance_summary: str = Field(..., min_length=10, max_length=2000)

    @field_validator("ifsc_code", mode="before")
    @classmethod
    def normalize_ifsc(cls, v: str) -> str:
        return re.sub(r"\s+", "", str(v)).upper()


class SessionState(BaseModel):
    session_id: str
    state: FSMState = FSMState.DIAGNOSE
    workflow: Optional[WorkflowType] = None
    slots: dict[str, Any] = Field(default_factory=dict)
    current_slot: Optional[str] = None
    slot_chunk_buffer: list[str] = Field(default_factory=list)
    slot_failures: dict[str, int] = Field(default_factory=dict)
    readback_confirmed: bool = False
    citations: list[Citation] = Field(default_factory=list)
    rbios_admissible: Optional[bool] = None
    rbios_admissibility_reason: Optional[str] = None
    last_prompt_hi: str = ""
    last_prompt_en: str = ""
    created_at: float = Field(default_factory=time.time)
    updated_at: float = Field(default_factory=time.time)
    generated_files: list[str] = Field(default_factory=list)
