"""Tests for Dual-ASR Router enforcing strict PII air-gap."""

import pytest

from app.core.schemas import FSMState
from app.providers.mock_providers import MockAI4BharatASR, MockWisprFlowASR
from app.speech.router import DualASRRouter, PII_SLOTS


@pytest.mark.asyncio
async def test_pii_slots_and_slot_fill_always_route_to_ai4bharat():
    router = DualASRRouter(MockAI4BharatASR(), MockWisprFlowASR())

    # Even if caller passes input_mode="long_narrative" or "helper_dictation",
    # SLOT_FILL and READBACK_GATE MUST NEVER call Wispr Flow.
    for state in (FSMState.SLOT_FILL, FSMState.READBACK_GATE, FSMState.GENERATE):
        for mode in ("standard", "long_narrative", "helper_dictation"):
            res = await router.transcribe(
                b"TEXT:1234",
                state=state,
                input_mode=mode,  # type: ignore[arg-type]
                current_slot="account_number",
            )
            assert res.engine == "ai4bharat"

    # Any PII slot in any state MUST route to ai4bharat
    for slot in PII_SLOTS:
        assert router.select_engine(FSMState.DIAGNOSE, input_mode="long_narrative", current_slot=slot) == "ai4bharat"


@pytest.mark.asyncio
async def test_diagnose_long_narrative_routes_to_wispr_flow_and_cleans_fillers():
    router = DualASRRouter(MockAI4BharatASR(), MockWisprFlowASR())
    raw = b"TEXT:Um matlab mera SBI nahi PNB account freeze ho gaya hai"
    res = await router.transcribe(raw, state=FSMState.DIAGNOSE, input_mode="long_narrative")
    assert res.engine == "wispr_flow"
    assert "um" not in res.text.lower()
    assert "matlab" not in res.text.lower()
    assert "PNB" in res.text
