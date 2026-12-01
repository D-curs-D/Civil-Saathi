"""Tests for deterministic pre-TTS Indian text normalizer."""

from app.speech.tts_normalizer import normalize_for_tts


def test_tts_normalizer_expands_currency_dates_digits_and_acronyms():
    text = "आपके ₹1,500 का रिफंड 15/08/2026 तक KYC और PIN 226001 के साथ RBI नियम से होगा।"
    out = normalize_for_tts(text)

    assert "1500 रुपये" in out
    assert "15 अगस्त 2026" in out
    assert "दो दो छह शून्य शून्य एक" in out
    assert "के वाई सी (KYC)" in out
    assert "आर बी आई (RBI)" in out
    assert "₹" not in out
