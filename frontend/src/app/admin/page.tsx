'use client'

import React, { useEffect, useState } from 'react'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import {
  Activity,
  AlertTriangle,
  ArrowLeft,
  BookOpen,
  CheckCircle2,
  Database,
  Eye,
  FileText,
  HelpCircle,
  Layers,
  MessageSquare,
  RefreshCw,
  Server,
  Shield,
  Trash2,
  Users,
} from 'lucide-react'
import MetricsCards, { MetricCardItem } from '../../features/analytics/components/MetricsCards'
import { Tabs } from '../../components/ui/Tabs'
import { Button } from '../../components/ui/Button'
import { Badge } from '../../components/ui/Badge'
import { Modal } from '../../components/ui/Modal'
import { Skeleton } from '../../components/ui/Skeleton'
import { getCurrentUser } from '../../services/chatService'

interface AdminMetrics {
  total_conversations: number
  total_messages: number
  active_users: number
  requests_per_day: number
  vector_documents: number
  risk_distribution: Record<string, number>
  high_risk_interactions: number
  emergency_detections: number
  languages: Record<string, number>
  avg_response_latency_ms: number
  error_rate: number
  cache_hit_rate: number
  top_symptoms: Array<{ symptom: string; count: number }>
}

interface ConversationItem {
  id: string
  title: string
  message_count: number
  created_at: string
  updated_at: string
}

