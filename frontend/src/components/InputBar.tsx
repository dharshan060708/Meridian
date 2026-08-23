'use client'

import { useEffect, useRef, useState } from 'react'
import { Clock, Mic, Pill, PlusCircle, Send, Stethoscope } from 'lucide-react'

interface InputBarProps {
  onSend: (value: string) => void
  disabled?: boolean
}

const QUICK_SUGGESTIONS = [
  { label: 'Check symptoms', icon: Stethoscope, prompt: 'I would like to check my current symptoms.' },
  { label: 'Medication advice', icon: Pill, prompt: 'What over-the-counter medication would help with my symptoms?' },
  { label: 'When to see a doctor', icon: Clock, prompt: 'When should I see a doctor for these symptoms?' },
]

export default function InputBar({ onSend, disabled = false }: InputBarProps) {
  const [value, setValue] = useState('')
  const [isListening, setIsListening] = useState(false)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    const textarea = textareaRef.current
    if (!textarea) {
      return
    }
    textarea.style.height = 'auto'
    textarea.style.height = `${Math.min(textarea.scrollHeight, 140)}px`
  }, [value])

  const submit = () => {
    if (!value.trim() || disabled) {
      return
    }
    onSend(value.trim())
    setValue('')
  }

  const handleMic = () => {
    if (disabled) {
      return
    }

    const SpeechRecognition =
      typeof window !== 'undefined' &&
      ((window as any).SpeechRecognition || (window as any).webkitSpeechRecognition)

    if (!SpeechRecognition) {
      window.alert('Speech recognition is not supported in this browser.')
      return
    }

    const recognition = new SpeechRecognition()
    recognition.lang = 'en-US'
    recognition.interimResults = false
    recognition.maxAlternatives = 1

    recognition.onstart = () => setIsListening(true)
    recognition.onend = () => setIsListening(false)
    recognition.onerror = () => setIsListening(false)
    recognition.onresult = (event: any) => {
      const transcript = event?.results?.[0]?.[0]?.transcript ?? ''
      setValue((prev) => `${prev} ${transcript}`.trim())
    }

    recognition.start()
  }

  return (
    <div className="sticky bottom-0 z-20 bg-gradient-to-t from-white via-white/95 to-transparent px-3 sm:px-6 pt-2 pb-[max(env(safe-area-inset-bottom),0.75rem)]">
      {/* Quick Action Suggestion Chips for Mobile & Desktop */}
      <div className="mx-auto flex w-full max-w-3xl items-center gap-1.5 overflow-x-auto no-scrollbar pb-2 px-1">
        {QUICK_SUGGESTIONS.map((chip, idx) => {
          const Icon = chip.icon
          return (
            <button
              key={idx}
              type="button"
              onClick={() => onSend(chip.prompt)}
              disabled={disabled}
              className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border border-[#E2E2E2] bg-white px-3 py-1 text-[11.5px] sm:text-[12px] font-medium text-[#4A4A4A] shadow-2xs hover:border-[#1B4332] hover:bg-[#F0F5F2] hover:text-[#1B4332] transition active:scale-95 disabled:opacity-50"
            >
              <Icon className="h-3 w-3 text-[#3D6B5E]" />
              <span>{chip.label}</span>
            </button>
          )
        })}
      </div>

      {/* Input Composer Capsule */}
      <div className="mx-auto flex w-full max-w-3xl items-end gap-1.5 sm:gap-2.5 rounded-[22px] sm:rounded-full border border-[#E2E2E2] bg-[#F7F7F7] p-1.5 pl-3 sm:pl-4 shadow-sm focus-within:border-[#1B4332]/40 transition-colors">
        <textarea
          ref={textareaRef}
          value={value}
          disabled={disabled}
          rows={1}
          placeholder="Describe your symptoms or ask a health question..."
          onChange={(event) => setValue(event.target.value)}
          onKeyDown={(event) => {
            if (event.key === 'Enter' && !event.shiftKey) {
              event.preventDefault()
              submit()
            }
          }}
          className="max-h-[90px] min-h-[40px] flex-1 resize-none bg-transparent py-2 text-[13.5px] sm:text-[14px] text-[#1A1A1A] outline-none placeholder:text-[#B0B0B0] disabled:opacity-50"
        />

        {/* Voice Input Button */}
        <button
          type="button"
          onClick={handleMic}
          disabled={disabled}
          className={[
            'flex h-9 w-9 items-center justify-center rounded-full text-[#9B9B9B] hover:bg-[#E8E8E8] transition flex-shrink-0',
            isListening ? 'bg-red-100 text-red-600 animate-pulse' : '',
          ].join(' ')}
          aria-label="Use microphone"
        >
          <Mic className="h-4 w-4 sm:h-5 sm:w-5" />
        </button>

        {/* Send Button */}
        <button
          type="button"
          onClick={submit}
          disabled={disabled || !value.trim()}
          className="flex h-9 w-9 sm:h-10 sm:w-10 items-center justify-center rounded-full bg-[#1B4332] text-white hover:bg-[#163A2B] transition flex-shrink-0 shadow-sm active:scale-95 disabled:cursor-not-allowed disabled:opacity-40"
          aria-label="Send message"
        >
          <Send className="h-4 w-4 sm:h-4.5 sm:w-4.5" />
        </button>
      </div>

      <p className="mx-auto mt-1.5 hidden w-full max-w-4xl px-2 text-center text-[10.5px] text-[#B0B0B0] sm:block">
        Meridian supports care decisions but doesn&apos;t replace your clinician.
      </p>
    </div>
  )
}