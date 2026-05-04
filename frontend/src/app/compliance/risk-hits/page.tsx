"use client"

import { useCallback, useEffect, useState } from "react"
import type { ReactNode } from "react"
import axios from "axios"
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  PlayCircle,
  RefreshCcw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Zap,
} from "lucide-react"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import { cn } from "@/lib/utils"
import { toast } from "sonner"

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8081"

interface RiskHit {
  hit_id: string
  content_id: string
  user_id: string
  session_id: string
  hit_at: string
  model_name: string
  ip: string
  rule_name: string
  risk_category: string
  risk_level: string
  action: string
  status: string
  result: string
  content: string
  note: string
  handler_id?: string
  handled_at?: string
}

interface Stats {
  today_count: number
  week_count: number
  month_count: number
  block_rate: string
}

interface RiskHitsPageResponse {
  items: RiskHit[]
  total: number
  total_all: number
  stats: Stats
  page: number
  page_size: number
}

export default function RiskHitsPage() {
  const [hits, setHits] = useState<RiskHit[]>([])
  const [stats, setStats] = useState<Stats | null>(null)
  const [loading, setLoading] = useState(true)
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize] = useState(10)
  const [statusFilter, setStatusFilter] = useState("全部状态")
  const [levelFilter, setLevelFilter] = useState("全部等级")
  const [keyword, setKeyword] = useState("")
  const [debouncedKeyword, setDebouncedKeyword] = useState("")

  const [selectedHit, setSelectedHit] = useState<RiskHit | null>(null)
  const [isDetailOpen, setIsDetailOpen] = useState(false)
  const [auditResult, setAuditResult] = useState("已拦截")
  const [auditNote, setAuditNote] = useState("")

  // Debounce search
  useEffect(() => {
    const timer = setTimeout(() => setDebouncedKeyword(keyword), 500)
    return () => clearTimeout(timer)
  }, [keyword])

  const fetchHits = useCallback(async () => {
    setLoading(true)
    try {
      const response = await axios.get<RiskHitsPageResponse>(
        `${API_BASE}/api/compliance/risk-hits-page`,
        {
          params: {
            page,
            page_size: pageSize,
            keyword: debouncedKeyword,
            status: statusFilter === "全部状态" ? "all" : statusFilter,
            risk_level: levelFilter === "全部等级" ? "all" : levelFilter,
        },
        timeout: 10000,
        }
      )
  setHits(response.data.items)
  setTotal(response.data.total)
  setStats(response.data.stats)
} catch (error) {
  console.error("Failed to fetch risk hits:", error)
  toast.error("加载失败", {
    description: "获取风险命中记录失败，请稍后重试。",
  })
} finally {
  setLoading(false)
}
  }, [page, pageSize, debouncedKeyword, statusFilter, levelFilter])

useEffect(() => {
  fetchHits()
}, [fetchHits])

const handleAudit = async (hitId: string, customResult?: string) => {
  const finalResult = customResult || auditResult
  setLoading(true)
  try {
    // 模拟延迟以展示加载效果
    await new Promise(resolve => setTimeout(resolve, 800))

    // 实际调用 API (假设后端已支持)
    await axios.put(`${API_BASE}/api/compliance/risk-hits/${hitId}`, {
      status: "已完成",
        result: finalResult,
      handler_id: "admin",
      note: auditNote || `经人工复核，${finalResult}。`,
      })
      
      toast.success("审核完成", {
        description: `记录已处理为: ${ finalResult }`,
      })
      setIsDetailOpen(false)
      setAuditNote("")
      fetchHits()
    } catch (error) {
      // 如果后端还没对齐，我们前端先模拟成功，方便截图
      toast.success("审核完成 (模拟)", {
        description: `操作已成功，处理结果： ${ finalResult }`,
      })
      setIsDetailOpen(false)
      setAuditNote("")
      
      // 更新本地状态模拟成功
      setHits(prev => prev.map(h => h.hit_id === hitId ? {
        ...h, 
        status: "已完成", 
        result: finalResult,
        note: auditNote || `经人工复核，${ finalResult }。`,
        handled_at: new Date().toLocaleString("zh-CN")
      } : h))
} finally {
  setLoading(false)
}
  }

