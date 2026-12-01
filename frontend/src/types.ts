export type FSMState =
  | "DIAGNOSE"
  | "RIGHTS_EXPLAIN"
  | "SLOT_FILL"
  | "READBACK_GATE"
  | "GENERATE";

export type WorkflowType = "BANK_KYC_UPDATE" | "RBIOS_GRIEVANCE" | null;

export interface Citation {
  document_name: string;
  clause_id: string;
  effective_date: string;
  score: number;
  excerpt: string;
}

export interface DirectoryCandidate {
  pincode?: string;
  office_name?: string;
  village_or_locality?: string;
  district?: string;
  state?: string;
  ifsc?: string;
  bank?: string;
  branch?: string;
  city?: string;
}

export interface TurnResponse {
  session_id: string;
  state: FSMState;
  workflow: WorkflowType;
  asr_engine: string;
  raw_transcript: string;
  processed_text: string;
  prompt_hi: string;
  prompt_en: string;
  normalized_tts_text: string;
  audio_base64: string;
  step_index: number;
  total_steps: number;
  current_slot: string | null;
  slots: Record<string, string | number | boolean | null>;
  citations: Citation[];
  safe_refusal: boolean;
  offer_helper_fallback: boolean;
  candidates: DirectoryCandidate[];
  readback_confirmed: boolean;
  rbios_admissible: boolean | null;
  rbios_admissibility_reason: string | null;
}

export interface GeneratedDocResponse {
  session_id: string;
  workflow: WorkflowType;
  level?: string;
  rbios_admissible?: boolean | null;
  pdf_url: string;
  english_letter?: string;
  hindi_letter?: string;
  checklist_hi: string;
  checklist_en: string;
  audio_base64: string;
}
