"use client"

import { useState, useEffect, useCallback } from "react"
import {
  CheckCircleIcon,
  ClockIcon,
  FileTextIcon,
  RefreshCwIcon,
  RocketIcon,
  XCircleIcon,
  ChevronDownIcon,
  ChevronUpIcon,
  BotIcon,
  PenLineIcon,
} from "lucide-react"

const API_BASE = "http://localhost:8081"

type DraftStatus = "all" | "PENDING_EDIT" | "APPROVED" | "PUBLISHED" | "EXPIRED"

interface Draft {
  id: string
  topic_id: number
  account_id: string
  status: DraftStatus
  raw_path: string
  final_path: string
  editor_note: string
  created_at: string
  updated_at: string
  topic_title: string
  raw_content?: string
  final_content?: string
}

const STATUS_CONFIG: Record<string, { label: string; color: string; bgColor: string; icon: React.ReactNode }> = {
  PENDING_EDIT: {
    label: "审核中",
    color: "text-amber-400",
    bgColor: "bg-amber-500/10 border-amber-500/20",
    icon: <ClockIcon className="size-3.5" />,
  },
  APPROVED: {
    label: "已通过",
    color: "text-emerald-400",
    bgColor: "bg-emerald-500/10 border-emerald-500/20",
    icon: <CheckCircleIcon className="size-3.5" />,
  },
  PUBLISHED: {
    label: "已发布",
    color: "text-blue-400",
    bgColor: "bg-blue-500/10 border-blue-500/20",
    icon: <RocketIcon className="size-3.5" />,
  },
  EXPIRED: {
    label: "已熔断",
    color: "text-red-400",
    bgColor: "bg-red-500/10 border-red-500/20",
    icon: <XCircleIcon className="size-3.5" />,
  },
}

const TABS: { key: DraftStatus; label: string }[] = [
  { key: "all", label: "全部" },
  { key: "PENDING_EDIT", label: "审核中" },
  { key: "APPROVED", label: "已通过" },
  { key: "PUBLISHED", label: "已发布" },
  { key: "EXPIRED", label: "已熔断" },
]