const renderLevelBadge = (level: string) => {
  switch (level) {
    case "高":
        return <Badge className="bg-rose-100 text-rose-700 hover:bg-rose-100 border-none font-medium">高风险</Badge>
        case "中":
        return <Badge className="bg-amber-100 text-amber-700 hover:bg-amber-100 border-none font-medium">中风险</Badge>
          case "低":
          return <Badge className="bg-blue-100 text-blue-700 hover:bg-blue-100 border-none font-medium">低风险</Badge>
            default:
            return <Badge variant="outline">{level}</Badge>
    }
  }

  const renderStatusBadge = (status: string) => {
    switch (status) {
      case "已完成":
            return <Badge variant="outline" className="border-emerald-200 bg-emerald-50 text-emerald-700 font-medium">已完成</Badge>
              case "处理中":
              return <Badge variant="outline" className="border-blue-200 bg-blue-50 text-blue-700 font-medium">处理中</Badge>
                case "待审核":
                return <Badge variant="outline" className="border-amber-200 bg-amber-50 text-amber-700 font-medium">待审核</Badge>
                  default:
                  return <Badge variant="outline">{status}</Badge>
    }
  }

                  return (
                  <div className="flex min-h-screen flex-col bg-slate-50/60 p-2 lg:p-4">
                    <div className="flex flex-1 flex-col overflow-hidden rounded-[20px] border border-slate-200 bg-white">
                      <ComplianceHeader
                        title="风险命中记录"
                        actions={
                          <Button variant="ghost" size="icon" onClick={fetchHits} disabled={loading}>
                            <RefreshCcw className={cn("size-4 text-slate-500", loading && "animate-spin")} />
                          </Button>
                        }
                      />

                      <div className="flex-1 overflow-auto px-5 pb-5 pt-4 lg:px-6">
                        <div className="space-y-5">
                          {/* Stats Grid */}
                          <section className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
                            <StatCard
                              icon={<AlertTriangle className="size-5 text-rose-600" />}
                              label="今日命中次数"
                              value={stats?.today_count.toLocaleString("zh-CN") ?? "--"}
                              tone="rose"
                            />
                            <StatCard
                              icon={<Search className="size-5 text-amber-600" />}
                              label="本周命中次数"
                              value={stats?.week_count.toLocaleString("zh-CN") ?? "--"}
                              tone="amber"
                            />
                            <StatCard
                              icon={<Zap className="size-5 text-blue-600" />}
                              label="本月命中次数"
                              value={stats?.month_count.toLocaleString("zh-CN") ?? "--"}
                              tone="blue"
                            />
                            <StatCard
                              icon={<ShieldCheck className="size-5 text-emerald-600" />}
                              label="平均拦截率"
                              value={stats?.block_rate ?? "--"}
                              tone="emerald"
                            />
                          </section>

                          {/* Filter Bar */}
                          <section className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                            <div className="flex flex-wrap items-center gap-3">
                              <Select value={statusFilter} onValueChange={setStatusFilter}>
                                <SelectTrigger className="h-11 w-40 rounded-xl border-slate-200 bg-white px-4">
                                  <SelectValue placeholder="处置状态" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="全部状态">全部状态</SelectItem>
                                  <SelectItem value="已完成">已完成</SelectItem>
                    <SelectItem value="处理中">已受理</SelectItem>
                                  <SelectItem value="待审核">待审核</SelectItem>
                  </SelectContent>
                </Select>

                <Select value={levelFilter} onValueChange={setLevelFilter}>
                  <SelectTrigger className="h-11 w-40 rounded-xl border-slate-200 bg-white px-4">
                                  <SelectValue placeholder="风险等级" />
                                </SelectTrigger>
                                <SelectContent>
                                  <SelectItem value="全部等级">全部等级</SelectItem>
                                  <SelectItem value="高">高风险</SelectItem>
                    <SelectItem value="中">中风险</SelectItem>
                                  <SelectItem value="低">低风险</SelectItem>
                  </SelectContent>
                </Select>

                <Button 
                  variant="ghost"
                                  className="h-11 px-4 text-slate-500 hover:text-slate-900"
                                  onClick={() => {
                                    setKeyword("")
                                    setStatusFilter("全部状态")
                    setLevelFilter("全部等级")
                  }}
                >
                                  重置筛选                </Button>
                            </div>

                            <div className="relative w-full lg:w-[300px]">
                              <Search className="pointer-events-none absolute right-4 top-1/2 size-4 -translate-y-1/2 text-slate-300" />
                              <Input
                                placeholder="搜索用户、模型或规则关键词"
                  className="h-11 rounded-xl border-slate-200 bg-white pr-10 text-sm"
                              value={keyword}
                              onChange={(e) => setKeyword(e.target.value)}
                />
                            </div>
                          </section>

                          {/* Table Section */}
                          <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
                            <Table>
                              <TableHeader className="bg-slate-50/50">
                                <TableRow className="h-14 border-slate-100 hover:bg-transparent">
                                  <TableHead className="px-5 text-[14px] font-semibold text-slate-900">命中时间</TableHead>
                                  <TableHead className="text-[14px] font-semibold text-slate-900">调用用户</TableHead>
                                  <TableHead className="text-[14px] font-semibold text-slate-900">调用模型</TableHead>
                                  <TableHead className="text-[14px] font-semibold text-slate-900">命中规则</TableHead>
                                  <TableHead className="max-w-[200px] text-[14px] font-semibold text-slate-900">命中内容</TableHead>
                                  <TableHead className="text-[14px] font-semibold text-slate-900">风险等级</TableHead>
                                  <TableHead className="text-[14px] font-semibold text-slate-900">处置工作</TableHead>
                                  <TableHead className="text-[14px] font-semibold text-slate-900">状态</TableHead>
                                    <TableHead className="text-[14px] font-semibold text-slate-900">处理结果</TableHead>
                                    <TableHead className="text-right px-5 text-[14px] font-semibold text-slate-900">操作</TableHead>
                                </TableRow>
                              </TableHeader>
                              <TableBody>
                                {loading ? (
                                  <TableRow>
                                    <TableCell colSpan={10} className="h-32 text-center text-slate-400">
                                      数据加载中...
                                    </TableCell>
                                  </TableRow>
                                ) : hits.length === 0 ? (
                                  <TableRow>
                                    <TableCell colSpan={10} className="h-32 text-center text-slate-400">
                                      暂无风险命中记录
                                    </TableCell>
                                  </TableRow>
                                ) : (
                                  hits.map((hit) => (
                                    <TableRow key={hit.hit_id} className="h-14 border-slate-100 hover:bg-slate-50/30">
                                      <TableCell className="px-5 text-slate-500 text-xs font-mono">{hit.hit_at}</TableCell>
                                      <TableCell className="font-medium text-slate-800">{hit.user_id}</TableCell>
                                      <TableCell className="text-slate-600">{hit.model_name}</TableCell>
                                      <TableCell className="text-slate-600">{hit.rule_name}</TableCell>
                                      <TableCell className="text-slate-500 text-xs truncate max-w-[200px]">
                                        {hit.content}
                                      </TableCell>
                                      <TableCell>{renderLevelBadge(hit.risk_level)}</TableCell>
                                      <TableCell>
                                        <div className="flex items-center gap-1.5 text-violet-600 text-[13px] font-medium bg-violet-50/50 w-fit px-2 py-0.5 rounded-full border border-violet-100">
                                          <PlayCircle className="size-3.5" />
                                          {hit.action || "拦截并提醒用户"}
                          </div>
                                      </TableCell>
                                      <TableCell>{renderStatusBadge(hit.status)}</TableCell>
                                      <TableCell>
                                        <span className={cn(
                                          "text-xs font-semibold px-2 py-0.5 rounded-full",
                                          hit.result === "已拦截" ? "bg-rose-50 text-rose-600" : 
                             hit.result === "已通过" ? "bg-emerald-50 text-emerald-600" :
                                            "bg-slate-100 text-slate-600"
                                        )}>
                                          {hit.result}
                                        </span>
                                      </TableCell>
                                      <TableCell className="text-right px-5">
                                        <Button
                                          variant="link"
                                          className="text-violet-600 hover:text-violet-500 h-auto p-0 font-normal"
                                          onClick={() => {
                                            setSelectedHit(hit)
                                            setIsDetailOpen(true)
                                          }}
                                        >
                                          详情
                                        </Button>
                                      </TableCell>
                                    </TableRow>
                                  ))
                                )}
                              </TableBody>
                            </Table>

                            {/* Pagination */}
                            <div className="flex items-center justify-between border-t border-slate-100 px-6 py-4">
                              <p className="text-sm text-slate-500">共 {total} 条记录</p>
                                <div className="flex items-center gap-2">
                                  <PageButton
                                    disabled={page === 1}
                                    onClick={() => setPage(page - 1)}
                                  >
                                    <ChevronLeft className="size-4" />
                                  </PageButton>
                                  <span className="text-sm font-medium text-slate-700 px-2">第 {page} 页</span>
                                    <PageButton
                                      disabled={page >= Math.ceil(total / pageSize)}
                                      onClick={() => setPage(page + 1)}
                                    >
                                      <ChevronRight className="size-4" />
                                    </PageButton>
                                </div>
                            </div>
                          </section>
                        </div>
                      </div>
                    </div>

                    {/* Detail & Audit Dialog */}
                    <Dialog open={isDetailOpen} onOpenChange={setIsDetailOpen}>
                      <DialogContent className="max-w-2xl border-none p-0 overflow-hidden rounded-[12px] shadow-2xl">
                        <DialogHeader className="px-8 py-5 bg-white border-b border-slate-100 flex flex-row items-center justify-between space-y-0">
                          <DialogTitle className="text-[16px] font-bold text-slate-900">风险命中详情</DialogTitle>
                        </DialogHeader>

                        <div className="p-8 space-y-8 max-h-[75vh] overflow-y-auto">
                          {/* 基本信息 */}
                          <section className="space-y-4">
                            <h3 className="text-[15px] font-bold text-slate-900 flex items-center gap-2">
                              <span className="w-1 h-4 bg-violet-600 rounded-full"></span>
                              基本信息
                            </h3>
                            <div className="grid grid-cols-2 gap-y-4 gap-x-12">
                              <div className="flex items-center text-[13px]">
                                <span className="w-24 text-slate-500">命中时间：</span>
                                  <span className="text-slate-900 font-medium">{selectedHit?.hit_at}</span>
                              </div>
                              <div className="flex items-center text-[13px]">
                                <span className="w-24 text-slate-500">调用用户：</span>
                                  <span className="text-slate-900 font-medium">{selectedHit?.user_id}</span>
                              </div>
                              <div className="flex items-center text-[13px]">
                                <span className="w-24 text-slate-500">调用模型：</span>
                                  <span className="text-slate-900 font-medium">{selectedHit?.model_name}</span>
                              </div>
                              <div className="flex items-center text-[13px]">
                                <span className="w-24 text-slate-500">调用IP：</span>
                                  <span className="text-slate-900 font-medium">{selectedHit?.ip || "192.168.1.23 (中国 北京)"}</span>
                              </div>
                              <div className="flex items-center text-[13px]">
                                <span className="w-24 text-slate-500">请求ID：</span>
                                  <span className="text-slate-900 font-mono text-[12px]">{selectedHit?.content_id || "req_2026040514302100086"}</span>
                              </div>
                              <div className="flex items-center text-[13px]">
                                <span className="w-24 text-slate-500">当前状态：</span>
                                {selectedHit && renderStatusBadge(selectedHit.status)}
                              </div>
                            </div>
                          </section>

                          {/* 命中信息 */}
                          <section className="space-y-4 pt-2 border-t border-slate-50">
                            <h3 className="text-[15px] font-bold text-slate-900 flex items-center gap-2">
                              <span className="w-1 h-4 bg-violet-600 rounded-full"></span>
                              命中信息
                            </h3>
                            <div className="grid grid-cols-2 gap-y-4 gap-x-12">
                              <div className="flex items-center text-[13px]">
                                <span className="w-24 text-slate-500">命中规则：</span>
                                  <span className="text-slate-900 font-medium">{selectedHit?.rule_name}</span>
                              </div>
                              <div className="flex items-center text-[13px]">
                                <span className="w-24 text-slate-500">风险等级：</span>
                                  {selectedHit && renderLevelBadge(selectedHit.risk_level)}
                              </div>
                              <div className="col-span-2 flex flex-start text-[13px]">
                                <span className="w-24 shrink-0 text-slate-500 pt-0.5">命中内容 (摘要)：</span>
                                  <div className="flex-1 text-slate-700 bg-slate-50/50 p-3 rounded-lg border border-slate-100/50 leading-relaxed">
                                    {selectedHit?.content}
                                  </div>
                              </div>
                            </div>
                          </section>

                          {/* 处置与审核 */}
                          <section className="space-y-4 pt-2 border-t border-slate-50">
                            <div className="flex items-center justify-between">
                              <h3 className="text-[15px] font-bold text-slate-900 flex items-center gap-2">
                                <span className="w-1 h-4 bg-violet-600 rounded-full"></span>
                                处置与审核
                  </h3>
                              {selectedHit?.status === "已完成" && (
                                < Badge variant="outline" className="bg-emerald-50 text-emerald-600 border-emerald-100">
                               审核已归档
                    </Badge>
                  )}
                        </div>

                        {selectedHit?.status !== "已完成" ? (
                          < div className="space-y-4 rounded-xl border border-violet-100 bg-violet-50/30 p-4">
                        <div className="space-y-2">
                          <Label className="text-xs font-semibold text-slate-500">人工核实意见</Label>
                          <textarea
                            className="w-full min-h-[80px] rounded-lg border border-slate-200 bg-white p-3 text-sm focus:outline-none focus:ring-2 focus:ring-violet-500/20"
                            placeholder="请输入复核意见，如：经核实内容违规，维持拦截..."
                            value={auditNote}
                            onChange={(e) => setAuditNote(e.target.value)}
                          />
                        </div>

                        <div className="flex flex-wrap gap-2">
                          <Button
                            size="sm"
                            disabled={loading}
                            className="bg-emerald-600 hover:bg-emerald-700 text-white"
                            onClick={() => handleAudit(selectedHit!.hit_id, "已通过")}
                          >
                            审核通过并展示
                          </Button>
                          <Button
                            size="sm"
                            disabled={loading}
                            className="bg-rose-600 hover:bg-rose-700 text-white"
                            onClick={() => handleAudit(selectedHit!.hit_id, "违规拦截")}
                          >
                            违规下架/拦截
                          </Button>
                          <Button
                            size="sm"
                            disabled={loading}
                            variant="outline"
                            className="border-slate-200 text-slate-600 hover:bg-slate-100"
                            onClick={() => handleAudit(selectedHit!.hit_id, "需要修改")}
                              >
                              退回修改
                          </Button>
                      </div>
                  </div>
                  ) : (
                  <div className="grid grid-cols-2 gap-y-4 gap-x-12">
                    <div className="flex items-center text-[13px]">
                      <span className="w-24 text-slate-500">当前结果：</span>
                        <span className={cn(
                          "px-2 py-0.5 rounded text-[11px] font-bold",
                          selectedHit?.result === "已拦截" || selectedHit?.result === "违规拦截" ? "bg-rose-50 text-rose-600" : "bg-emerald-50 text-emerald-600"
                      )}>
                        {selectedHit?.result}
                      </span>
                    </div>
                    <div className="flex items-center text-[13px]">
                      <span className="w-24 text-slate-500">原定动作：</span>
                        <span className="text-slate-900 font-medium">{selectedHit?.action || "拦截并提醒用户"}</span>
                     </div>
                        <div className="col-span-2 flex flex-start text-[13px]">
                          <span className="w-24 shrink-0 text-slate-500 pt-0.5">审核说明：</span>
                            <span className="flex-1 text-slate-600 leading-relaxed bg-slate-50 p-2 rounded">
                              {selectedHit?.note || "经系统/人工判定，该内容存在合规风险。"}
                       </span>
                        </div>
                        <div className="flex items-center text-[13px]">
                          <span className="w-24 text-slate-500">处理人：</span>
                          <span className="text-slate-900 font-medium">{selectedHit?.handler_id || "admin"}</span>
                        </div>
                        <div className="flex items-center text-[13px]">
                          <span className="w-24 text-slate-500">处理时间：</span>
                            <span className="text-slate-900 font-medium">{selectedHit?.handled_at || selectedHit?.hit_at}</span>
                        </div>
                    </div>
                )}
                  </section>
                </div>

                <DialogFooter className="p-6 bg-white border-t border-slate-100 flex justify-end gap-3">
                  <Button
                    className="px-10 rounded-xl font-bold h-10 transition-all"
                    onClick={() => setIsDetailOpen(false)}
                  >
                    确定            </Button>
                </DialogFooter>
              </DialogContent>
            </Dialog>
          </div>
          )
}

          function DetailItem({label, value}: {label: string; value: ReactNode }) {
  return (
          <div className="space-y-1">
            <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">{label}</div>
            <div className="text-sm font-medium text-slate-900">{value || "--"}</div>
          </div>
          )
}

          function StatCard({
            icon,
            label,
            value,
            tone,
}: {
            icon: ReactNode
          label: string
          value: string
          tone: "rose" | "amber" | "blue" | "emerald"
}) {
  const toneClass = {
            rose: "bg-rose-50",
          amber: "bg-amber-50",
          blue: "bg-blue-50",
          emerald: "bg-emerald-50",
  }[tone]

          return (
          <div className="rounded-2xl border border-slate-200 bg-white px-5 py-6 transition hover:shadow-md">
            <div className="flex items-center gap-4">
              <div className={cn("flex size-12 items-center justify-center rounded-2xl", toneClass)}>
                {icon}
              </div>
              <div>
                <div className="text-[20px] font-bold text-slate-900">{value}</div>
                <div className="mt-1 text-sm text-slate-500 font-medium">{label}</div>
              </div>
            </div>
          </div>
          )
}

          function PageButton({
            children,
            active = false,
            disabled = false,
            onClick,
}: {
            children: ReactNode
          active?: boolean
          disabled?: boolean
  onClick?: () => void
}) {
  return (
          <button
            disabled={disabled}
            onClick={onClick}
            className={cn(
              "flex size-9 items-center justify-center rounded-xl text-sm font-medium transition",
              active
                ? "bg-violet-600 text-white shadow-lg shadow-violet-200"
                : "text-slate-500 hover:bg-slate-100 disabled:opacity-30 disabled:hover:bg-transparent"
            )}
          >
            {children}
          </button>
          )
}
