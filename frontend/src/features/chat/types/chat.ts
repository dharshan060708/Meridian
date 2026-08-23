export interface SymptomAnalysis {
  symptoms: string[]
  severity_score: number
  risk_level: 'low' | 'medium' | 'high'
  possible_conditions: string[]
  urgency_recommendation: string
}

export interface ExtractedSymptom {
  name: string
  canonical_name: string
  location: string
  severity: string
  duration?: string
  onset: string
  progression: string
  frequency?: string
  negated: boolean
  associated_symptoms: string[]
  context?: string
  confidence: number
}

export interface TriageResult {
  risk_level: 'low' | 'medium' | 'high' | 'emergency'
  severity_score: number
  urgency: 'routine' | 'same_day' | 'urgent' | 'emergent' | 'critical'
  emergency: boolean
  reasoning: string
  red_flags: string[]
  emergency_indicators: string[]
  recommended_actions: string[]
  specialist_suggestions: string[]
  follow_up_timeframe?: string
  metadata?: Record<string, any>
}

export interface DoctorRecommendation {
  specialist: string
  confidence: number
  reasoning: string
  alternative_specialists: string[]
}

export interface Citation {
  id: string
  title: string
  source: string
  excerpt: string
  url?: string
  retrieval_score: number
  verified: boolean
}

export interface Disclaimer {
  level: 'general' | 'high_risk' | 'emergency'
  text: string
  short_text: string
  prominent: boolean
}

export interface EmergencyDetectionResult {
  is_emergency: boolean
  indicators: string[]
  matched_patterns: string[]
  urgency_message: string
  confidence: number
}

export interface RedFlagDetectionResult {
  red_flags: string[]
  matched_patterns: string[]
  risk_level: 'low' | 'medium' | 'high' | 'critical'
  recommendation: string
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  symptom_analysis?: SymptomAnalysis
  extracted_symptoms?: ExtractedSymptom[]
  triage_result?: TriageResult
  disclaimer?: Disclaimer
  emergency_detection?: EmergencyDetectionResult
  red_flag_detection?: RedFlagDetectionResult
  sources?: string[]
  citations?: Citation[]
  recommended_specialist?: string
  doctor_recommendation?: DoctorRecommendation
}

export interface Conversation {
  id: string
  title: string
  created_at?: string
  updated_at?: string
  message_count?: number
}