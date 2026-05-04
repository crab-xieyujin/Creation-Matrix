"use client"

import { useState } from "react"
import {
  Search,
  Clock,
  ShieldCheck,
  Zap,
  ClipboardCheck,
  Layout,
  Trash2,
  ShieldAlert,
  RefreshCw,
  ChevronLeft,
  ChevronRight,
  FileText,
  Activity,
  UserCheck
} from "lucide-react"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow
} from "@/components/ui/table"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "@/components/ui/dialog"
import { cn } from "@/lib/utils"

// 模拟数据 - 修正业务逻辑状态
const INITIAL_TRACES = [
  { id: "AI202604240001", time: "2026-04-24 09:42:18", model: "GPT-4o", user: "user_dev_01", security: "通过", status: "展示中" },
  { id: "AI202604240002", time: "2026-04-24 10:15:22", model: "Doubao-Pro", user: "user_dev_05", security: "通过", status: "展示中" },
  { id: "AI202604240003", time: "2026-04-24 11:30:05", model: "Doubao-Pro", user: "user_dev_03", security: "高风险", status: "已下架" },
  { id: "AI202604240004", time: "2026-04-24 13:12:44", model: "Doubao-Lite", user: "user_dev_09", security: "通过", status: "展示中" },
  { id: "AI202604240005", time: "2026-04-24 14:05:11", model: "GPT-4o", user: "user_dev_02", security: "通过", status: "展示中" },
  { id: "AI202604240006", time: "2026-04-24 15:22:33", model: "GPT-3.5", user: "user_dev_04", security: "通过", status: "已下架" },
  { id: "AI202604240007", time: "2026-04-24 16:40:19", model: "Doubao-Pro", user: "user_dev_01", security: "通过", status: "展示中" },
  { id: "AI202604240008", time: "2026-04-24 17:55:00", model: "GPT-4o", user: "user_dev_07", security: "通过", status: "展示中" },
]

