import { useEffect, useRef, useState } from "react";
import {
  confirmReadback,
  createSession,
  deleteSession,
  editField,
  fullDocUrl,
  generateDocument,
  sendVoiceTurn,
} from "./api";
import type {
  Citation,
  DirectoryCandidate,
  FSMState,
  GeneratedDocResponse,
} from "./types";

const STEP_LABELS: Record<FSMState, string> = {
  DIAGNOSE: "चरण 1/5: समस्या सुनना",
  RIGHTS_EXPLAIN: "चरण 2/5: आपके अधिकार",
  SLOT_FILL: "चरण 3/5: जानकारी भरना",
  READBACK_GATE: "चरण 4/5: बोलकर जांच (Read-Back)",
  GENERATE: "चरण 5/5: दस्तावेज़ तैयार",
};

const FIELD_LABELS_HI: Record<string, string> = {
  full_name: "पूरा नाम (Full Name)",
  father_or_spouse_name: "पिता/पति का नाम",
  date_of_birth: "जन्म तिथि (DOB)",
  account_number: "खाता संख्या (Account No.)",
  ifsc_code: "IFSC कोड",
  bank_name: "बैंक का नाम",
  branch_name: "शाखा (Branch)",
  mobile_number: "मोबाइल नंबर",
  pincode: "PIN कोड",
  district: "जिला (District)",
  state: "राज्य (State)",
  id_type: "पहचान पत्र (ID Type)",
  id_number_last4: "ID अंतिम 4 अंक",
  prior_complaint_filed: "पहले बैंक शिकायत की?",
  bank_reply_status: "बैंक का जवाब",
  prior_complaint_date: "शिकायत की तारीख",
  disputed_amount_inr: "विवादित राशि (₹)",
  grievance_summary: "शिकायत विवरण",
};