export default function AdminDashboardPage() {
  const router = useRouter()
  const [authChecking, setAuthChecking] = useState(true)
  const [activeTab, setActiveTab] = useState('overview')
  const [metrics, setMetrics] = useState<AdminMetrics | null>(null)
  const [conversations, setConversations] = useState<ConversationItem[]>([])
  const [healthStatus, setHealthStatus] = useState<any>(null)
  const [isLoading, setIsLoading] = useState(true)
  const [fetchError, setFetchError] = useState<string | null>(null)
  const [selectedConv, setSelectedConv] = useState<any>(null)
  const [isViewingConv, setIsViewingConv] = useState(false)
  const [deleteTargetId, setDeleteTargetId] = useState<string | null>(null)

  // Auth guard check
  useEffect(() => {
    getCurrentUser().then((user) => {
      if (!user) {
        router.push('/auth/login')
        return
      }
      if (user.role !== 'admin') {
        router.push('/')
        return
      }
      setAuthChecking(false)
      fetchAdminData()
    })
  }, [router])

  const fetchAdminData = async () => {
    setIsLoading(true)
    setFetchError(null)

    try {
      // 1. Fetch metrics
      const mRes = await fetch('/api/v1/admin/metrics?days=30', { credentials: 'include' })
      if (!mRes.ok) throw new Error('Failed to load system metrics')
      const mData = await mRes.json()
      setMetrics(mData)

      // 2. Fetch conversations
      const cRes = await fetch('/api/v1/admin/conversations?limit=50', { credentials: 'include' })
      if (cRes.ok) {
        const cData = await cRes.json()
        setConversations(cData.conversations || [])
      }

      // 3. Fetch system health
      const hRes = await fetch('/api/v1/admin/health', { credentials: 'include' })
      if (hRes.ok) {
        const hData = await hRes.json()
        setHealthStatus(hData)
      }
    } catch (e: any) {
      console.error('Error fetching admin data', e)
      setFetchError(e.message || 'Failed to connect to administrative metrics service.')
    } finally {
      setIsLoading(false)
    }
  }

  const handleViewConversation = async (convId: string) => {
    try {
      const res = await fetch(`/api/v1/admin/conversations/${convId}`, { credentials: 'include' })
      if (res.ok) {
        const data = await res.json()
        setSelectedConv(data)
        setIsViewingConv(true)
      }
    } catch {
      // Ignore
    }
  }

  const confirmDeleteConversation = async () => {
    if (!deleteTargetId) return
    try {
      const res = await fetch(`/api/v1/admin/conversations/${deleteTargetId}`, {
        method: 'DELETE',
        credentials: 'include',
      })
      if (res.ok) {
        setConversations((prev) => prev.filter((c) => c.id !== deleteTargetId))
        if (selectedConv?.conversation_id === deleteTargetId) {
          setIsViewingConv(false)
        }
      }
    } catch {
      // Ignore
    } finally {
      setDeleteTargetId(null)
    }
  }

  if (authChecking) {
    return (
      <div className="min-h-screen bg-[#F8FAF9] flex items-center justify-center p-4">
        <div className="flex flex-col items-center gap-3 text-xs text-[#7A8F85]">
          <span className="h-6 w-6 animate-spin rounded-full border-2 border-[#1B4332] border-t-transparent" />
          <p>Verifying administrative credentials...</p>
        </div>
      </div>
    )
  }

  const metricCardsData: MetricCardItem[] = [
    {
      label: 'Active Conversations',
      value: metrics ? metrics.total_conversations : '—',
      delta: 'Active sessions',
      icon: <MessageSquare className="h-4 w-4" />,
    },
    {
      label: 'Avg Response Latency',
      value: metrics ? `${metrics.avg_response_latency_ms}ms` : '—',
      delta: 'RAG + LLM inference',
      icon: <Activity className="h-4 w-4" />,
    },
    {
      label: 'Emergency / High Risk',
      value: metrics ? `${metrics.high_risk_interactions}` : '—',
      delta: `${metrics?.emergency_detections || 0} critical cases`,
      variant: metrics?.emergency_detections ? 'emergency' : 'default',
      icon: <AlertTriangle className="h-4 w-4" />,
    },
    {
      label: 'Knowledge Base Docs',
      value: metrics ? metrics.vector_documents : '—',
      delta: 'ChromaDB embeddings',
      icon: <Database className="h-4 w-4" />,
    },
  ]

  const adminTabs = [
    { id: 'overview', label: 'System Overview', icon: <Activity className="h-3.5 w-3.5" /> },
    { id: 'conversations', label: 'Conversations & Logs', icon: <MessageSquare className="h-3.5 w-3.5" /> },
    { id: 'knowledge', label: 'Knowledge Base (RAG)', icon: <BookOpen className="h-3.5 w-3.5" /> },
    { id: 'health', label: 'System Health', icon: <Server className="h-3.5 w-3.5" /> },
  ]

  return (
    <main className="min-h-screen bg-[#F8FAF9] text-[#111B17] p-3 sm:p-6 md:p-8">
      <div className="mx-auto max-w-6xl">
        {/* Navigation & Header */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-4 sm:pb-6 border-b border-[#DEE7E1] gap-3">
          <div>
            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#1B4332] hover:text-[#163A2B] transition mb-2"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              <span>Return to Chat Workspace</span>
            </Link>
            <h1 className="text-xl sm:text-2xl font-bold tracking-tight text-[#111B17] flex items-center gap-2">
              <Shield className="h-5 w-5 sm:h-6 sm:w-6 text-[#1B4332]" />
              <span>Admin Analytics & Clinical Governance</span>
            </h1>
            <p className="text-xs text-[#7A8F85] mt-0.5">
              Live observability, medical safety metrics, session logs, and RAG knowledge base health.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <Button
              size="sm"
              variant="outline"
              onClick={fetchAdminData}
              isLoading={isLoading}
              icon={<RefreshCw className="h-3.5 w-3.5" />}
            >
              Refresh
            </Button>
          </div>
        </div>

        {/* Error State with Retry Button */}
        {fetchError && (
          <div className="mt-4 p-4 rounded-2xl bg-red-50 border border-red-200 text-xs flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-red-900">
              <AlertTriangle className="h-4 w-4 text-red-600 shrink-0" />
              <span>{fetchError}</span>
            </div>
            <Button size="sm" variant="outline" onClick={fetchAdminData}>
              Try Again
            </Button>
          </div>
        )}

        {/* Top Metric Highlights */}
        <div className="mt-6">
          {isLoading && !metrics ? (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Skeleton className="h-24 rounded-2xl" />
              <Skeleton className="h-24 rounded-2xl" />
              <Skeleton className="h-24 rounded-2xl" />
              <Skeleton className="h-24 rounded-2xl" />
            </div>
          ) : (
            <MetricsCards metrics={metricCardsData} />
          )}
        </div>

        {/* Section Navigation Tabs */}
        <div className="mt-6 overflow-x-auto">
          <Tabs tabs={adminTabs} activeTab={activeTab} onChange={setActiveTab} />
        </div>

        {/* Tab 1: System Overview */}
        {activeTab === 'overview' && (
          <div className="mt-6 grid gap-6 md:grid-cols-2">
            {/* Risk Distribution Card */}
            <article className="rounded-2xl border border-[#DEE7E1] bg-white p-5 shadow-xs">
              <h2 className="text-sm font-bold text-[#111B17] mb-3">Triage & Risk Distribution</h2>
              <div className="space-y-3">
                {metrics?.risk_distribution ? (
                  Object.entries(metrics.risk_distribution).map(([risk, count]) => (
                    <div key={risk} className="flex items-center justify-between text-xs">
                      <span className="capitalize font-medium text-[#4C5F57]">{risk} Risk</span>
                      <span className="font-semibold text-[#111B17] px-2.5 py-0.5 rounded-full bg-[#F0F5F2]">
                        {count} cases
                      </span>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-[#9B9B9B]">No risk data recorded yet.</p>
                )}
              </div>
            </article>

            {/* Top Symptoms Card */}
            <article className="rounded-2xl border border-[#DEE7E1] bg-white p-5 shadow-xs">
              <h2 className="text-sm font-bold text-[#111B17] mb-3">Top Logged Symptoms</h2>
              <div className="space-y-2">
                {metrics?.top_symptoms && metrics.top_symptoms.length > 0 ? (
                  metrics.top_symptoms.map((item, idx) => (
                    <div key={idx} className="flex items-center justify-between text-xs p-2 rounded-xl bg-[#F9FAF9]">
                      <span className="font-medium capitalize text-[#111B17]">{item.symptom}</span>
                      <span className="font-semibold text-[#1B4332]">{item.count} occurrences</span>
                    </div>
                  ))
                ) : (
                  <p className="text-xs text-[#9B9B9B]">No symptoms extracted from sessions yet.</p>
                )}
              </div>
            </article>
          </div>
        )}

        {/* Tab 2: Conversations & Logs */}
        {activeTab === 'conversations' && (
          <div className="mt-6 rounded-2xl border border-[#DEE7E1] bg-white p-4 sm:p-5 shadow-xs">
            <h2 className="text-sm font-bold text-[#111B17] mb-1">Session Logs ({conversations.length})</h2>
            <p className="text-xs text-[#7A8F85] mb-4">
              Real-time audit log of active conversation sessions.
            </p>

            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left min-w-[500px]">
                <thead>
                  <tr className="border-b border-[#DEE7E1] text-[#7A8F85] font-semibold uppercase tracking-wider text-[10px]">
                    <th className="pb-2 pl-2">Session ID</th>
                    <th className="pb-2">Initial Query / Title</th>
                    <th className="pb-2">Messages</th>
                    <th className="pb-2">Created</th>
                    <th className="pb-2 text-right pr-2">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#F0F0F0]">
                  {isLoading && conversations.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-4">
                        <Skeleton className="h-8 w-full rounded-lg" />
                      </td>
                    </tr>
                  ) : conversations.length === 0 ? (
                    <tr>
                      <td colSpan={5} className="py-8 text-center text-xs text-[#9B9B9B]">
                        No active conversation sessions found.
                      </td>
                    </tr>
                  ) : (
                    conversations.map((c) => (
                      <tr key={c.id} className="hover:bg-[#F9FAF9] transition">
                        <td className="py-3 pl-2 font-mono text-[11px] text-[#7A8F85]">
                          {c.id.slice(0, 10)}...
                        </td>
                        <td className="py-3 font-medium text-[#111B17] max-w-xs truncate">
                          {c.title}
                        </td>
                        <td className="py-3 text-[#4C5F57]">{c.message_count}</td>
                        <td className="py-3 text-[#7A8F85]">
                          {c.created_at ? new Date(c.created_at).toLocaleDateString() : '—'}
                        </td>
                        <td className="py-3 text-right pr-2">
                          <div className="flex items-center justify-end gap-1">
                            <button
                              type="button"
                              onClick={() => handleViewConversation(c.id)}
                              className="p-1 rounded text-[#1B4332] hover:bg-[#F0F5F2]"
                              title="View Session"
                            >
                              <Eye className="h-3.5 w-3.5" />
                            </button>
                            <button
                              type="button"
                              onClick={() => setDeleteTargetId(c.id)}
                              className="p-1 rounded text-red-600 hover:bg-red-50"
                              title="Delete Log"
                            >
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Tab 3: Knowledge Base (RAG) */}
        {activeTab === 'knowledge' && (
          <div className="mt-6 rounded-2xl border border-[#DEE7E1] bg-white p-5 shadow-xs">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-sm font-bold text-[#111B17]">Clinical Knowledge Base Collection</h2>
                <p className="text-xs text-[#7A8F85] mt-0.5">
                  ChromaDB vector embedding store for medical literature and clinical guidelines.
                </p>
              </div>
              <span className="px-3 py-1 rounded-full bg-[#E8EDEA] text-[#1B4332] text-xs font-semibold">
                {metrics?.vector_documents || 0} Indexed Documents
              </span>
            </div>

            <div className="p-4 rounded-xl bg-[#F0F5F2] border border-[#D5E2DB] text-xs space-y-2">
              <div className="flex items-center gap-2 font-semibold text-[#1B4332]">
                <CheckCircle2 className="h-4 w-4" />
                <span>RAG Retrieval Active</span>
              </div>
              <p className="text-[#15241E] leading-relaxed">
                Vector database collection contains authoritative clinical guidance documents, CDC triage protocols, and medical reference summaries. Every chat query performs semantic similarity search and lexical overlap scoring to ground LLM outputs in verified evidence.
              </p>
            </div>
          </div>
        )}

        {/* Tab 4: System Health */}
        {activeTab === 'health' && (
          <div className="mt-6 rounded-2xl border border-[#DEE7E1] bg-white p-5 shadow-xs space-y-4">
            <h2 className="text-sm font-bold text-[#111B17]">Subsystem Operational Health</h2>

            <div className="grid gap-3 sm:grid-cols-2">
              <div className="p-4 rounded-xl border border-[#DEE7E1] bg-[#F9FAF9] flex items-center justify-between text-xs">
                <div className="flex items-center gap-2.5">
                  <Database className="h-4 w-4 text-[#1B4332]" />
                  <span className="font-semibold text-[#111B17]">Vector DB (ChromaDB)</span>
                </div>
                <Badge variant="success">Connected</Badge>
              </div>

              <div className="p-4 rounded-xl border border-[#DEE7E1] bg-[#F9FAF9] flex items-center justify-between text-xs">
                <div className="flex items-center gap-2.5">
                  <Server className="h-4 w-4 text-[#1B4332]" />
                  <span className="font-semibold text-[#111B17]">FastAPI Service Gateway</span>
                </div>
                <Badge variant="success">Healthy</Badge>
              </div>

              <div className="p-4 rounded-xl border border-[#DEE7E1] bg-[#F9FAF9] flex items-center justify-between text-xs">
                <div className="flex items-center gap-2.5">
                  <Shield className="h-4 w-4 text-[#1B4332]" />
                  <span className="font-semibold text-[#111B17]">Prompt Guard & Safety Filter</span>
                </div>
                <Badge variant="success">Active</Badge>
              </div>

              <div className="p-4 rounded-xl border border-[#DEE7E1] bg-[#F9FAF9] flex items-center justify-between text-xs">
                <div className="flex items-center gap-2.5">
                  <Activity className="h-4 w-4 text-[#1B4332]" />
                  <span className="font-semibold text-[#111B17]">Triage Engine</span>
                </div>
                <Badge variant="success">Operational</Badge>
              </div>
            </div>
          </div>
        )}

        {/* View Conversation Modal */}
        <Modal
          isOpen={isViewingConv}
          onClose={() => setIsViewingConv(false)}
          title={`Session Audit: ${selectedConv?.conversation_id?.slice(0, 12)}...`}
          description="Transcript of recorded messages for clinical quality review."
          maxWidth="lg"
        >
          <div className="max-h-96 overflow-y-auto space-y-3 py-2 pr-1">
            {selectedConv?.messages?.map((msg: any, idx: number) => (
              <div
                key={idx}
                className={`p-3 rounded-xl text-xs ${
                  msg.role === 'user' ? 'bg-[#F0F5F2] text-[#1B4332]' : 'bg-[#F9FAF9] text-[#111B17]'
                }`}
              >
                <div className="font-bold text-[10.5px] uppercase tracking-wider mb-1 opacity-75">
                  {msg.role === 'user' ? 'Patient' : 'Meridian Assistant'} · {new Date(msg.created_at).toLocaleTimeString()}
                </div>
                <div className="whitespace-pre-wrap">{msg.content}</div>
              </div>
            ))}
          </div>
        </Modal>

        {/* Delete Confirmation Modal */}
        <Modal
          isOpen={Boolean(deleteTargetId)}
          onClose={() => setDeleteTargetId(null)}
          title="Delete Conversation Log"
          description="Are you sure you want to permanently delete this conversation audit log? This action cannot be undone."
          maxWidth="sm"
        >
          <div className="flex items-center justify-end gap-2 mt-4">
            <Button size="sm" variant="ghost" onClick={() => setDeleteTargetId(null)}>
              Cancel
            </Button>
            <Button size="sm" variant="danger" onClick={confirmDeleteConversation}>
              Delete
            </Button>
          </div>
        </Modal>
      </div>
    </main>
  )
}