export default function ReviewPage() {
  const [activeTab, setActiveTab] = useState<DraftStatus>("all")
  const [drafts, setDrafts] = useState<Draft[]>([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [loading, setLoading] = useState(false)
  const [expandedId, setExpandedId] = useState<string | null>(null)
  const [expandedDraft, setExpandedDraft] = useState<Draft | null>(null)
  const [publishingId, setPublishingId] = useState<string | null>(null)

  const fetchDrafts = useCallback(async () => {
    setLoading(true)
    try {
      const params = new URLSearchParams({
        status: activeTab,
        page: String(page),
        page_size: "20",
      })
      const res = await fetch(`${API_BASE}/api/review/drafts?${params}`)
      const data = await res.json()
      setDrafts(data.items || [])
      setTotal(data.total || 0)
    } catch (e) {
      console.error("Failed to fetch drafts:", e)
    } finally {
      setLoading(false)
    }
  }, [activeTab, page])

  useEffect(() => {
    fetchDrafts()
  }, [fetchDrafts])

  const handleTabChange = (tab: DraftStatus) => {
    setActiveTab(tab)
    setPage(1)
    setExpandedId(null)
    setExpandedDraft(null)
  }

  const handleExpand = async (draft: Draft) => {
    if (expandedId === draft.id) {
      setExpandedId(null)
      setExpandedDraft(null)
      return
    }
    setExpandedId(draft.id)
    try {
      const res = await fetch(`${API_BASE}/api/review/drafts/${draft.id}`)
      const data = await res.json()
      setExpandedDraft(data.draft)
    } catch {
      setExpandedDraft(draft)
    }
  }

  const handlePublish = async (draftId: string) => {
    if (!confirm("确认手动发布这篇草稿？")) return
    setPublishingId(draftId)
    try {
      const res = await fetch(`${API_BASE}/api/review/drafts/${draftId}/publish`, { method: "POST" })
      const data = await res.json()
      if (data.status === "started") {
        alert("发布任务已启动，请稍候查看结果。")
        fetchDrafts()
      } else {
        alert(`发布失败: ${JSON.stringify(data)}`)
      }
    } catch (e) {
      alert(`发布请求失败: ${e}`)
    } finally {
      setPublishingId(null)
    }
  }

  const formatTime = (ts: string) => {
    if (!ts) return "-"
    const d = new Date(ts + (ts.includes("T") ? "" : "Z"))
    return d.toLocaleString("zh-CN", { month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit" })
  }

  const statusConfig = (status: string) => STATUS_CONFIG[status] || { label: status, color: "text-slate-400", bgColor: "bg-slate-500/10 border-slate-500/20", icon: null }

  return (
    <div className="min-h-screen bg-[#0a0c10] text-slate-200 p-6">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-3 mb-2">
          <div className="flex items-center justify-center size-10 rounded-xl bg-gradient-to-br from-violet-500/20 to-purple-600/20 border border-violet-500/30">
            <FileTextIcon className="size-5 text-violet-400" />
          </div>
          <div>
            <h1 className="text-xl font-semibold text-white">审稿中心</h1>
            <p className="text-xs text-slate-500">双 Agent 工作流 — Writer 生成 · Editor 审改 · 自动发布</p>
          </div>
        </div>

        {/* Agent 流程说明 */}
        <div className="mt-4 flex items-center gap-2 text-xs text-slate-500 bg-slate-900/50 rounded-xl px-4 py-3 border border-slate-800">
          <PenLineIcon className="size-3.5 text-violet-400 shrink-0" />
          <span className="text-violet-300 font-medium">写手 Agent</span>
          <span>→ 生成原始草稿</span>
          <span className="text-slate-700 mx-1">→</span>
          <BotIcon className="size-3.5 text-emerald-400 shrink-0" />
          <span className="text-emerald-300 font-medium">审稿+润色 Agent (DeepSeek V4)</span>
          <span>→ 修改终稿 + VERDICT</span>
          <span className="text-slate-700 mx-1">→</span>
          <RocketIcon className="size-3.5 text-blue-400 shrink-0" />
          <span className="text-blue-300 font-medium">PASS → 自动发布</span>
          <span className="text-slate-700 mx-1">|</span>
          <XCircleIcon className="size-3.5 text-red-400 shrink-0" />
          <span className="text-red-300 font-medium">FAIL → 熔断</span>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex items-center gap-1 mb-6 bg-slate-900/60 rounded-xl p-1 border border-slate-800 w-fit">
        {TABS.map((tab) => (
          <button
            key={tab.key}
            onClick={() => handleTabChange(tab.key)}
            className={`px-4 py-1.5 rounded-lg text-sm font-medium transition-all ${
              activeTab === tab.key
                ? "bg-violet-600 text-white shadow-lg shadow-violet-500/20"
                : "text-slate-400 hover:text-slate-200"
            }`}
          >
            {tab.label}
          </button>
        ))}
        <button
          onClick={fetchDrafts}
          className="ml-2 p-1.5 rounded-lg text-slate-500 hover:text-slate-300 hover:bg-slate-800 transition-all"
          title="刷新"
        >
          <RefreshCwIcon className={`size-4 ${loading ? "animate-spin" : ""}`} />
        </button>
      </div>

      {/* Stats bar */}
      <div className="mb-4 text-xs text-slate-500">
        共 <span className="text-slate-300 font-medium">{total}</span> 条记录
      </div>

      {/* Draft List */}
      <div className="space-y-3">
        {loading && drafts.length === 0 && (
          <div className="flex items-center justify-center h-40 text-slate-600">
            <RefreshCwIcon className="size-5 animate-spin mr-2" />
            加载中...
          </div>
        )}

        {!loading && drafts.length === 0 && (
          <div className="flex flex-col items-center justify-center h-40 text-slate-600 gap-2">
            <FileTextIcon className="size-8 opacity-30" />
            <span className="text-sm">暂无草稿记录</span>
          </div>
        )}

        {drafts.map((draft) => {
          const sc = statusConfig(draft.status)
          const isExpanded = expandedId === draft.id
          const detail = isExpanded ? expandedDraft : null

          return (
            <div
              key={draft.id}
              className={`rounded-xl border transition-all ${
                isExpanded ? "border-violet-500/30 bg-slate-900/80" : "border-slate-800 bg-slate-900/40 hover:border-slate-700"
              }`}
            >
              {/* Card Header */}
              <div
                className="flex items-center gap-4 p-4 cursor-pointer"
                onClick={() => handleExpand(draft)}
              >
                {/* Status badge */}
                <div className={`flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-xs font-medium shrink-0 ${sc.bgColor} ${sc.color}`}>
                  {sc.icon}
                  {sc.label}
                </div>

                {/* Title & account */}
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-slate-200 truncate">
                    {draft.topic_title || draft.id}
                  </p>
                  <p className="text-xs text-slate-500 mt-0.5">
                    <span className="inline-flex items-center gap-1">
                      <span className="size-1.5 rounded-full bg-violet-500 inline-block" />
                      {draft.account_id}
                    </span>
                    <span className="ml-3">{formatTime(draft.updated_at)}</span>
                  </p>
                </div>

                {/* Editor note preview */}
                {draft.editor_note && (
                  <div className="hidden md:block max-w-xs">
                    <p className="text-xs text-slate-500 truncate italic">"{draft.editor_note}"</p>
                  </div>
                )}

                {/* Actions */}
                <div className="flex items-center gap-2 shrink-0">
                  {(draft.status === "APPROVED" || draft.status === "PENDING_EDIT") && (
                    <button
                      onClick={(e) => { e.stopPropagation(); handlePublish(draft.id) }}
                      disabled={publishingId === draft.id}
                      className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600/20 hover:bg-blue-600/30 border border-blue-500/30 text-blue-400 text-xs font-medium transition-all disabled:opacity-50"
                    >
                      <RocketIcon className="size-3" />
                      {publishingId === draft.id ? "发布中..." : "手动发布"}
                    </button>
                  )}
                  {isExpanded ? (
                    <ChevronUpIcon className="size-4 text-slate-500" />
                  ) : (
                    <ChevronDownIcon className="size-4 text-slate-500" />
                  )}
                </div>
              </div>

              {/* Expanded Detail */}
              {isExpanded && (
                <div className="border-t border-slate-800 p-4 space-y-4">
                  {/* Editor Note */}
                  {detail?.editor_note && (
                    <div className="rounded-lg bg-emerald-500/5 border border-emerald-500/20 p-3">
                      <div className="flex items-center gap-2 mb-1.5">
                        <BotIcon className="size-3.5 text-emerald-400" />
                        <span className="text-xs font-medium text-emerald-400">Editor Agent 审核意见</span>
                      </div>
                      <p className="text-sm text-slate-300">{detail.editor_note}</p>
                    </div>
                  )}

                  {/* Draft ID & paths */}
                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div>
                      <span className="text-slate-500">草稿 ID</span>
                      <p className="text-slate-300 font-mono mt-0.5 break-all">{draft.id}</p>
                    </div>
                    <div>
                      <span className="text-slate-500">话题 ID</span>
                      <p className="text-slate-300 mt-0.5">{draft.topic_id || "-"}</p>
                    </div>
                    <div>
                      <span className="text-slate-500">创建时间</span>
                      <p className="text-slate-300 mt-0.5">{formatTime(draft.created_at)}</p>
                    </div>
                    <div>
                      <span className="text-slate-500">更新时间</span>
                      <p className="text-slate-300 mt-0.5">{formatTime(draft.updated_at)}</p>
                    </div>
                  </div>

                  {/* Final Content Preview */}
                  {(detail?.final_content || detail?.raw_content) && (
                    <div>
                      <div className="flex items-center gap-2 mb-2">
                        <FileTextIcon className="size-3.5 text-slate-500" />
                        <span className="text-xs text-slate-500">
                          {detail.final_content ? "终稿内容（Editor 修改后）" : "原始草稿内容"}
                        </span>
                      </div>
                      <pre className="text-xs text-slate-400 bg-slate-950 rounded-lg p-3 overflow-auto max-h-60 whitespace-pre-wrap border border-slate-800">
                        {(detail.final_content || detail.raw_content || "").slice(0, 1500)}
                        {((detail.final_content || detail.raw_content || "").length > 1500) && "\n\n... [内容过长，已截断]"}
                      </pre>
                    </div>
                  )}
                </div>
              )}
            </div>
          )
        })}
      </div>

      {/* Pagination */}
      {total > 20 && (
        <div className="flex items-center justify-center gap-2 mt-6">
          <button
            disabled={page <= 1}
            onClick={() => setPage(p => p - 1)}
            className="px-4 py-1.5 rounded-lg border border-slate-700 text-sm text-slate-400 hover:text-slate-200 disabled:opacity-30 transition-all"
          >
            上一页
          </button>
          <span className="text-sm text-slate-500">第 {page} 页 · 共 {Math.ceil(total / 20)} 页</span>
          <button
            disabled={page >= Math.ceil(total / 20)}
            onClick={() => setPage(p => p + 1)}
            className="px-4 py-1.5 rounded-lg border border-slate-700 text-sm text-slate-400 hover:text-slate-200 disabled:opacity-30 transition-all"
          >
            下一页
          </button>
        </div>
      )}
    </div>
  )
}