export default function TracePage() {
  const [keyword, setKeyword] = useState("")
  const [loading, setLoading] = useState(false)
  const [traces, setTraces] = useState(INITIAL_TRACES)
  const [selectedTrace, setSelectedTrace] = useState<any>(null)
  const [isDetailOpen, setIsDetailOpen] = useState(false)

  const handleRefresh = () => {
    setLoading(true)
    setTimeout(() => setLoading(false), 600)
  }

  const openDetail = (trace: any) => {
    setSelectedTrace(trace)
    setIsDetailOpen(true)
  }

  const handleTakedown = () => {
    if (!selectedTrace) return

    setTraces(prev => prev.map(t => t.id === selectedTrace.id ? { ...t, status: "已下架" } : t))
    setSelectedTrace((prev: any) => ({ ...prev, status: "已下架" }))

    import("sonner").then(({ toast }) => {
      toast.success("内容已下架", {
        description: `内容编号 ${selectedTrace.id} 已进入下架状态。`
      })
    })

    setIsDetailOpen(false)
  }

  const handleBlockAccount = () => {
    if (!selectedTrace) return

    import("sonner").then(({ toast }) => {
      toast.warning("\u8d26\u53f7\u7ba1\u63a7\u751f\u6548", {
        description: `\u7528\u6237 ${selectedTrace.user} \u5df2\u88ab\u7981\u7528 2 \u5c0f\u65f6\u3002`
      })
    })

    setIsDetailOpen(false)
  }
  return (
    <div className="flex min-h-screen flex-col bg-slate-50/60 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-[20px] border border-slate-200 bg-white">
        <ComplianceHeader
          title="内容溯源查询"
          actions={
            <Button variant="ghost" size="icon" onClick={handleRefresh} disabled={loading}>
              <RefreshCw className={cn("size-4 text-slate-500", loading && "animate-spin")} />
            </Button>
          }
        />

        <div className="flex-1 overflow-auto px-5 pb-5 pt-4 lg:px-6">
          <div className="space-y-5">
            {/* StatCards */}
            <section className="grid gap-4 lg:grid-cols-4">
              <StatCard
                icon={<FileText className="size-5 text-violet-600" />}
                label="总生成记录"
                value="12,408"
                tone="violet"
              />
              <StatCard
                icon={<Activity className="size-5 text-emerald-600" />}
                label="已通过内容"
                value="11,892"
                tone="emerald"
              />
              <StatCard
                icon={<ShieldAlert className="size-5 text-rose-600" />}
                label="风险命中内容"
                value="456"
                tone="rose"
              />
              <StatCard
                icon={<UserCheck className="size-5 text-blue-600" />}
                label="人工复核内容"
                value="162"
                tone="blue"
              />
            </section>

            {/* Filter Bar */}
            <section className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="flex items-center gap-3">
                <h2 className="text-sm font-semibold text-slate-900">内容溯源记录</h2>
                <Badge variant="outline" className="bg-slate-50 text-slate-500 border-slate-200">实时更新</Badge>
              </div>

              <div className="relative w-full lg:w-[300px]">
                <Search className="pointer-events-none absolute right-4 top-1/2 size-4 -translate-y-1/2 text-slate-300" />
                <Input
                  placeholder="搜索内容编号、用户或模型"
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
                    <TableHead className="px-5 text-[14px] font-semibold text-slate-900">内容编号</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">生成时间</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">模型名称</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">用户</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">安全状态</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">展示状态</TableHead>
                    <TableHead className="text-right px-5 text-[14px] font-semibold text-slate-900">操作</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {traces.map((trace) => (
                    <TableRow key={trace.id} className="h-14 border-slate-100 hover:bg-slate-50/30">
                      <TableCell className="px-5 font-mono text-xs font-bold text-slate-900">{trace.id}</TableCell>
                      <TableCell className="text-slate-500 text-xs">{trace.time}</TableCell>
                      <TableCell className="text-slate-700">{trace.user}</TableCell>
                      <TableCell className="text-slate-600">{trace.model}</TableCell>
                      <TableCell>
                        <Badge variant="outline" className={cn(
                          "px-2 py-0.5 rounded-full text-[10px]",
                          trace.security === "通过" ? "bg-emerald-50 text-emerald-600 border-emerald-100" : "bg-rose-50 text-rose-600 border-rose-100"
                        )}>
                          {trace.security}
                        </Badge>
                      </TableCell>
                      <TableCell>
                        <span className={cn(
                          "inline-flex items-center gap-1.5 text-xs font-medium",
                          trace.status === "展示中" ? "text-emerald-600" :
                            trace.status === "已下架" ? "text-slate-400" : "text-rose-600"
                        )}>
                          <span className={cn("size-1.5 rounded-full",
                            trace.status === "展示中" ? "bg-emerald-500" :
                              trace.status === "已下架" ? "bg-slate-300" : "bg-rose-500"
                          )} />
                          {trace.status}
                        </span>
                      </TableCell>
                      <TableCell className="text-right px-5">
                        <Button
                          variant="link"
                          className="text-violet-600 hover:text-violet-500 h-auto p-0 font-medium"
                          onClick={() => openDetail(trace)}
                        >
                          查看详情
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>

              {/* Pagination */}
              <div className="flex items-center justify-between border-t border-slate-100 px-6 py-4">
                <p className="text-sm text-slate-500">共 12,408 条记录</p>
                <div className="flex items-center gap-2">
                  <Button variant="ghost" size="icon" className="size-8 rounded-lg" disabled>
                    <ChevronLeft className="size-4" />
                  </Button>
                  <Button variant="outline" size="sm" className="h-8 w-8 p-0 rounded-lg bg-violet-600 text-white border-violet-600 shadow-sm">1</Button>
                  <Button variant="ghost" size="sm" className="h-8 w-8 p-0 rounded-lg">2</Button>
                  <Button variant="ghost" size="sm" className="h-8 w-8 p-0 rounded-lg">3</Button>
                  <Button variant="ghost" size="icon" className="size-8 rounded-lg">
                    <ChevronRight className="size-4" />
                  </Button>
                </div>
              </div>
            </section>
          </div>
        </div>
      </div>

      {/* Detail Dialog - 左右结构重构 */}
      <Dialog open={isDetailOpen} onOpenChange={setIsDetailOpen}>
        <DialogContent className="max-w-5xl border-none p-0 overflow-hidden rounded-[20px] shadow-2xl">
          <DialogHeader className="px-8 py-5 bg-white border-b border-slate-100 flex flex-row items-center justify-between space-y-0">
            <DialogTitle className="text-[17px] font-bold text-slate-900">内容溯源详情</DialogTitle>
          </DialogHeader>

          <div className="grid grid-cols-1 lg:grid-cols-2 divide-x divide-slate-100">
            {/* 左侧：快照与处置 */}
            <div className="p-8 space-y-8 bg-slate-50/30">
              {/* 1. 内容快照 */}
              <section className="space-y-4">
                <div className="flex items-center justify-between">
                  <h3 className="text-[15px] font-bold text-slate-900 flex items-center gap-2">
                    <span className="w-1 h-4 bg-violet-600 rounded-full"></span>
                    生成内容摘要
                  </h3>
                  <Badge className="bg-slate-900 text-white px-2 py-0.5">{selectedTrace?.id}</Badge>
                </div>
                <div className="p-6 rounded-2xl bg-white border border-slate-100 shadow-sm text-sm leading-relaxed text-slate-700 min-h-[200px]">
                  <h4 className="font-bold text-slate-900 mb-2">AI 产业热点解读：从工具效率走向治理能力</h4>
                  随着大语言模型技术的深入应用，人工智能产业正经历从追求单纯的效率向构建完善的治理能力转型的关键阶段。备案合规、内容安全与算法透明度已成为衡量企业实力的核心指标。
                  <br /><br />
                  通过建立全链路溯源系统，平台不仅能实时拦截风险内容，更能通过人工复核与多维度审计确保输出的每一条信息都符合监管要求...
                </div>
              </section>

              {/* 2. 应急管控 */}
              <section className="space-y-4">
                <div className="rounded-2xl border border-rose-200 bg-white p-6 shadow-sm">
                  <div className="flex items-center gap-2 text-rose-600 font-bold mb-2">
                    <ShieldAlert className="size-5" />
                    风险处置建议
                  </div>
                  <p className="text-xs text-slate-500 mb-5 leading-relaxed">
                    命中风险时可执行下架或账号管控。
                  </p>
                  <div className="grid grid-cols-2 gap-3">
                    <Button
                      variant="destructive"
                      className="bg-rose-600 hover:bg-rose-700 text-white font-bold h-11 border-none"
                      onClick={handleTakedown}
                      disabled={selectedTrace?.status === "已下架"}
                    >
                      <Trash2 className="size-4 mr-2" />
                      {selectedTrace?.status === "已下架" ? "已下架" : "下架内容"}
                    </Button>
                    <Button
                      variant="outline"
                      className="border-slate-200 text-slate-700 hover:bg-slate-50 h-11 bg-white"
                      onClick={handleBlockAccount}
                    >
                      屏蔽账号
                    </Button>
                  </div>
                </div>
              </section>
            </div>

            {/* 右侧：溯源时间轴 */}
            <div className="p-8 space-y-6">
              <h3 className="text-[15px] font-bold text-slate-900 flex items-center gap-2">
                <span className="w-1 h-4 bg-violet-600 rounded-full"></span>
                审计链路
              </h3>
              <div className="relative space-y-0 pb-4 mt-8">
                <div className="absolute left-[17px] top-2 bottom-0 w-0.5 bg-slate-100" />

                <TraceNode
                  icon={<ShieldCheck className="size-3.5" />}
                  title="输入侧审核"
                  time="2026-04-24 09:42:10"
                  status="通过"
                  description="未命中高风险规则"
                />

                <TraceNode
                  icon={<Zap className="size-3.5" />}
                  title="模型调用"
                  time="2026-04-24 09:42:11"
                  status="已通过"
                  description={`模型名称: ${selectedTrace?.model}, 平均耗时: 1,240ms`}
                />

                <TraceNode
                  icon={<ShieldCheck className="size-3.5" />}
                  title="输出侧复核"
                  time="2026-04-24 09:42:17"
                  status={selectedTrace?.security || "通过"}
                  description="内容安全风险分值低于 0.02，安全状态通过。"
                />

                <TraceNode
                  icon={<ClipboardCheck className="size-3.5" />}
                  title="结果展示记录"
                  time={selectedTrace?.time || ""}
                  status={selectedTrace?.status || "展示中"}
                  description="内容已生成并在前台展示，保留审计记录。"
                  isLast
                />
              </div>
            </div>
          </div>

          <DialogFooter className="p-6 bg-white border-t border-slate-100 flex justify-end">
            <Button
              className="px-12 rounded-xl font-bold h-11 bg-violet-600 hover:bg-violet-700 text-white"
              onClick={() => setIsDetailOpen(false)}
            >
              关闭
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function StatCard({ icon, label, value, tone }: { icon: any, label: string, value: string, tone: string }) {
  const tones: any = {
    violet: "bg-violet-50 text-violet-600",
    emerald: "bg-emerald-50 text-emerald-600",
    rose: "bg-rose-50 text-rose-600",
    blue: "bg-blue-50 text-blue-600"
  }
  return (
    <div className="rounded-2xl border border-slate-200 bg-white px-5 py-6">
      <div className="flex items-center gap-4">
        <div className={cn("flex size-12 items-center justify-center rounded-full", tones[tone])}>
          {icon}
        </div>
        <div>
          <div className="text-[17px] font-bold text-slate-900">{value}</div>
          <div className="mt-1 text-sm text-slate-500 font-medium">{label}</div>
        </div>
      </div>
    </div>
  )
}

function TraceNode({ icon, title, time, status, description, isLast = false }: any) {
  return (
    <div className="relative pl-10 pb-8">
      <div className="absolute left-0 top-1 size-9 rounded-full bg-white border-2 border-slate-100 flex items-center justify-center z-10 text-slate-500">
        {icon}
      </div>
      <div className="space-y-1">
        <div className="flex items-center justify-between">
          <h4 className="text-[14px] font-bold text-slate-900">{title}</h4>
          <span className="text-[11px] font-mono text-slate-400">{time}</span>
        </div>
        <div className="flex items-center gap-2 mb-1">
          <Badge variant="outline" className={cn(
            "h-5 px-1.5 text-[10px]",
            status === "通过" || status === "已通过" || status === "展示中" ? "bg-emerald-50 text-emerald-600 border-emerald-100" : "bg-rose-50 text-rose-600 border-rose-100"
          )}>
            {status}
          </Badge>
        </div>
        <p className="text-xs text-slate-500 leading-relaxed">
          {description}
        </p>
      </div>
    </div>
  )
}