export function App() {
  const [sessionId, setSessionId] = useState<string>("");
  const [fsmState, setFsmState] = useState<FSMState>("DIAGNOSE");
  const [promptHi, setPromptHi] = useState<string>("सत्र शुरू हो रहा है...");
  const [promptEn, setPromptEn] = useState<string>("Starting session...");
  const [audioB64, setAudioB64] = useState<string>("");
  const [slots, setSlots] = useState<Record<string, string | number | boolean | null>>({});
  const [citations, setCitations] = useState<Citation[]>([]);
  const [offerFallback, setOfferFallback] = useState<boolean>(false);
  const [candidates, setCandidates] = useState<DirectoryCandidate[]>([]);
  const [typedInput, setTypedInput] = useState<string>("");
  const [longNarrativeMode, setLongNarrativeMode] = useState<boolean>(false);
  const [recording, setRecording] = useState<boolean>(false);
  const [busy, setBusy] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string>("");
  const [generatedDoc, setGeneratedDoc] = useState<GeneratedDocResponse | null>(null);
  const [editingField, setEditingField] = useState<string | null>(null);
  const [editValue, setEditValue] = useState<string>("");

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);

  useEffect(() => {
    void startNewSession();
  }, []);

  async function startNewSession() {
    setBusy(true);
    setErrorMsg("");
    setGeneratedDoc(null);
    setSlots({});
    setCitations([]);
    try {
      const res = await createSession();
      setSessionId(res.session_id);
      setFsmState(res.state);
      setPromptHi(res.prompt_hi);
      setPromptEn(res.prompt_en);
      setAudioB64(res.audio_base64);
    } catch {
      setErrorMsg("सर्वर से जुड़ने में समस्या हुई। कृपया दोबारा प्रयास करें।");
    } finally {
      setBusy(false);
    }
  }

  function playAudio(b64: string) {
    if (!b64) return;
    const audio = new Audio(`data:audio/wav;base64,${b64}`);
    void audio.play().catch(() => {});
  }

  async function handleDeleteData() {
    if (sessionId) {
      await deleteSession(sessionId);
    }
    await startNewSession();
  }

  async function submitTextOrAudio(opts: { audioBlob?: Blob; textOverride?: string }) {
    if (!sessionId) return;
    setBusy(true);
    setErrorMsg("");
    try {
      const mode =
        fsmState === "DIAGNOSE" && longNarrativeMode ? "long_narrative" : "standard";
      const res = await sendVoiceTurn({
        sessionId,
        inputMode: mode,
        audioBlob: opts.audioBlob,
        textOverride: opts.textOverride,
      });
      setFsmState(res.state);
      setPromptHi(res.prompt_hi);
      setPromptEn(res.prompt_en);
      setAudioB64(res.audio_base64);
      setSlots(res.slots);
      setCitations(res.citations);
      setOfferFallback(res.offer_helper_fallback);
      setCandidates(res.candidates);
      setTypedInput("");
      playAudio(res.audio_base64);
    } catch (e) {
      setErrorMsg(e instanceof Error ? e.message : "Error processing turn");
    } finally {
      setBusy(false);
    }
  }

  async function toggleMic() {
    if (recording && mediaRecorderRef.current) {
      mediaRecorderRef.current.stop();
      setRecording(false);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream);
      chunksRef.current = [];
      mr.ondataavailable = (ev) => {
        if (ev.data.size > 0) chunksRef.current.push(ev.data);
      };
      mr.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(chunksRef.current, { type: "audio/wav" });
        void submitTextOrAudio({ audioBlob: blob });
      };
      mediaRecorderRef.current = mr;
      mr.start();
      setRecording(true);
    } catch {
      setErrorMsg("माइक की अनुमति नहीं मिली। कृपया नीचे टाइप करके उत्तर दें।");
      setOfferFallback(true);
    }
  }

  async function handleConfirmReadback() {
    if (!sessionId) return;
    setBusy(true);
    try {
      const res = await confirmReadback(sessionId);
      if (res.state) setFsmState(res.state);
      if (res.prompt_hi) setPromptHi(res.prompt_hi);
      if (res.prompt_en) setPromptEn(res.prompt_en);
      const doc = await generateDocument(sessionId);
      setGeneratedDoc(doc);
      setAudioB64(doc.audio_base64);
      playAudio(doc.audio_base64);
    } catch (e) {
      setErrorMsg(e instanceof Error ? e.message : "Failed to generate document");
    } finally {
      setBusy(false);
    }
  }

  async function handleSaveEdit() {
    if (!sessionId || !editingField) return;
    setBusy(true);
    try {
      const res = await editField(sessionId, editingField, editValue);
      if (res.slots) setSlots(res.slots);
      if (res.prompt_hi) setPromptHi(res.prompt_hi);
      if (res.prompt_en) setPromptEn(res.prompt_en);
      if (res.audio_base64) setAudioB64(res.audio_base64);
      setEditingField(null);
      setEditValue("");
    } catch (e) {
      setErrorMsg(e instanceof Error ? e.message : "Edit failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="app-shell">
      <header className="top-bar">
        <span className="step-badge">{STEP_LABELS[fsmState]}</span>
        <button type="button" className="btn btn-danger" onClick={handleDeleteData}>
          डेटा हटाएं (Delete)
        </button>
      </header>

      <section className="card" aria-live="polite">
        <p className="prompt-hi">{promptHi}</p>
        <p className="prompt-en">{promptEn}</p>
        <div style={{ marginTop: "12px", display: "flex", gap: "10px", flexWrap: "wrap" }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={() => playAudio(audioB64)}
            disabled={!audioB64}
          >
            🔊 फिर से सुनें (Replay Audio)
          </button>
        </div>

        {citations.length > 0 && (
          <div className="citation-box">
            <strong>प्रमाणित नियम (Verified RBI Rule):</strong>{" "}
            {citations.map((c) => `${c.document_name} [${c.clause_id}]`).join(" | ")}
          </div>
        )}
      </section>

      {errorMsg && (
        <section className="card" style={{ borderColor: "#b00020", color: "#b00020" }}>
          <strong>{errorMsg}</strong>
        </section>
      )}

      {fsmState !== "READBACK_GATE" && fsmState !== "GENERATE" && (
        <section className="card">
          {fsmState === "DIAGNOSE" && (
            <label style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "12px" }}>
              <input
                type="checkbox"
                checked={longNarrativeMode}
                onChange={(e) => setLongNarrativeMode(e.target.checked)}
                style={{ width: "22px", height: "22px" }}
              />
              <span>लंबी कहानी / Hinglish मोड (Wispr Narrative Cleanup)</span>
            </label>
          )}

          <button
            type="button"
            className={`mic-btn ${recording ? "recording" : ""}`}
            onClick={toggleMic}
            disabled={busy}
          >
            {recording ? "⏹️ बोलना पूरा हुआ (Stop)" : "🎤 बोलने के लिए दबाएं (Tap to Speak)"}
          </button>

          <div style={{ marginTop: "14px" }}>
            <input
              type="text"
              className="helper-input"
              placeholder={
                offerFallback
                  ? "सहायक यहाँ टाइप करें (Helper tap-to-type)..."
                  : "या यहाँ लिखकर भेजें (Or type here)..."
              }
              value={typedInput}
              onChange={(e) => setTypedInput(e.target.value)}
            />
            <button
              type="button"
              className="btn btn-primary"
              style={{ width: "100%" }}
              disabled={busy || !typedInput.trim()}
              onClick={() => void submitTextOrAudio({ textOverride: typedInput })}
            >
              भेजें (Submit)
            </button>
          </div>

          {candidates.length > 0 && (
            <div style={{ marginTop: "12px" }}>
              <strong>सुझाए गए विकल्प (Tap to select):</strong>
              <div style={{ display: "flex", flexDirection: "column", gap: "8px", marginTop: "8px" }}>
                {candidates.map((c, i) => {
                  const val = c.pincode || c.ifsc || "";
                  const label = c.pincode
                    ? `${c.pincode} — ${c.village_or_locality}, ${c.district}`
                    : `${c.ifsc} — ${c.bank}, ${c.branch}`;
                  return (
                    <button
                      key={i}
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => void submitTextOrAudio({ textOverride: val })}
                    >
                      {label}
                    </button>
                  );
                })}
              </div>
            </div>
          )}
        </section>
      )}

      {fsmState === "READBACK_GATE" && (
        <section className="card">
          <h2 style={{ marginTop: 0 }}>सत्यापन कार्ड (Bilingual Verification Card)</h2>
          {Object.entries(slots).map(([key, val]) => (
            <div key={key} className="verify-row">
              <div>
                <div style={{ fontWeight: 700 }}>{FIELD_LABELS_HI[key] || key}</div>
                <div>{String(val)}</div>
              </div>
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => {
                  setEditingField(key);
                  setEditValue(String(val ?? ""));
                }}
              >
                बदलें (Edit)
              </button>
            </div>
          ))}

          {editingField && (
            <div style={{ marginTop: "14px", padding: "12px", background: "#eef4ff", borderRadius: "10px" }}>
              <div>
                <strong>{FIELD_LABELS_HI[editingField] || editingField} बदलें:</strong>
              </div>
              <input
                className="helper-input"
                value={editValue}
                onChange={(e) => setEditValue(e.target.value)}
              />
              <button type="button" className="btn btn-primary" onClick={handleSaveEdit}>
                सहेजें (Save)
              </button>
            </div>
          )}

          <button
            type="button"
            className="btn btn-confirm"
            style={{ marginTop: "16px" }}
            disabled={busy}
            onClick={handleConfirmReadback}
          >
            ✅ हाँ, सब सही है — दस्तावेज़ बनाएं (Confirm & Generate)
          </button>
        </section>
      )}

      {generatedDoc && (
        <section className="card">
          <h2 style={{ marginTop: 0 }}>✅ दस्तावेज़ तैयार है (Ready)</h2>
          <p>
            <strong>30-सेकंड चेकलिस्ट:</strong> {generatedDoc.checklist_hi}
          </p>
          <div style={{ display: "flex", flexDirection: "column", gap: "10px" }}>
            <a
              className="btn btn-primary"
              style={{ textAlign: "center", textDecoration: "none" }}
              href={fullDocUrl(generatedDoc.pdf_url)}
              target="_blank"
              rel="noreferrer"
            >
              📄 PDF डाउनलोड करें (Download PDF)
            </a>
            <a
              className="btn btn-secondary"
              style={{ textAlign: "center", textDecoration: "none" }}
              href={`https://wa.me/?text=${encodeURIComponent(
                generatedDoc.hindi_letter || generatedDoc.checklist_hi
              )}`}
              target="_blank"
              rel="noreferrer"
            >
              💬 WhatsApp पर साझा करें (Share on WhatsApp)
            </a>
            {generatedDoc.english_letter && (
              <button
                type="button"
                className="btn btn-secondary"
                onClick={() => void navigator.clipboard.writeText(generatedDoc.english_letter || "")}
              >
                📋 पत्र कॉपी करें (Copy Letter Text)
              </button>
            )}
          </div>
        </section>
      )}
    </main>
  );
}

export default App;
