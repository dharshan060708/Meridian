'use client'

import React, { useEffect, useMemo, useState } from 'react'
import { AlertCircle, AlertTriangle, Check, Copy, Edit2, RotateCw, Share2, ThumbsDown, ThumbsUp } from 'lucide-react'
import ReactMarkdown from 'react-markdown'

interface Message {
  id: string
  role: 'user' | 'assistant'
  content: string
  timestamp: Date
  sources?: string[]
  citations?: Array<{
    id: string
    title: string
    source: string
    excerpt: string
    url?: string
  }>
  symptom_analysis?: {
    risk_level: 'low' | 'medium' | 'high' | 'emergency'
  }
  emergency_detection?: {
    is_emergency: boolean
    urgency_message?: string
  }
}

interface MessageBubbleProps {
  message: Message
  isLatestAssistant?: boolean
  onRegenerate?: () => void
  onEditMessage?: (content: string) => void
}

const codeFenceRegex = /```([\s\S]*?)```/g

const allowedElements = [
  'p', 'br', 'strong', 'em', 'u', 's',
  'h1', 'h2', 'h3', 'h4', 'h5', 'h6',
  'ul', 'ol', 'li',
  'blockquote',
  'code', 'pre',
  'table', 'thead', 'tbody', 'tr', 'th', 'td',
  'a',
]

function isSafeUrl(href: string): boolean {
  try {
    const url = new URL(href, window.location.origin)
    return url.protocol === 'http:' || url.protocol === 'https:'
  } catch {
    return false
  }
}

const renderers = {
  a({ href, children, ...props }: any) {
    if (!isSafeUrl(href)) {
      return <span>{children}</span>
    }
    return (
      <a
        href={href}
        target="_blank"
        rel="noopener noreferrer"
        className="text-[#1B4332] underline hover:text-[#163A2B] font-semibold"
        {...props}
      >
        {children}
      </a>
    )
  },
  code({ children, inline, className, ...props }: any) {
    if (inline) {
      return (
        <code className="rounded bg-[#E8EDEA] px-1.5 py-0.5 text-xs font-mono text-[#1B4332]" {...props}>
          {children}
        </code>
      )
    }
    return <code className={className} {...props}>{children}</code>
  },
  pre({ children, ...props }: any) {
    const codeElement = React.Children.only(children as React.ReactElement)
    return (
      <pre className="mt-3 overflow-x-auto rounded-xl bg-[#1A1A1A] p-3 text-xs text-white font-mono" {...props}>
        {React.cloneElement(codeElement as React.ReactElement, {
          className: 'font-mono text-white',
        })}
      </pre>
    )
  },
  table: (props: any) => (
    <div className="my-3 overflow-x-auto">
      <table className="w-full text-xs border-collapse border border-[#DEE7E1]" {...props} />
    </div>
  ),
  th: (props: any) => <th className="border border-[#DEE7E1] bg-[#F0F5F2] px-3 py-1.5 text-left font-semibold text-[#1B4332]" {...props} />,
  td: (props: any) => <td className="border border-[#DEE7E1] px-3 py-1.5 text-[#1A1A1A]" {...props} />,
  h1: (props: any) => <h1 className="text-base font-bold mt-4 mb-2 text-[#1A1A1A]" {...props} />,
  h2: (props: any) => <h2 className="text-sm font-bold mt-3 mb-1.5 text-[#1A1A1A]" {...props} />,
  h3: (props: any) => <h3 className="text-xs font-bold mt-2 mb-1 text-[#1A1A1A]" {...props} />,
  ul: (props: any) => <ul className="list-disc list-inside my-2 space-y-1 pl-1" {...props} />,
  ol: (props: any) => <ol className="list-decimal list-inside my-2 space-y-1 pl-1" {...props} />,
  li: (props: any) => <li className="text-[13.5px] leading-relaxed" {...props} />,
  blockquote: (props: any) => (
    <blockquote className="border-l-3 border-[#1B4332] pl-3 italic text-[#4C5F57] my-2" {...props} />
  ),
  strong: (props: any) => <strong className="font-semibold text-[#1A1A1A]" {...props} />,
  p: (props: any) => <p className="leading-relaxed mb-2 last:mb-0" {...props} />,
  default: (props: any) => <span {...props} />,
}

