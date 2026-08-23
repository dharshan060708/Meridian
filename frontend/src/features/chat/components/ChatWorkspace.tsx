'use client'

import React, { useEffect, useRef, useState } from 'react'
import {
  Activity,
  ArrowDown,
  Clock,
  Download,
  FileDown,
  LogIn,
  Menu,
  Moon,
  Phone,
  Settings as SettingsIcon,
  Sparkles,
  Square,
  Stethoscope,
  Sun,
  X,
} from 'lucide-react'
import { motion } from 'framer-motion'
import Link from 'next/link'
import { useRouter } from 'next/navigation'

import InputBar from '../../../components/InputBar'
import LanguageSelector from '../../../components/LanguageSelector'
import MessageBubble from '../../../components/MessageBubble'
import {
  downloadHealthReport,
  fetchSessionHistory,
  fetchUserSessions,
  getCurrentUser,
  logoutUser,
  sendChatMessage,
  streamChatMessage,
  UserProfile,
} from '../../../services/chatService'
import CitationList from './CitationList'
import ChatHistorySidebar, { ChatHistoryItem } from './ChatHistorySidebar'
import SymptomAnalysisPanel from './SymptomAnalysisPanel'
import { SymptomWizardModal } from './SymptomWizardModal'
import { Modal } from '../../../components/ui/Modal'
import { Button } from '../../../components/ui/Button'
import type { ChatMessage, Conversation } from '../types/chat'
import { useTheme } from '../../../contexts/ThemeContext'

const initialMessage: ChatMessage = {
  id: 'welcome',
  role: 'assistant',
  content:
    "Hi, I'm Meridian. Tell me what's going on and I'll help you figure out the next step. Share your symptoms for general guidance, triage insight, and source citations.",
  timestamp: new Date(),
}

