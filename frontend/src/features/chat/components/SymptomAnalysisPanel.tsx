import { AlertCircle, AlertTriangle } from 'lucide-react'
import type { DoctorRecommendation, SymptomAnalysis, TriageResult, Disclaimer, EmergencyDetectionResult } from '../types/chat'

interface SymptomAnalysisPanelProps {
  analysis?: SymptomAnalysis
  triageResult?: TriageResult
  disclaimer?: Disclaimer
  emergencyDetection?: EmergencyDetectionResult
  specialist?: string
  doctorRecommendation?: DoctorRecommendation
}

function getMeterWidth(level?: string): number {
  if (!level) return 15
  const lower = level.toLowerCase()
  if (lower === 'emergency' || lower === 'high' || lower === 'critical') return 90
  if (lower === 'medium' || lower === 'moderate' || lower === 'same_day' || lower === 'urgent') return 55
  return 25
}

function getUrgencyColor(level?: string): { text: string; bg: string; bar: string } {
  const lower = (level || '').toLowerCase()
  if (lower === 'emergency' || lower === 'critical') {
    return { text: 'text-red-700', bg: 'bg-red-50', bar: 'bg-red-600' }
  }
  if (lower === 'high') {
    return { text: 'text-orange-700', bg: 'bg-orange-50', bar: 'bg-orange-500' }
  }
  if (lower === 'medium' || lower === 'moderate' || lower === 'urgent') {
    return { text: 'text-[#1B4332]', bg: 'bg-[#E8EDEA]', bar: 'bg-[#1B4332]' }
  }
  return { text: 'text-[#3D6B5E]', bg: 'bg-[#F0F5F2]', bar: 'bg-[#3E9A6E]' }
}

export default function SymptomAnalysisPanel({ 
  analysis, 
  triageResult, 
  disclaimer, 
  emergencyDetection,
  specialist, 
  doctorRecommendation 
}: SymptomAnalysisPanelProps) {
  const showEmergencyBanner = emergencyDetection?.is_emergency || triageResult?.risk_level === 'emergency'
  const showHighRiskBanner = triageResult?.risk_level === 'high' || analysis?.risk_level === 'high'

  if (!analysis && !triageResult && !showEmergencyBanner) {
    return null
  }

  const activeLevel = triageResult?.risk_level || analysis?.risk_level || 'low'
  const urgencyStyle = getUrgencyColor(activeLevel)

  return (
    <aside className="bg-white p-4 overflow-y-auto flex flex-col gap-4 w-72 shrink-0 border-l border-[#EBEBEB] h-full text-[#1A1A1A]">
      {/* Prominent Emergency Alert Banner */}
      {showEmergencyBanner && (
        <div className="p-3.5 rounded-2xl bg-red-50 border border-red-200">
          <div className="flex items-start gap-2.5">
            <AlertTriangle className="h-4 w-4 shrink-0 text-red-600 mt-0.5" />
            <div className="flex-1">
              <p className="font-semibold text-xs tracking-wider uppercase text-red-700">Emergency Detected</p>
              <p className="mt-1 text-[12px] leading-relaxed text-red-800">
                {emergencyDetection?.urgency_message || triageResult?.recommended_actions[0] || 'Please seek immediate professional medical care.'}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Prominent High Risk Alert Banner */}
      {showHighRiskBanner && !showEmergencyBanner && (
        <div className="p-3.5 rounded-2xl bg-amber-50 border border-amber-200">
          <div className="flex items-start gap-2.5">
            <AlertCircle className="h-4 w-4 shrink-0 text-amber-700 mt-0.5" />
            <div className="flex-1">
              <p className="font-semibold text-xs tracking-wider uppercase text-amber-800">High Risk Warning</p>
              <p className="mt-1 text-[12px] leading-relaxed text-amber-900">
                {triageResult?.recommended_actions[0] || analysis?.urgency_recommendation || 'Prompt medical evaluation is recommended.'}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Session Summary Card */}
      <div>
        <div className="text-[10px] font-semibold tracking-[0.1em] uppercase text-[#9B9B9B] mb-2 px-1">Session summary</div>
        <div className="bg-[#F9FAF9] border border-[#E8ECE9] rounded-2xl p-4 shadow-sm">
          <div className="text-[12.5px] font-semibold text-[#1A1A1A] mb-2.5">Logged symptoms</div>
          <div className="flex flex-wrap gap-1.5 mb-4">
            {analysis?.symptoms.map((symptom, idx) => (
              <span key={idx} className="text-[11.5px] font-medium px-3 py-1 rounded-full bg-[#E8EDEA] text-[#1B4332]">
                {symptom}
              </span>
            ))}
            {(!analysis || !analysis.symptoms.length) && (
              <span className="text-[11.5px] text-[#9B9B9B] font-medium">None logged yet</span>
            )}
          </div>

          <div className="mt-3.5">
            <div className="flex justify-between items-baseline mb-1.5">
              <span className="text-[12px] text-[#4A4A4A] font-medium">Urgency level</span>
              <span className={`text-[11px] font-bold uppercase tracking-wide ${urgencyStyle.text}`}>
                {activeLevel}
              </span>
            </div>
            <div className="h-1.5 rounded-full bg-[#E2E8E4] relative overflow-hidden">
              <div 
                className={`absolute left-0 top-0 bottom-0 rounded-full ${urgencyStyle.bar} transition-all duration-500`} 
                style={{ width: `${getMeterWidth(activeLevel)}%` }}
              />
            </div>
            <div className="flex justify-between text-[10px] text-[#9B9B9B] mt-1 font-medium">
              <span>Low</span>
              <span>Moderate</span>
              <span>Urgent</span>
            </div>
          </div>
        </div>
      </div>

      {/* Suggested Next Step Card */}
      <div>
        <div className="text-[10px] font-semibold tracking-[0.1em] uppercase text-[#9B9B9B] mb-2 px-1">Suggested next step</div>
        <div className="bg-[#F9FAF9] border border-[#E8ECE9] rounded-2xl p-4 shadow-sm">
          <div className="text-[10px] font-bold tracking-[0.09em] uppercase text-[#3D6B5E] mb-2">Recommended</div>
          <div className="text-[13px] leading-relaxed mb-4 text-[#1A1A1A]">
            {triageResult?.recommended_actions[0] || 
             doctorRecommendation?.reasoning || 
             analysis?.urgency_recommendation || 
             'Rest and monitor symptoms.'}
          </div>
          {(doctorRecommendation?.specialist || specialist) && (
            <button className="w-full bg-[#1B4332] text-white hover:bg-[#163A2B] border-0 py-2.5 px-3 rounded-xl text-[12.5px] font-semibold cursor-pointer flex items-center justify-center gap-1.5 transition shadow-sm active:scale-[0.98]">
              <svg className="w-3.5 h-3.5" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M5 12h14M12 5l7 7-7 7"/>
              </svg>
              Book {doctorRecommendation?.specialist || specialist} visit
            </button>
          )}
        </div>
      </div>

      {/* Clinical Disclaimer footer */}
      <div className="text-[11px] text-[#9B9B9B] leading-relaxed mt-auto pt-4 flex gap-2 border-t border-[#EBEBEB]">
        <AlertCircle className="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#9B9B9B]" />
        <span>{disclaimer?.short_text || 'Guidance is informational and reviewed against clinical protocols, not a diagnosis.'}</span>
      </div>
    </aside>
  )
}