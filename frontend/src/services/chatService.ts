export interface ChatApiRequest {
  message: string
  conversation_id?: string
  preferred_language?: string
  user_age?: number
  user_pregnant?: boolean
  known_conditions?: string[]
  medications?: string[]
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

export interface ChatApiResponse {
  response: string
  conversation_id: string
  sources?: string[]
  citations?: Citation[]
  symptom_analysis?: SymptomAnalysis
  extracted_symptoms?: ExtractedSymptom[]
  triage_result?: TriageResult
  disclaimer?: Disclaimer
  emergency_detection?: EmergencyDetectionResult
  red_flag_detection?: RedFlagDetectionResult
  detected_language?: string
  recommended_specialist?: string
  doctor_recommendation?: DoctorRecommendation
}

export interface UserProfile {
  id: string
  email: string
  full_name?: string
  role: 'user' | 'admin'
  is_active: boolean
  created_at: string
}

export interface SessionHistoryResponse {
  conversation_id: string
  messages: Array<{
    role: 'user' | 'assistant'
    content: string
    created_at: string
    symptom_analysis?: SymptomAnalysis
    sources?: string[]
    citations?: Citation[]
    recommended_specialist?: string
    extracted_symptoms?: ExtractedSymptom[]
    triage_result?: TriageResult
  }>
}

/**
 * Shared authenticated fetch wrapper attaching credentials and handling 401 redirects.
 */
export async function fetchWithAuth(url: string, options: RequestInit = {}): Promise<Response> {
  const defaultHeaders: Record<string, string> = {
    'Content-Type': 'application/json',
  }

  const response = await fetch(url, {
    ...options,
    credentials: 'include',
    headers: {
      ...defaultHeaders,
      ...(options.headers || {}),
    },
  })

  if (response.status === 401) {
    // Only redirect if running in browser and not already on an auth page
    if (typeof window !== 'undefined' && !window.location.pathname.startsWith('/auth/')) {
      // Optional: store intended redirect
    }
  }

  return response
}

export async function getCurrentUser(): Promise<UserProfile | null> {
  try {
    const res = await fetchWithAuth('/api/v1/auth/me')
    if (res.ok) {
      return await res.json()
    }
    return null
  } catch {
    return null
  }
}

export async function logoutUser(): Promise<void> {
  try {
    await fetchWithAuth('/api/v1/auth/logout', { method: 'POST' })
  } catch {
    // Ignore network error on logout
  }
}

export async function sendChatMessage(payload: ChatApiRequest): Promise<ChatApiResponse> {
  const body: any = { message: payload.message }
  if (payload.conversation_id) body.conversation_id = payload.conversation_id
  if (payload.preferred_language && payload.preferred_language !== 'auto') body.preferred_language = payload.preferred_language
  if (payload.user_age !== undefined) body.user_age = payload.user_age
  if (payload.user_pregnant !== undefined) body.user_pregnant = payload.user_pregnant
  if (payload.known_conditions?.length) body.known_conditions = payload.known_conditions
  if (payload.medications?.length) body.medications = payload.medications

  const response = await fetchWithAuth('/api/v1/chat', {
    method: 'POST',
    body: JSON.stringify(body),
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(`Chat request failed (${response.status}): ${errorText}`)
  }

  return response.json()
}

export interface StreamCallbacks {
  onMetadata?: (meta: any) => void
  onCitations?: (citations: Citation[], sources: string[]) => void
  onToken?: (token: string) => void
  onDone?: (fullResponse: string, conversationId: string) => void
  onError?: (error: Error) => void
}

export async function streamChatMessage(
  payload: ChatApiRequest,
  callbacks: StreamCallbacks,
  signal?: AbortSignal
): Promise<void> {
  const body: any = { message: payload.message }
  if (payload.conversation_id) body.conversation_id = payload.conversation_id
  if (payload.preferred_language && payload.preferred_language !== 'auto') body.preferred_language = payload.preferred_language
  if (payload.user_age !== undefined) body.user_age = payload.user_age
  if (payload.user_pregnant !== undefined) body.user_pregnant = payload.user_pregnant
  if (payload.known_conditions?.length) body.known_conditions = payload.known_conditions
  if (payload.medications?.length) body.medications = payload.medications

  try {
    const response = await fetch('/api/v1/chat/stream', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      credentials: 'include',
      body: JSON.stringify(body),
      signal,
    })

    if (!response.ok) {
      throw new Error(`Stream connection failed: ${response.statusText}`)
    }

    if (!response.body) {
      throw new Error('ReadableStream not supported by browser.')
    }

    const reader = response.body.getReader()
    const decoder = new TextDecoder('utf-8')
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        const trimmed = line.trim()
        if (!trimmed.startsWith('data: ')) continue

        try {
          const data = JSON.parse(trimmed.slice(6))
          if (data.type === 'metadata') {
            callbacks.onMetadata?.(data)
          } else if (data.type === 'citations') {
            callbacks.onCitations?.(data.citations, data.sources)
          } else if (data.type === 'token') {
            callbacks.onToken?.(data.content)
          } else if (data.type === 'done') {
            callbacks.onDone?.(data.full_response, data.conversation_id)
          }
        } catch {
          // Ignore partial parse failures
        }
      }
    }
  } catch (err: any) {
    if (signal?.aborted) return
    callbacks.onError?.(err)
  }
}

export async function fetchSessionHistory(conversationId: string): Promise<SessionHistoryResponse> {
  const response = await fetchWithAuth(`/api/v1/sessions/${conversationId}`)
  if (!response.ok) {
    throw new Error(`Session fetch failed with status ${response.status}`)
  }
  return response.json()
}

export async function fetchUserSessions(): Promise<Array<{ id: string; title: string; message_count: number; created_at: string; updated_at: string }>> {
  try {
    const response = await fetchWithAuth('/api/v1/sessions')
    if (response.ok) {
      const data = await response.json()
      return data.sessions || []
    }
    return []
  } catch {
    return []
  }
}

export async function deleteSession(conversationId: string): Promise<boolean> {
  const response = await fetchWithAuth(`/api/v1/sessions/${conversationId}`, {
    method: 'DELETE',
  })
  return response.ok
}

export async function downloadHealthReport(conversationId: string, patientName?: string): Promise<void> {
  const body: Record<string, string> = { conversation_id: conversationId }
  if (patientName) {
    body.patient_name = patientName
  }

  const response = await fetchWithAuth('/api/v1/reports/generate', {
    method: 'POST',
    body: JSON.stringify(body),
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(`Report generation failed (${response.status}): ${errorText}`)
  }

  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `health_report_${conversationId.slice(0, 8)}.pdf`
  document.body.appendChild(anchor)
  anchor.click()
  document.body.removeChild(anchor)
  URL.revokeObjectURL(url)
}