'use client'

import React, { useState } from 'react'
import { Modal } from '../../../components/ui/Modal'
import { Button } from '../../../components/ui/Button'
import { AlertCircle, ArrowLeft, ArrowRight, CheckCircle2, Stethoscope } from 'lucide-react'

interface SymptomWizardModalProps {
  isOpen: boolean
  onClose: () => void
  onSubmit: (prompt: string) => void
}

const COMMON_SYMPTOMS = [
  'Headache', 'Fever', 'Sore throat', 'Cough', 'Fatigue',
  'Shortness of breath', 'Chest tightness', 'Stomach pain',
  'Nausea / Vomiting', 'Dizziness', 'Joint / Muscle pain', 'Skin rash'
]

const BODY_LOCATIONS = [
  'Head & Neck', 'Chest', 'Abdomen', 'Arms & Hands', 'Legs & Feet', 'Whole body / General'
]

const SEVERITY_LEVELS = [
  { label: 'Mild', desc: 'Noticeable but does not prevent daily tasks' },
  { label: 'Moderate', desc: 'Discomfort that interferes with normal activities' },
  { label: 'Severe', desc: 'Significant pain/distress requiring attention' },
  { label: 'Critical / Emergency', desc: 'Sudden, severe, or life-threatening' },
]

export const SymptomWizardModal: React.FC<SymptomWizardModalProps> = ({
  isOpen,
  onClose,
  onSubmit,
}) => {
  const [step, setStep] = useState(1)
  const [selectedSymptoms, setSelectedSymptoms] = useState<string[]>([])
  const [customSymptom, setCustomSymptom] = useState('')
  const [location, setLocation] = useState('')
  const [severity, setSeverity] = useState('Mild')
  const [duration, setDuration] = useState('1-2 days')
  const [notes, setNotes] = useState('')

  const toggleSymptom = (sym: string) => {
    setSelectedSymptoms((prev) =>
      prev.includes(sym) ? prev.filter((s) => s !== sym) : [...prev, sym]
    )
  }

  const addCustomSymptom = () => {
    if (customSymptom.trim() && !selectedSymptoms.includes(customSymptom.trim())) {
      setSelectedSymptoms((prev) => [...prev, customSymptom.trim()])
      setCustomSymptom('')
    }
  }

  const handleFinish = () => {
    const symptomsList = selectedSymptoms.length > 0 ? selectedSymptoms.join(', ') : 'General symptoms'
    const prompt = `I am experiencing ${symptomsList}. Location: ${location || 'Unspecified'}. Severity: ${severity}. Duration: ${duration}.${notes ? ` Additional notes: ${notes}` : ''}`
    onSubmit(prompt)
    onClose()
    // Reset wizard
    setStep(1)
    setSelectedSymptoms([])
    setLocation('')
    setSeverity('Mild')
    setDuration('1-2 days')
    setNotes('')
  }

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title="Guided Symptom Assessment"
      description={`Step ${step} of 4 · Structured Clinical Questionnaire`}
      maxWidth="lg"
    >
      <div className="py-2">
        {/* Step 1: Select Symptoms */}
        {step === 1 && (
          <div className="space-y-4">
            <p className="text-xs font-semibold text-[#1B4332] uppercase tracking-wider">
              1. What symptoms are you experiencing?
            </p>
            <div className="flex flex-wrap gap-2 max-h-56 overflow-y-auto p-1">
              {COMMON_SYMPTOMS.map((sym) => {
                const isSelected = selectedSymptoms.includes(sym)
                return (
                  <button
                    key={sym}
                    type="button"
                    onClick={() => toggleSymptom(sym)}
                    className={`px-3 py-1.5 rounded-full text-xs font-medium transition ${
                      isSelected
                        ? 'bg-[#1B4332] text-white shadow-xs'
                        : 'bg-[#F0F5F2] text-[#1B4332] hover:bg-[#E1EEE8]'
                    }`}
                  >
                    {sym}
                  </button>
                )
              })}
            </div>

            <div className="flex gap-2">
              <input
                type="text"
                value={customSymptom}
                placeholder="Or type a specific symptom..."
                onChange={(e) => setCustomSymptom(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && addCustomSymptom()}
                className="flex-1 rounded-xl border border-[#DEE7E1] px-3 py-2 text-xs text-[#1A1A1A] outline-none focus:border-[#1B4332]"
              />
              <Button size="sm" variant="outline" onClick={addCustomSymptom}>
                Add
              </Button>
            </div>
          </div>
        )}

        {/* Step 2: Location & Duration */}
        {step === 2 && (
          <div className="space-y-4">
            <div>
              <p className="text-xs font-semibold text-[#1B4332] uppercase tracking-wider mb-2">
                2. Where is it located?
              </p>
              <div className="grid grid-cols-2 gap-2">
                {BODY_LOCATIONS.map((loc) => (
                  <button
                    key={loc}
                    type="button"
                    onClick={() => setLocation(loc)}
                    className={`p-2.5 rounded-xl border text-left text-xs font-medium transition ${
                      location === loc
                        ? 'border-[#1B4332] bg-[#F0F5F2] text-[#1B4332] font-semibold'
                        : 'border-[#DEE7E1] bg-white text-[#4A4A4A] hover:bg-[#F9FAF9]'
                    }`}
                  >
                    {loc}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <p className="text-xs font-semibold text-[#1B4332] uppercase tracking-wider mb-2">
                How long has it been happening?
              </p>
              <select
                value={duration}
                onChange={(e) => setDuration(e.target.value)}
                className="w-full rounded-xl border border-[#DEE7E1] bg-white px-3 py-2 text-xs text-[#1A1A1A] outline-none"
              >
                <option value="Just started today">Just started today</option>
                <option value="1-2 days">1-2 days</option>
                <option value="3-7 days">3-7 days</option>
                <option value="1-2 weeks">1-2 weeks</option>
                <option value="More than a month">More than a month</option>
              </select>
            </div>
          </div>
        )}

        {/* Step 3: Severity */}
        {step === 3 && (
          <div className="space-y-3">
            <p className="text-xs font-semibold text-[#1B4332] uppercase tracking-wider">
              3. How severe is it?
            </p>
            <div className="space-y-2">
              {SEVERITY_LEVELS.map((lvl) => (
                <button
                  key={lvl.label}
                  type="button"
                  onClick={() => setSeverity(lvl.label)}
                  className={`w-full p-3 rounded-xl border text-left transition flex items-center justify-between ${
                    severity === lvl.label
                      ? 'border-[#1B4332] bg-[#F0F5F2] text-[#1B4332]'
                      : 'border-[#DEE7E1] bg-white hover:bg-[#F9FAF9]'
                  }`}
                >
                  <div>
                    <div className="text-xs font-semibold">{lvl.label}</div>
                    <div className="text-[11px] text-[#7A8F85]">{lvl.desc}</div>
                  </div>
                  {severity === lvl.label && <CheckCircle2 className="h-4 w-4 text-[#1B4332]" />}
                </button>
              ))}
            </div>
          </div>
        )}

        {/* Step 4: Review & Notes */}
        {step === 4 && (
          <div className="space-y-4">
            <p className="text-xs font-semibold text-[#1B4332] uppercase tracking-wider">
              4. Review & Additional Notes
            </p>
            <div className="p-3.5 rounded-xl bg-[#F9FAF9] border border-[#E8ECE9] text-xs space-y-1.5">
              <div><strong className="text-[#1A1A1A]">Symptoms:</strong> {selectedSymptoms.join(', ') || 'None selected'}</div>
              <div><strong className="text-[#1A1A1A]">Location:</strong> {location || 'General'}</div>
              <div><strong className="text-[#1A1A1A]">Severity:</strong> {severity}</div>
              <div><strong className="text-[#1A1A1A]">Duration:</strong> {duration}</div>
            </div>

            <div>
              <label className="block text-xs font-medium text-[#4A4A4A] mb-1">
                Any medications taken or relevant medical history? (Optional)
              </label>
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                placeholder="e.g., took paracetamol, diagnosed with asthma..."
                rows={2}
                className="w-full rounded-xl border border-[#DEE7E1] p-2.5 text-xs text-[#1A1A1A] outline-none"
              />
            </div>

            <div className="flex items-center gap-2 text-[11px] text-[#7A8F85]">
              <AlertCircle className="h-3.5 w-3.5 text-[#3D6B5E] shrink-0" />
              <span>This provides structured information for triage and is not a medical diagnosis.</span>
            </div>
          </div>
        )}

        {/* Navigation Buttons */}
        <div className="mt-6 flex items-center justify-between border-t border-[#F0F0F0] pt-4">
          {step > 1 ? (
            <Button size="sm" variant="ghost" icon={<ArrowLeft className="h-3.5 w-3.5" />} onClick={() => setStep(step - 1)}>
              Back
            </Button>
          ) : <div />}

          {step < 4 ? (
            <Button size="sm" variant="primary" icon={<ArrowRight className="h-3.5 w-3.5" />} onClick={() => setStep(step + 1)}>
              Next
            </Button>
          ) : (
            <Button size="sm" variant="primary" icon={<Stethoscope className="h-3.5 w-3.5" />} onClick={handleFinish}>
              Start Assessment
            </Button>
          )}
        </div>
      </div>
    </Modal>
  )
}