export default function MessageBubble({
  message,
  isLatestAssistant = false,
  onRegenerate,
  onEditMessage,
}: MessageBubbleProps) {
  const isUser = message.role === 'user'
  const riskLevel = message.symptom_analysis?.risk_level
  const isEmergency = message.emergency_detection?.is_emergency || riskLevel === 'emergency'
  const [timeLabel, setTimeLabel] = useState('')
  const [copied, setCopied] = useState(false)
  const [feedback, setFeedback] = useState<'up' | 'down' | null>(null)
  const [isEditing, setIsEditing] = useState(false)
  const [editText, setEditText] = useState(message.content)
  const [expandedSources, setExpandedSources] = useState(false)

  const dateTime = useMemo(() => {
    const value = message.timestamp instanceof Date ? message.timestamp : new Date(message.timestamp)
    return isNaN(value.getTime()) ? new Date().toISOString() : value.toISOString()
  }, [message.timestamp])

  useEffect(() => {
    const value = message.timestamp instanceof Date ? message.timestamp : new Date(message.timestamp)
    if (!isNaN(value.getTime())) {
      setTimeLabel(value.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' }))
    }
  }, [message.timestamp])

  const handleCopy = () => {
    navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handleSaveEdit = () => {
    if (editText.trim() && onEditMessage) {
      onEditMessage(editText.trim())
      setIsEditing(false)
    }
  }

  return (
    <div className={`flex items-start gap-2.5 sm:gap-3 px-2 sm:px-4 md:px-6 py-1 ${isUser ? 'justify-end' : 'justify-start'}`}>
      {/* Assistant Avatar */}
      {!isUser && (
        <div className="mt-1 flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-full bg-[#E8EDEA] text-[#3D4F47] text-[11px] font-bold">
          M
        </div>
      )}

      <div className="max-w-[88%] sm:max-w-[80%] md:max-w-[75%] flex flex-col">
        {/* Prominent Emergency Alert Banner on Assistant Output */}
        {!isUser && isEmergency && (
          <div className="mb-2 p-3 rounded-2xl bg-red-50 border border-red-200 text-red-900 flex items-start gap-2.5 shadow-xs">
            <AlertTriangle className="h-4 w-4 text-red-600 shrink-0 mt-0.5" />
            <div className="text-xs">
              <span className="font-bold uppercase tracking-wider text-red-700 block">Urgent Medical Warning</span>
              <span>{message.emergency_detection?.urgency_message || 'The symptoms described may require immediate medical attention. Please seek urgent healthcare care.'}</span>
            </div>
          </div>
        )}

        {/* Bubble */}
        <div
          className={`px-3.5 py-2.5 sm:px-4 sm:py-3 text-[13.5px] sm:text-[14px] leading-[1.6] ${
            isUser
              ? 'bg-[#1B4332] text-white rounded-[18px] rounded-br-[4px]'
              : 'bg-[#F0F1F0] text-[#1A1A1A] rounded-[18px] rounded-bl-[4px]'
          }`}
        >
          {/* User in-line editing mode */}
          {isUser && isEditing ? (
            <div className="space-y-2">
              <textarea
                value={editText}
                onChange={(e) => setEditText(e.target.value)}
                rows={2}
                className="w-full rounded-lg bg-white/10 p-2 text-xs text-white outline-none border border-white/30"
              />
              <div className="flex gap-2 justify-end">
                <button
                  type="button"
                  onClick={() => setIsEditing(false)}
                  className="px-2 py-1 text-[11px] rounded bg-white/20 hover:bg-white/30 text-white"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  onClick={handleSaveEdit}
                  className="px-2.5 py-1 text-[11px] rounded bg-white text-[#1B4332] font-semibold hover:bg-white/90"
                >
                  Save & Resend
                </button>
              </div>
            </div>
          ) : (
            <div className="max-w-none break-words">
              <ReactMarkdown components={renderers} allowedElements={allowedElements}>
                {message.content}
              </ReactMarkdown>
            </div>
          )}

          {/* Citations / Sources Accordion */}
          {!!message.citations?.length && !isUser && (
            <div className="mt-3 rounded-xl border border-[#E2E8E4] bg-white/90 p-2.5 text-xs">
              <button
                type="button"
                onClick={() => setExpandedSources(!expandedSources)}
                className="flex items-center justify-between w-full font-semibold uppercase tracking-wide text-[#7A8F85] text-[10.5px]"
              >
                <span>Medical Sources ({message.citations.length})</span>
                <span>{expandedSources ? 'Collapse' : 'Expand'}</span>
              </button>

              {expandedSources && (
                <div className="mt-2 space-y-2 pt-2 border-t border-[#F0F0F0]">
                  {message.citations.map((cite, idx) => (
                    <div key={idx} className="p-2 rounded-lg bg-[#F9FAF9] border border-[#E8ECE9]">
                      <div className="font-semibold text-[#1B4332]">{cite.title}</div>
                      <div className="text-[11px] text-[#7A8F85] mt-0.5 italic">&ldquo;{cite.excerpt}&rdquo;</div>
                      {cite.url && (
                        <a href={cite.url} target="_blank" rel="noopener noreferrer" className="text-[10.5px] text-[#3D6B5E] underline mt-1 inline-block">
                          View source reference
                        </a>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Timestamp & Action Toolbar */}
        <div className={`mt-1.5 flex items-center gap-2 text-[11px] text-[#9B9B9B] ${isUser ? 'justify-end' : 'justify-start'}`}>
          <time dateTime={dateTime} suppressHydrationWarning>
            {timeLabel}
          </time>

          {/* Assistant Action Buttons */}
          {!isUser && (
            <div className="flex items-center gap-1 opacity-75 hover:opacity-100 transition">
              <button
                type="button"
                onClick={handleCopy}
                className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 hover:bg-[#F0F1F0] text-[#7A8F85]"
                aria-label="Copy message"
                title="Copy text"
              >
                {copied ? <Check className="h-3 w-3 text-green-600" /> : <Copy className="h-3 w-3" />}
              </button>

              {isLatestAssistant && onRegenerate && (
                <button
                  type="button"
                  onClick={onRegenerate}
                  className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 hover:bg-[#F0F1F0] text-[#7A8F85]"
                  aria-label="Regenerate response"
                  title="Regenerate"
                >
                  <RotateCw className="h-3 w-3" />
                </button>
              )}

              <button
                type="button"
                onClick={() => setFeedback(feedback === 'up' ? null : 'up')}
                className={`rounded-md p-1 hover:bg-[#F0F1F0] ${feedback === 'up' ? 'text-green-600 font-bold' : 'text-[#7A8F85]'}`}
                aria-label="Good response"
                title="Helpful"
              >
                <ThumbsUp className="h-3 w-3" />
              </button>

              <button
                type="button"
                onClick={() => setFeedback(feedback === 'down' ? null : 'down')}
                className={`rounded-md p-1 hover:bg-[#F0F1F0] ${feedback === 'down' ? 'text-amber-600 font-bold' : 'text-[#7A8F85]'}`}
                aria-label="Bad response"
                title="Not helpful"
              >
                <ThumbsDown className="h-3 w-3" />
              </button>
            </div>
          )}

          {/* User Edit Action Button */}
          {isUser && onEditMessage && !isEditing && (
            <button
              type="button"
              onClick={() => setIsEditing(true)}
              className="inline-flex items-center gap-1 rounded-md px-1.5 py-0.5 hover:bg-[#F0F1F0] text-[#7A8F85]"
              aria-label="Edit message"
              title="Edit and resend"
            >
              <Edit2 className="h-3 w-3" />
            </button>
          )}
        </div>
      </div>

      {/* User Avatar */}
      {isUser && (
        <div className="mt-1 flex h-7 w-7 flex-shrink-0 items-center justify-center rounded-full bg-[#1B4332] text-white text-[10px] font-bold">
          AN
        </div>
      )}
    </div>
  )
}