"""Phonetic repair pass using (raw_transcript, question_prompt, slot_type, glossary)."""

from typing import Optional
from app.providers.base import LLMProvider, RepairResult


CIVIC_BANKING_GLOSSARY = [
    "KYC",
    "IFSC",
    "SBIN",
    "PUNB",
    "BARB",
    "UBIN",
    "CNRB",
    "RB-IOS",
    "Ombudsman",
    "Aadhaar",
    "Passbook",
    "Nominee",
    "Pension",
    "Lucknow",
    "Varanasi",
    "Kanpur",
    "Prayagraj",
    "Bhopal",
    "Indore",
    "Jabalpur",
    "Gwalior",
]


async def repair_transcript(
    llm: LLMProvider,
    raw_transcript: str,
    question_prompt: str,
    slot_type: str,
    extra_glossary: Optional[list[str]] = None,
) -> RepairResult:
    glossary = CIVIC_BANKING_GLOSSARY + (extra_glossary or [])
    return await llm.phonetic_repair(
        raw_transcript=raw_transcript,
        question_prompt=question_prompt,
        slot_type=slot_type,
        glossary=glossary,
    )