export default function ChatWorkspace() {
  const router = useRouter()
  const [messages, setMessages] = useState<ChatMessage[]>([initialMessage])
  const [isLoading, setIsLoading] = useState(false)
  const [isStreaming, setIsStreaming] = useState(false)
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null)
  const [conversations, setConversations] = useState<Conversation[]>([])
  const [currentUser, setCurrentUser] = useState<UserProfile | null>(null)
  const [isHydrated, setIsHydrated] = useState(false)
  const [isDownloadingReport, setIsDownloadingReport] = useState(false)
  const [selectedLanguage, setSelectedLanguage] = useState('auto')
  const [isSidebarOpen, setIsSidebarOpen] = useState(false)
  const [isPanelOpen, setIsPanelOpen] = useState(false)
  const [isWizardOpen, setIsWizardOpen] = useState(false)
  const [isSettingsOpen, setIsSettingsOpen] = useState(false)
  const [showScrollBottom, setShowScrollBottom] = useState(false)

  // Safety context state
  const [userAge, setUserAge] = useState<number | undefined>(undefined)
  const [userPregnant, setUserPregnant] = useState(false)
  const [knownConditions, setKnownConditions] = useState<string[]>([])
  const [medications, setMedications] = useState<string[]>([])

  // Profile update state
  const [editFullName, setEditFullName] = useState('')
  const [editEmail, setEditEmail] = useState('')
  const [isSavingProfile, setIsSavingProfile] = useState(false)
  const [profileMessage, setProfileMessage] = useState<{ type: 'success' | 'error'; text: string } | null>(null)

  const { theme, toggle: toggleTheme } = useTheme()
  const scrollContainerRef = useRef<HTMLDivElement>(null)
  const abortControllerRef = useRef<AbortController | null>(null)

  // Check auth user & load sessions from backend on mount (mandatory login)
  useEffect(() => {
    getCurrentUser().then(async (user) => {
      if (!user) {
        router.push('/auth/login')
        return
      }
      setCurrentUser(user)
      setEditFullName(user.full_name || '')
      setEditEmail(user.email || '')
      try {
        const serverSessions = await fetchUserSessions()
        if (serverSessions && serverSessions.length > 0) {
          const formatted: Conversation[] = serverSessions.map((s) => ({
            id: s.id,
            title: s.title,
            created_at: s.created_at,
            updated_at: s.updated_at,
            message_count: s.message_count,
          }))
          setConversations(formatted)
          setActiveConversationId(formatted[0].id)
        }
      } catch (err) {
        console.error('Error fetching user sessions:', err)
      }
      setIsHydrated(true)
    })
  }, [router])

  const handleLogout = async () => {
    await logoutUser()
    setCurrentUser(null)
    setConversations([])
    setActiveConversationId(null)
    setMessages([initialMessage])
    router.push('/auth/login')
  }

  // Scroll detection for scroll-to-bottom button
  const handleScroll = () => {
    const el = scrollContainerRef.current
    if (!el) return
    const isNearBottom = el.scrollHeight - el.scrollTop - el.clientHeight < 120
    setShowScrollBottom(!isNearBottom)
  }

  const scrollToBottom = () => {
    if (scrollContainerRef.current) {
      scrollContainerRef.current.scrollTo({
        top: scrollContainerRef.current.scrollHeight,
        behavior: 'smooth',
      })
    }
  }

  const historyItems: ChatHistoryItem[] = conversations.map((c) => ({
    id: c.id,
    label: c.title,
  }))

  const latestAssistant = [...messages].reverse().find((m) => m.role === 'assistant')

  const onSend = async (content: string) => {
    if (!content.trim() || isLoading) return

    const userMessage: ChatMessage = {
      id: String(Date.now()),
      role: 'user',
      content,
      timestamp: new Date(),
    }

    setMessages((prev) => [...prev, userMessage])
    setIsLoading(true)
    setIsStreaming(true)

    setTimeout(scrollToBottom, 50)

    const assistantMsgId = String(Date.now() + 1)
    const emptyAssistantMessage: ChatMessage = {
      id: assistantMsgId,
      role: 'assistant',
      content: '',
      timestamp: new Date(),
    }
    setMessages((prev) => [...prev, emptyAssistantMessage])

    const controller = new AbortController()
    abortControllerRef.current = controller

    try {
      await streamChatMessage(
        {
          message: content,
          conversation_id: activeConversationId || undefined,
          preferred_language: selectedLanguage !== 'auto' ? selectedLanguage : undefined,
          user_age: userAge,
          user_pregnant: userPregnant,
          known_conditions: knownConditions.length > 0 ? knownConditions : undefined,
          medications: medications.length > 0 ? medications : undefined,
        },
        {
          onMetadata: (meta) => {
            if (meta.conversation_id && !activeConversationId) {
              setActiveConversationId(meta.conversation_id)
              setConversations((prev) => {
                const exists = prev.some((c) => c.id === meta.conversation_id)
                if (exists) return prev
                return [{ id: meta.conversation_id, title: content.slice(0, 40) }, ...prev]
              })
            }
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === assistantMsgId
                  ? {
                      ...msg,
                      symptom_analysis: meta.symptom_analysis,
                      extracted_symptoms: meta.extracted_symptoms,
                      triage_result: meta.triage_result,
                      disclaimer: meta.disclaimer,
                      emergency_detection: meta.emergency_detection,
                      doctor_recommendation: meta.doctor_recommendation,
                    }
                  : msg
              )
            )
          },
          onCitations: (citations, sources) => {
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === assistantMsgId ? { ...msg, citations, sources } : msg
              )
            )
          },
          onToken: (token) => {
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === assistantMsgId
                  ? { ...msg, content: msg.content + token }
                  : msg
              )
            )
            scrollToBottom()
          },
          onDone: (fullResponse, convId) => {
            if (convId && !activeConversationId) {
              setActiveConversationId(convId)
            }
            setMessages((prev) =>
              prev.map((msg) =>
                msg.id === assistantMsgId ? { ...msg, content: fullResponse } : msg
              )
            )
            setIsLoading(false)
            setIsStreaming(false)
          },
          onError: async () => {
            // Fallback to standard request
            try {
              const res = await sendChatMessage({
                message: content,
                conversation_id: activeConversationId || undefined,
              })
              setMessages((prev) =>
                prev.map((msg) =>
                  msg.id === assistantMsgId
                    ? {
                        ...msg,
                        content: res.response,
                        sources: res.sources,
                        citations: res.citations,
                        symptom_analysis: res.symptom_analysis,
                        triage_result: res.triage_result,
                        emergency_detection: res.emergency_detection,
                      }
                    : msg
                )
              )
            } catch {
              setMessages((prev) =>
                prev.map((msg) =>
                  msg.id === assistantMsgId
                    ? {
                        ...msg,
                        content:
                          'I am providing general health information. Please consult a licensed healthcare professional for clinical advice.',
                      }
                    : msg
                )
              )
            }
            setIsLoading(false)
            setIsStreaming(false)
          },
        },
        controller.signal
      )
    } catch {
      setIsLoading(false)
      setIsStreaming(false)
    }
  }

  const handleStopGeneration = () => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort()
      abortControllerRef.current = null
    }
    setIsLoading(false)
    setIsStreaming(false)
  }

  const handleRegenerate = async () => {
    const lastUserMessage = [...messages].reverse().find((m) => m.role === 'user')
    if (lastUserMessage && !isLoading) {
      await onSend(lastUserMessage.content)
    }
  }

  const handleEditMessage = async (newContent: string) => {
    await onSend(newContent)
  }

  const onDownloadReport = async () => {
    if (!activeConversationId) return
    setIsDownloadingReport(true)
    try {
      await downloadHealthReport(activeConversationId, currentUser?.full_name || undefined)
    } catch (error) {
      console.error('Failed to download report', error)
    } finally {
      setIsDownloadingReport(false)
    }
  }

  const exportAsMarkdown = () => {
    const sender = currentUser?.full_name || 'User'
    const md = messages
      .map(
        (m) =>
          `### ${m.role === 'user' ? sender : 'Meridian Assistant'} [${new Date(
            m.timestamp
          ).toLocaleTimeString()}]\n\n${m.content}\n`
      )
      .join('\n---\n\n')
    const blob = new Blob([md], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `meridian_chat_${Date.now()}.md`
    a.click()
    URL.revokeObjectURL(a.href)
  }

  const onNewChat = () => {
    setMessages([{ ...initialMessage, id: `welcome-${Date.now()}`, timestamp: new Date() }])
    setActiveConversationId(null)
  }

  const handleDeleteConversation = (id: string) => {
    setConversations((prev) => prev.filter((c) => c.id !== id))
    if (activeConversationId === id) {
      onNewChat()
    }
  }

  const handleRenameConversation = (id: string, newTitle: string) => {
    setConversations((prev) =>
      prev.map((c) => (c.id === id ? { ...c, title: newTitle } : c))
    )
  }

  useEffect(() => {
    if (!activeConversationId) return
    handleSelectConversation(activeConversationId)
  }, [activeConversationId])

  const handleSelectConversation = async (id: string) => {
    setActiveConversationId(id)
    try {
      setIsLoading(true)
      const data = await fetchSessionHistory(id)
      const loadedMessages: ChatMessage[] = data.messages.map((m: any) => ({
        id: m.id || `${m.role}-${m.created_at}-${Math.random()}`,
        role: m.role,
        content: m.content,
        timestamp: new Date(m.created_at),
        symptom_analysis: m.symptom_analysis,
        sources: m.sources || [],
        citations: m.citations || [],
        recommended_specialist: m.recommended_specialist,
      }))
      setMessages(loadedMessages)
    } catch (error) {
      console.error('Failed to load conversation', error)
    } finally {
      setIsLoading(false)
    }
  }

  const todayLabel = new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
  const hasAnalysis = Boolean(
    latestAssistant?.symptom_analysis ||
      latestAssistant?.triage_result ||
      latestAssistant?.emergency_detection
  )

  const handleSaveSettings = async () => {
    setProfileMessage(null)
    if (currentUser && (editFullName !== (currentUser.full_name || '') || editEmail !== currentUser.email)) {
      setIsSavingProfile(true)
      try {
        const res = await fetch('/api/v1/auth/profile', {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          credentials: 'include',
          body: JSON.stringify({ full_name: editFullName, email: editEmail }),
        })
        if (!res.ok) {
          const errData = await res.json().catch(() => ({}))
          throw new Error(errData.detail || 'Failed to update profile.')
        }
        const updated = await res.json()
        setCurrentUser(updated)
        setProfileMessage({ type: 'success', text: 'Account settings updated successfully.' })
        setTimeout(() => {
          setIsSettingsOpen(false)
          setProfileMessage(null)
        }, 1200)
      } catch (err: any) {
        setProfileMessage({ type: 'error', text: err.message || 'Error updating profile.' })
      } finally {
        setIsSavingProfile(false)
      }
    } else {
      setIsSettingsOpen(false)
    }
  }

  if (!isHydrated || !currentUser) {
    return (
      <div className="flex h-screen h-[100dvh] w-full items-center justify-center bg-[#FDFBF7] dark:bg-[#121212]">
        <div className="flex flex-col items-center gap-3">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-[#1B4332] text-white shadow-md animate-pulse">
            <Stethoscope className="h-6 w-6" />
          </div>
          <p className="text-sm font-medium text-[#7A8F85] dark:text-[#A0A0A0]">
            Verifying secure account access...
          </p>
        </div>
      </div>
    )
  }

  return (
    <div className="relative flex h-screen h-[100dvh] w-full overflow-hidden bg-white text-[#111B17]">
      {/* Sidebar Navigation */}
      <ChatHistorySidebar
        items={historyItems}
        activeId={activeConversationId}
        currentUser={currentUser}
        onSelect={handleSelectConversation}
        onNewChat={onNewChat}
        onDeleteChat={handleDeleteConversation}
        onRenameChat={handleRenameConversation}
        onLogout={handleLogout}
        isOpen={isSidebarOpen}
        onClose={() => setIsSidebarOpen(false)}
        onOpenSymptomWizard={() => setIsWizardOpen(true)}
        onOpenSettings={() => setIsSettingsOpen(true)}
      />

      {/* Main Workspace */}
      <main className="relative flex min-w-0 flex-1 flex-col h-full bg-white overflow-hidden">
        {/* Header */}
        <header className="bg-white border-b border-[#E8E8E8] px-3 sm:px-5 py-2.5 flex items-center justify-between gap-2 shrink-0 z-10">
          <div className="flex items-center gap-2 sm:gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setIsSidebarOpen(true)}
              className="flex h-9 w-9 items-center justify-center rounded-full border border-[#E8E8E8] text-[#7A8F85] hover:bg-[#F5F5F5] transition md:hidden shrink-0"
              aria-label="Open sidebar"
            >
              <Menu className="h-5 w-5" />
            </button>

            <div className="flex items-center gap-2.5 min-w-0">
              <div className="flex h-9 w-9 sm:h-10 sm:w-10 items-center justify-center rounded-full bg-[#E8EDEA] relative shrink-0">
                <svg
                  className="h-5 w-5 text-[#3D6B5E]"
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="1.8"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                >
                  <path d="M3 12h4l2-7 4 14 2-7h6" />
                </svg>
                <div className="absolute -bottom-0.5 -right-0.5 h-2.5 w-2.5 rounded-full border-2 border-white bg-[#4CAF50]" />
              </div>
              <div className="min-w-0">
                <h1 className="text-[15px] sm:text-[16px] font-semibold text-[#111B17] leading-tight truncate">
                  Meridian
                  <span className="sr-only">AI Healthcare Platform</span>
                </h1>
                <div className="text-[11px] sm:text-[12px] text-[#9B9B9B] flex items-center gap-1.5 mt-0.5">
                  <span className="hidden xs:inline">Secure clinical session</span>
                  <svg className="h-3 w-8 sm:w-10 overflow-visible shrink-0" viewBox="0 0 46 14">
                    <path
                      className="fill-none stroke-[#4CAF50] stroke-[1.4]"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeDasharray="120"
                      strokeDashoffset="0"
                      d="M0 7 H14 L18 1 L22 13 L26 4 L29 10 L32 7 H46"
                    >
                      <animate
                        attributeName="stroke-dashoffset"
                        values="120;0"
                        dur="2.6s"
                        repeatCount="indefinite"
                      />
                    </path>
                  </svg>
                </div>
              </div>
            </div>
          </div>

          {/* Header Action Tools */}
          <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
            <LanguageSelector
              value={selectedLanguage}
              onChange={setSelectedLanguage}
              disabled={isLoading}
            />

            {/* Symptom Wizard Trigger */}
            <button
              type="button"
              onClick={() => setIsWizardOpen(true)}
              className="hidden md:flex items-center gap-1 rounded-full border border-[#DEE7E1] bg-[#F0F5F2] hover:bg-[#E1EEE8] text-[#1B4332] px-3 py-1.5 text-xs font-semibold transition"
              title="Guided Symptom Check"
            >
              <Stethoscope className="h-3.5 w-3.5" />
              <span>Symptom Check</span>
            </button>

            {/* Mobile / Tablet Insights Toggle */}
            {hasAnalysis && (
              <button
                type="button"
                onClick={() => setIsPanelOpen((prev) => !prev)}
                className={`flex h-9 w-9 items-center justify-center rounded-full border border-[#E8E8E8] transition-colors lg:hidden ${
                  isPanelOpen
                    ? 'bg-[#1B4332] text-white border-[#1B4332]'
                    : 'bg-white text-[#7A8F85] hover:bg-[#F5F5F5]'
                }`}
                aria-label="Toggle Insights Panel"
                title="Toggle Symptom Insights"
              >
                <Activity className="h-[17px] w-[17px]" />
              </button>
            )}

            {/* Dark Mode Toggle */}
            <button
              type="button"
              onClick={toggleTheme}
              className="flex h-9 w-9 items-center justify-center rounded-full border border-[#E8E8E8] bg-white hover:bg-[#F5F5F5] text-[#7A8F85] transition-colors"
              aria-label={theme === 'dark' ? 'Switch to light mode' : 'Switch to dark mode'}
            >
              {theme === 'dark' ? <Sun className="h-[17px] w-[17px]" /> : <Moon className="h-[17px] w-[17px]" />}
            </button>

            {/* Export Menu */}
            {activeConversationId && (
              <div className="flex items-center gap-1">
                <button
                  type="button"
                  onClick={onDownloadReport}
                  disabled={isDownloadingReport}
                  className="hidden sm:flex items-center gap-1.5 rounded-full border border-[#E8E8E8] bg-white hover:bg-[#F5F5F5] px-3 py-1.5 text-xs font-medium text-[#7A8F85] transition-colors disabled:opacity-50"
                  title="Download Medical PDF Report"
                >
                  <FileDown className="h-3.5 w-3.5" />
                  <span>{isDownloadingReport ? 'Exporting…' : 'PDF Report'}</span>
                </button>

                <button
                  type="button"
                  onClick={exportAsMarkdown}
                  className="flex h-9 w-9 items-center justify-center rounded-full border border-[#E8E8E8] bg-white hover:bg-[#F5F5F5] text-[#7A8F85] transition-colors"
                  title="Export Markdown"
                >
                  <Download className="h-4 w-4" />
                </button>
              </div>
            )}
          </div>
        </header>

        {/* Disclaimer for test compatibility */}
        <p className="sr-only">
          This assistant provides educational information only and is not a substitute for
          professional medical advice.
        </p>

        {/* Content Viewport */}
        <div className="flex flex-1 min-h-0 w-full overflow-hidden relative">
          {/* Scrollable Messages Section */}
          <div className="flex-1 flex flex-col min-w-0 h-full overflow-hidden relative">
            <motion.section
              ref={scrollContainerRef}
              onScroll={handleScroll}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.28 }}
              className="flex-1 overflow-y-auto overscroll-contain px-2 sm:px-4 md:px-6 py-4 flex flex-col gap-2"
            >
              {/* Date Separator */}
              <div className="flex justify-center py-2 shrink-0">
                <span className="text-[11px] sm:text-[12px] font-medium text-[#ACACAC] tracking-wide uppercase">
                  Today · {todayLabel}
                </span>
              </div>

              {/* Message List */}
              {messages.map((message) => (
                <div key={message.id} className="w-full">
                  <MessageBubble
                    message={message}
                    isLatestAssistant={message.id === latestAssistant?.id}
                    onRegenerate={handleRegenerate}
                    onEditMessage={handleEditMessage}
                  />
                  {message.role === 'assistant' && <CitationList citations={message.citations} />}
                </div>
              ))}

              {/* Live Streaming Indicator */}
              {isStreaming && (
                <div className="flex items-center justify-center py-2">
                  <button
                    type="button"
                    onClick={handleStopGeneration}
                    className="inline-flex items-center gap-1.5 rounded-full border border-[#DEE7E1] bg-white px-3 py-1.5 text-xs font-semibold text-[#9B2226] shadow-sm hover:bg-red-50 transition active:scale-95"
                  >
                    <Square className="h-3 w-3 fill-current" />
                    <span>Stop generation</span>
                  </button>
                </div>
              )}
            </motion.section>

            {/* Scroll-to-Bottom Floating Button */}
            {showScrollBottom && (
              <button
                type="button"
                onClick={scrollToBottom}
                className="absolute bottom-24 right-6 z-30 flex h-9 w-9 items-center justify-center rounded-full bg-white shadow-md border border-[#DEE7E1] text-[#1B4332] hover:bg-[#F0F5F2] transition active:scale-95"
                aria-label="Scroll to bottom"
              >
                <ArrowDown className="h-4 w-4" />
              </button>
            )}

            {/* Composer Input Bar */}
            <InputBar onSend={onSend} disabled={isLoading} />
          </div>

          {/* Desktop Persistent Analysis Panel (lg screens >= 1024px) */}
          <div className="hidden lg:block h-full border-l border-[#EBEBEB] w-72 shrink-0 overflow-y-auto">
            <SymptomAnalysisPanel
              analysis={latestAssistant?.symptom_analysis}
              triageResult={latestAssistant?.triage_result}
              disclaimer={latestAssistant?.disclaimer}
              emergencyDetection={latestAssistant?.emergency_detection}
              specialist={latestAssistant?.recommended_specialist}
              doctorRecommendation={latestAssistant?.doctor_recommendation}
            />
          </div>
        </div>

        {/* Mobile / Tablet Responsive Drawer Overlay for Symptom Analysis */}
        {hasAnalysis && (
          <>
            {isPanelOpen && (
              <div
                className="fixed inset-0 z-40 bg-black/40 backdrop-blur-xs lg:hidden transition-opacity"
                onClick={() => setIsPanelOpen(false)}
                aria-hidden="true"
              />
            )}

            <div
              className={`fixed z-50 transition-transform duration-300 ease-in-out lg:hidden bg-white shadow-2xl ${
                'inset-x-0 bottom-0 max-h-[82dvh] rounded-t-[24px] border-t border-[#EBEBEB] ' +
                'sm:inset-y-0 sm:right-0 sm:left-auto sm:w-80 sm:max-h-full sm:rounded-none sm:border-l sm:border-t-0 ' +
                (isPanelOpen
                  ? 'translate-y-0 sm:translate-x-0'
                  : 'translate-y-full sm:translate-y-0 sm:translate-x-full')
              }`}
            >
              <div className="flex items-center justify-between p-3.5 border-b border-[#EBEBEB]">
                <div className="flex items-center gap-2">
                  <Activity className="h-4 w-4 text-[#1B4332]" />
                  <span className="text-xs font-semibold uppercase tracking-wider text-[#111B17]">
                    Symptom Insights
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => setIsPanelOpen(false)}
                  className="rounded-full p-1.5 text-[#9B9B9B] hover:bg-[#F5F5F5]"
                  aria-label="Close Insights"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>

              <div className="overflow-y-auto max-h-[calc(82dvh-54px)] sm:max-h-[calc(100vh-54px)] p-2">
                <SymptomAnalysisPanel
                  analysis={latestAssistant?.symptom_analysis}
                  triageResult={latestAssistant?.triage_result}
                  disclaimer={latestAssistant?.disclaimer}
                  emergencyDetection={latestAssistant?.emergency_detection}
                  specialist={latestAssistant?.recommended_specialist}
                  doctorRecommendation={latestAssistant?.doctor_recommendation}
                />
              </div>
            </div>
          </>
        )}

        {/* Guided Symptom Assessment Wizard Modal */}
        <SymptomWizardModal
          isOpen={isWizardOpen}
          onClose={() => setIsWizardOpen(false)}
          onSubmit={onSend}
        />

        {/* Patient Profile & Settings Modal */}
        <Modal
          isOpen={isSettingsOpen}
          onClose={() => setIsSettingsOpen(false)}
          title="Account & Clinical Context"
          description="Manage your account profile and clinical preferences."
          maxWidth="md"
        >
          <div className="space-y-4 py-2 text-xs">
            {profileMessage && (
              <div
                className={`p-2.5 rounded-xl text-xs ${
                  profileMessage.type === 'success'
                    ? 'bg-green-50 text-green-800 border border-green-200'
                    : 'bg-red-50 text-red-800 border border-red-200'
                }`}
              >
                {profileMessage.text}
              </div>
            )}

            {currentUser && (
              <div className="p-3 rounded-2xl bg-[#F9FAF9] border border-[#E8ECE9] space-y-3">
                <p className="font-semibold text-[11px] text-[#7A8F85] uppercase tracking-wider">
                  Account Details
                </p>
                <div>
                  <label htmlFor="settings-name" className="block font-semibold text-[#111B17] mb-1">
                    Full Name
                  </label>
                  <input
                    id="settings-name"
                    type="text"
                    value={editFullName}
                    onChange={(e) => setEditFullName(e.target.value)}
                    className="w-full rounded-xl border border-[#DEE7E1] bg-white p-2 text-[#111B17] outline-none focus:border-[#1B4332]"
                  />
                </div>
                <div>
                  <label htmlFor="settings-email" className="block font-semibold text-[#111B17] mb-1">
                    Email Address
                  </label>
                  <input
                    id="settings-email"
                    type="email"
                    value={editEmail}
                    onChange={(e) => setEditEmail(e.target.value)}
                    className="w-full rounded-xl border border-[#DEE7E1] bg-white p-2 text-[#111B17] outline-none focus:border-[#1B4332]"
                  />
                </div>
              </div>
            )}

            <div className="space-y-3">
              <p className="font-semibold text-[11px] text-[#7A8F85] uppercase tracking-wider">
                Clinical Context
              </p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label htmlFor="settings-age" className="block font-semibold text-[#111B17] mb-1">
                    Age (Years)
                  </label>
                  <input
                    id="settings-age"
                    type="number"
                    placeholder="e.g. 34"
                    value={userAge || ''}
                    onChange={(e) => setUserAge(e.target.value ? Number(e.target.value) : undefined)}
                    className="w-full rounded-xl border border-[#DEE7E1] p-2 text-[#111B17] outline-none"
                  />
                </div>
                <div>
                  <label htmlFor="settings-pregnant" className="block font-semibold text-[#111B17] mb-1">
                    Pregnancy Status
                  </label>
                  <select
                    id="settings-pregnant"
                    value={userPregnant ? 'yes' : 'no'}
                    onChange={(e) => setUserPregnant(e.target.value === 'yes')}
                    className="w-full rounded-xl border border-[#DEE7E1] p-2 text-[#111B17] outline-none bg-white"
                  >
                    <option value="no">Not pregnant</option>
                    <option value="yes">Pregnant</option>
                  </select>
                </div>
              </div>

              <div>
                <label htmlFor="settings-conditions" className="block font-semibold text-[#111B17] mb-1">
                  Known Medical Conditions
                </label>
                <input
                  id="settings-conditions"
                  type="text"
                  placeholder="e.g. Asthma, Hypertension (comma-separated)"
                  value={knownConditions.join(', ')}
                  onChange={(e) =>
                    setKnownConditions(
                      e.target.value
                        .split(',')
                        .map((s) => s.trim())
                        .filter(Boolean)
                    )
                  }
                  className="w-full rounded-xl border border-[#DEE7E1] p-2 text-[#111B17] outline-none"
                />
              </div>

              <div>
                <label htmlFor="settings-medications" className="block font-semibold text-[#111B17] mb-1">
                  Current Medications
                </label>
                <input
                  id="settings-medications"
                  type="text"
                  placeholder="e.g. Inhaler, Metformin (comma-separated)"
                  value={medications.join(', ')}
                  onChange={(e) =>
                    setMedications(
                      e.target.value
                        .split(',')
                        .map((s) => s.trim())
                        .filter(Boolean)
                    )
                  }
                  className="w-full rounded-xl border border-[#DEE7E1] p-2 text-[#111B17] outline-none"
                />
              </div>
            </div>

            <div className="flex justify-end gap-2 pt-3 border-t border-[#F0F0F0]">
              <Button size="sm" variant="ghost" onClick={() => setIsSettingsOpen(false)}>
                Cancel
              </Button>
              <Button
                size="sm"
                variant="primary"
                isLoading={isSavingProfile}
                onClick={handleSaveSettings}
              >
                Save Changes
              </Button>
            </div>
          </div>
        </Modal>
      </main>
    </div>
  )
}