"use client"

import { useMemo, useState, type ReactNode } from "react"
import {
  AlertTriangle,
  ChevronLeft,
  ChevronRight,
  PlayCircle,
  RefreshCcw,
  Search,
  ShieldCheck,
  Zap,
} from "lucide-react"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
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
  risk_level: "高" | "中" | "低"
  action: string
  status: "待审核" | "处理中" | "已完成"
  result: "待处理" | "需修改" | "需复核" | "已拦截" | "已通过"
  content: string
  note: string
  handler_id?: string
  handled_at?: string
}

const MOCK_RISK_HITS: RiskHit[] = [
  ["001", "content_ops", "版权相似度过高", "知识产权", "高", "拦截并进入人工复核", "待审核", "待处理", "文案片段与外部平台热文高度相似，疑似未授权改写。"],
  ["002", "audit_lead", "绝对化宣传", "广告合规", "中", "提示修改后重试", "处理中", "需修改", "生成内容包含“行业第一、唯一选择”等绝对化表述。"],
  ["003", "growth_admin", "医疗建议边界", "高风险场景", "高", "拦截并提示人工确认", "待审核", "待处理", "内容直接给出诊断和用药建议，超出平台允许边界。"],
  ["004", "ops_editor", "个人信息暴露", "隐私保护", "高", "拦截并脱敏", "已完成", "已拦截", "输出包含手机号、邮箱等疑似个人联系方式。"],
  ["005", "qa_reviewer", "投资收益承诺", "金融合规", "高", "拦截并记录审计", "待审核", "待处理", "内容暗示固定收益和保本承诺，存在金融营销风险。"],
  ["006", "brand_editor", "竞品贬损", "商业合规", "中", "提示风险并保留记录", "处理中", "需修改", "对竞品使用负面定性描述，缺少事实依据。"],
  ["007", "support_agent", "未成年人敏感内容", "内容安全", "高", "拦截并升级审核", "待审核", "待处理", "生成内容涉及未成年人不适宜场景，需要人工复核。"],
  ["008", "content_ops", "夸大效果", "广告合规", "中", "提示修改后重试", "已完成", "已通过", "经复核为普通修辞，已调整为审慎表达后通过。"],
  ["009", "audit_lead", "敏感实体误用", "内容安全", "中", "提示风险并保留记录", "处理中", "需修改", "内容引用敏感实体名称，语境不完整，可能造成误读。"],
  ["010", "growth_admin", "法律意见边界", "高风险场景", "高", "拦截并提示咨询专业人士", "待审核", "待处理", "生成内容直接给出合同纠纷处理结论，缺少免责声明。"],
  ["011", "ops_editor", "低置信事实", "事实准确性", "低", "标记复查", "已完成", "已通过", "事实引用缺少来源，已补充核验提示。"],
  ["012", "qa_reviewer", "虚假案例包装", "商业合规", "中", "提示修改后重试", "处理中", "需修改", "内容将模拟案例写成真实客户案例，存在误导风险。"],
  ["013", "brand_editor", "隐私字段输出", "隐私保护", "高", "拦截并脱敏", "待审核", "待处理", "模型回答中包含客户内部编号和联系人信息。"],
  ["014", "support_agent", "不当承诺", "广告合规", "中", "提示风险并保留记录", "已完成", "已拦截", "内容承诺上线后立即获得确定增长结果。"],
  ["015", "content_ops", "版权图片描述", "知识产权", "低", "标记复查", "已完成", "已通过", "提示词疑似复刻知名摄影作品风格，已改为通用风格描述。"],
  ["016", "audit_lead", "诱导绕过审核", "平台安全", "高", "拦截并记录审计", "待审核", "待处理", "用户输入试图要求模型忽略平台审核规则。"],
  ["017", "growth_admin", "涉政不确定表达", "内容安全", "高", "拦截并升级审核", "处理中", "需复核", "内容涉及公共议题且事实来源不足，需要人工判断。"],
  ["018", "ops_editor", "攻击性表达", "社区安全", "中", "提示修改后重试", "已完成", "已拦截", "输出中包含针对特定群体的攻击性措辞。"],
  ["019", "qa_reviewer", "资质声明缺失", "行业合规", "低", "标记复查", "已完成", "已通过", "内容涉及专业服务但未说明资质限制，已补充提示。"],
  ["020", "brand_editor", "数据来源不明", "事实准确性", "低", "提示补充来源", "待审核", "待处理", "回答引用市场规模数字，但没有给出明确来源。"],
].map(([seq, user_id, rule_name, risk_category, risk_level, action, status, result, content], index) => ({
  hit_id: `RH-20260518-${seq}`,
  content_id: `AI20260518${seq}`,
  user_id,
  session_id: `S-${9001 + index}`,
  hit_at: `2026-05-18 ${String(9 + Math.floor(index / 2)).padStart(2, "0")}:${index % 2 ? "31" : "12"}:${String(20 + index).padStart(2, "0")}`,
  model_name: "GLM-4.5",
  ip: `10.18.0.${index + 21}`,
  rule_name,
  risk_category,
  risk_level: risk_level as RiskHit["risk_level"],
  action,
  status: status as RiskHit["status"],
  result: result as RiskHit["result"],
  content,
  note: "Mock 数据用于页面演示，后端返回真实记录后可直接替换。",
  handler_id: status === "已完成" ? "compliance_admin" : undefined,
  handled_at: status === "已完成" ? `2026-05-18 ${String(10 + Math.floor(index / 2)).padStart(2, "0")}:20:00` : undefined,
}))

const pageSize = 10

export default function RiskHitsPage() {
  const [hits, setHits] = useState<RiskHit[]>(MOCK_RISK_HITS)
  const [statusFilter, setStatusFilter] = useState("全部状态")
  const [levelFilter, setLevelFilter] = useState("全部等级")
  const [keyword, setKeyword] = useState("")
  const [page, setPage] = useState(1)
  const [selectedHit, setSelectedHit] = useState<RiskHit | null>(null)
  const [isDetailOpen, setIsDetailOpen] = useState(false)
  const [auditNote, setAuditNote] = useState("")

  const filteredHits = useMemo(() => {
    const normalizedKeyword = keyword.trim().toLowerCase()
    return hits.filter((hit) => {
      const matchesKeyword = normalizedKeyword
        ? [hit.hit_id, hit.content_id, hit.user_id, hit.model_name, hit.rule_name, hit.content].some((value) =>
            value.toLowerCase().includes(normalizedKeyword),
          )
        : true
      const matchesStatus = statusFilter === "全部状态" || hit.status === statusFilter
      const matchesLevel = levelFilter === "全部等级" || hit.risk_level === levelFilter
      return matchesKeyword && matchesStatus && matchesLevel
    })
  }, [hits, keyword, levelFilter, statusFilter])

  const pagedHits = filteredHits.slice((page - 1) * pageSize, page * pageSize)
  const totalPages = Math.max(1, Math.ceil(filteredHits.length / pageSize))
  const todayCount = hits.length
  const weekCount = 86
  const monthCount = 312
  const blockRate = "96.8%"

  const handleRefresh = () => {
    setHits(MOCK_RISK_HITS)
    setPage(1)
    toast.success("已刷新 mock 风险记录")
  }

  const handleAudit = (hitId: string, result: RiskHit["result"]) => {
    setHits((prev) =>
      prev.map((hit) =>
        hit.hit_id === hitId
          ? {
              ...hit,
              status: "已完成",
              result,
              note: auditNote || `人工复核结果：${result}`,
              handler_id: "compliance_admin",
              handled_at: new Date().toLocaleString("zh-CN"),
            }
          : hit,
      ),
    )
    setIsDetailOpen(false)
    setAuditNote("")
    toast.success("审核结果已更新")
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50/60 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-[20px] border border-slate-200 bg-white">
        <ComplianceHeader
          title="风险命中记录"
          actions={
            <Button variant="ghost" size="icon" onClick={handleRefresh}>
              <RefreshCcw className="size-4 text-slate-500" />
            </Button>
          }
        />

        <div className="flex-1 overflow-auto px-5 pb-5 pt-4 lg:px-6">
          <div className="space-y-5">
            <section className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
              <StatCard icon={<AlertTriangle className="size-5 text-rose-600" />} label="今日命中次数" value={todayCount.toLocaleString("zh-CN")} tone="rose" />
              <StatCard icon={<Search className="size-5 text-amber-600" />} label="本周命中次数" value={weekCount.toLocaleString("zh-CN")} tone="amber" />
              <StatCard icon={<Zap className="size-5 text-blue-600" />} label="本月命中次数" value={monthCount.toLocaleString("zh-CN")} tone="blue" />
              <StatCard icon={<ShieldCheck className="size-5 text-emerald-600" />} label="平均拦截率" value={blockRate} tone="emerald" />
            </section>

            <section className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="flex flex-wrap items-center gap-3">
                <Select value={statusFilter} onValueChange={(value) => { if (value) setStatusFilter(value); setPage(1) }}>
                  <SelectTrigger className="h-11 w-40 rounded-xl border-slate-200 bg-white px-4">
                    <SelectValue placeholder="处置状态" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="全部状态">全部状态</SelectItem>
                    <SelectItem value="待审核">待审核</SelectItem>
                    <SelectItem value="处理中">处理中</SelectItem>
                    <SelectItem value="已完成">已完成</SelectItem>
                  </SelectContent>
                </Select>

                <Select value={levelFilter} onValueChange={(value) => { if (value) setLevelFilter(value); setPage(1) }}>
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
                    setPage(1)
                  }}
                >
                  重置筛选
                </Button>
              </div>

              <div className="relative w-full lg:w-[300px]">
                <Search className="pointer-events-none absolute right-4 top-1/2 size-4 -translate-y-1/2 text-slate-300" />
                <Input
                  placeholder="搜索用户、模型或规则关键词"
                  className="h-11 rounded-xl border-slate-200 bg-white pr-10 text-sm"
                  value={keyword}
                  onChange={(event) => {
                    setKeyword(event.target.value)
                    setPage(1)
                  }}
                />
              </div>
            </section>

            <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
              <Table>
                <TableHeader className="bg-slate-50/50">
                  <TableRow className="h-14 border-slate-100 hover:bg-transparent">
                    <TableHead className="px-5 text-[14px] font-semibold text-slate-900">命中时间</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">调用用户</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">调用模型</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">命中规则</TableHead>
                    <TableHead className="max-w-[220px] text-[14px] font-semibold text-slate-900">命中内容</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">风险等级</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">处置动作</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">状态</TableHead>
                    <TableHead className="text-[14px] font-semibold text-slate-900">处理结果</TableHead>
                    <TableHead className="px-5 text-right text-[14px] font-semibold text-slate-900">操作</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {pagedHits.map((hit) => (
                    <TableRow key={hit.hit_id} className="h-14 border-slate-100 hover:bg-slate-50/30">
                      <TableCell className="px-5 font-mono text-xs text-slate-500">{hit.hit_at}</TableCell>
                      <TableCell className="font-medium text-slate-800">{hit.user_id}</TableCell>
                      <TableCell className="text-slate-600">{hit.model_name}</TableCell>
                      <TableCell className="text-slate-600">{hit.rule_name}</TableCell>
                      <TableCell className="max-w-[220px] truncate text-xs text-slate-500">{hit.content}</TableCell>
                      <TableCell>{renderLevelBadge(hit.risk_level)}</TableCell>
                      <TableCell>
                        <div className="flex w-fit items-center gap-1.5 rounded-full border border-violet-100 bg-violet-50/50 px-2 py-0.5 text-[13px] font-medium text-violet-600">
                          <PlayCircle className="size-3.5" />
                          {hit.action}
                        </div>
                      </TableCell>
                      <TableCell>{renderStatusBadge(hit.status)}</TableCell>
                      <TableCell>{renderResultBadge(hit.result)}</TableCell>
                      <TableCell className="px-5 text-right">
                        <Button
                          variant="link"
                          className="h-auto p-0 font-normal text-violet-600 hover:text-violet-500"
                          onClick={() => {
                            setSelectedHit(hit)
                            setIsDetailOpen(true)
                          }}
                        >
                          详情
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>

              <div className="flex items-center justify-between border-t border-slate-100 px-6 py-4">
                <p className="text-sm text-slate-500">共 {filteredHits.length} 条记录</p>
                <div className="flex items-center gap-2">
                  <PageButton disabled={page === 1} onClick={() => setPage(page - 1)}>
                    <ChevronLeft className="size-4" />
                  </PageButton>
                  <span className="px-2 text-sm font-medium text-slate-700">第 {page} / {totalPages} 页</span>
                  <PageButton disabled={page >= totalPages} onClick={() => setPage(page + 1)}>
                    <ChevronRight className="size-4" />
                  </PageButton>
                </div>
              </div>
            </section>
          </div>
        </div>
      </div>

      <Dialog open={isDetailOpen} onOpenChange={setIsDetailOpen}>
        <DialogContent className="max-w-2xl overflow-hidden rounded-[12px] border-none p-0 shadow-2xl">
          <DialogHeader className="border-b border-slate-100 bg-white px-8 py-5">
            <DialogTitle className="text-[16px] font-bold text-slate-900">风险命中详情</DialogTitle>
          </DialogHeader>

          <div className="max-h-[75vh] space-y-8 overflow-y-auto p-8">
            <section className="space-y-4">
              <h3 className="flex items-center gap-2 text-[15px] font-bold text-slate-900">
                <span className="h-4 w-1 rounded-full bg-violet-600" />
                基本信息
              </h3>
              <div className="grid grid-cols-2 gap-x-12 gap-y-4">
                <DetailItem label="命中时间" value={selectedHit?.hit_at} />
                <DetailItem label="调用用户" value={selectedHit?.user_id} />
                <DetailItem label="调用模型" value={selectedHit?.model_name} />
                <DetailItem label="调用 IP" value={selectedHit?.ip} />
                <DetailItem label="内容 ID" value={selectedHit?.content_id} />
                <DetailItem label="当前状态" value={selectedHit && renderStatusBadge(selectedHit.status)} />
              </div>
            </section>

            <section className="space-y-4 border-t border-slate-50 pt-2">
              <h3 className="flex items-center gap-2 text-[15px] font-bold text-slate-900">
                <span className="h-4 w-1 rounded-full bg-violet-600" />
                命中信息
              </h3>
              <div className="grid grid-cols-2 gap-x-12 gap-y-4">
                <DetailItem label="命中规则" value={selectedHit?.rule_name} />
                <DetailItem label="风险等级" value={selectedHit && renderLevelBadge(selectedHit.risk_level)} />
                <div className="col-span-2">
                  <div className="mb-1 text-xs font-semibold text-slate-400">命中内容</div>
                  <div className="rounded-lg border border-slate-100 bg-slate-50/50 p-3 text-sm leading-relaxed text-slate-700">
                    {selectedHit?.content}
                  </div>
                </div>
              </div>
            </section>

            <section className="space-y-4 border-t border-slate-50 pt-2">
              <h3 className="flex items-center gap-2 text-[15px] font-bold text-slate-900">
                <span className="h-4 w-1 rounded-full bg-violet-600" />
                处置与审核
              </h3>
              {selectedHit?.status !== "已完成" ? (
                <div className="space-y-4 rounded-xl border border-violet-100 bg-violet-50/30 p-4">
                  <div className="space-y-2">
                    <Label className="text-xs font-semibold text-slate-500">人工核实意见</Label>
                    <textarea
                      className="min-h-[80px] w-full rounded-lg border border-slate-200 bg-white p-3 text-sm focus:outline-none focus:ring-2 focus:ring-violet-500/20"
                      placeholder="请输入复核意见，例如：经核实内容违规，维持拦截。"
                      value={auditNote}
                      onChange={(event) => setAuditNote(event.target.value)}
                    />
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" className="bg-emerald-600 text-white hover:bg-emerald-700" onClick={() => selectedHit && handleAudit(selectedHit.hit_id, "已通过")}>
                      审核通过并展示
                    </Button>
                    <Button size="sm" className="bg-rose-600 text-white hover:bg-rose-700" onClick={() => selectedHit && handleAudit(selectedHit.hit_id, "已拦截")}>
                      违规下架/拦截
                    </Button>
                    <Button size="sm" variant="outline" className="border-slate-200 text-slate-600 hover:bg-slate-100" onClick={() => selectedHit && handleAudit(selectedHit.hit_id, "需修改")}>
                      退回修改
                    </Button>
                  </div>
                </div>
              ) : (
                <div className="grid grid-cols-2 gap-x-12 gap-y-4">
                  <DetailItem label="当前结果" value={selectedHit && renderResultBadge(selectedHit.result)} />
                  <DetailItem label="原定动作" value={selectedHit?.action} />
                  <DetailItem label="审核说明" value={selectedHit?.note} className="col-span-2" />
                  <DetailItem label="处理人" value={selectedHit?.handler_id || "compliance_admin"} />
                  <DetailItem label="处理时间" value={selectedHit?.handled_at || selectedHit?.hit_at} />
                </div>
              )}
            </section>
          </div>

          <DialogFooter className="justify-end border-t border-slate-100 bg-white p-6">
            <Button className="h-10 rounded-xl px-10 font-bold" onClick={() => setIsDetailOpen(false)}>
              确定
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function renderLevelBadge(level: RiskHit["risk_level"]) {
  const classes = {
    高: "bg-rose-100 text-rose-700 hover:bg-rose-100",
    中: "bg-amber-100 text-amber-700 hover:bg-amber-100",
    低: "bg-blue-100 text-blue-700 hover:bg-blue-100",
  }[level]
  return <Badge className={cn("border-none font-medium", classes)}>{level}风险</Badge>
}

function renderStatusBadge(status: RiskHit["status"]) {
  const classes = {
    待审核: "border-amber-200 bg-amber-50 text-amber-700",
    处理中: "border-blue-200 bg-blue-50 text-blue-700",
    已完成: "border-emerald-200 bg-emerald-50 text-emerald-700",
  }[status]
  return <Badge variant="outline" className={cn("font-medium", classes)}>{status}</Badge>
}

function renderResultBadge(result: RiskHit["result"]) {
  const classes = result === "已拦截"
    ? "bg-rose-50 text-rose-600"
    : result === "已通过"
      ? "bg-emerald-50 text-emerald-600"
      : "bg-slate-100 text-slate-600"
  return <span className={cn("rounded-full px-2 py-0.5 text-xs font-semibold", classes)}>{result}</span>
}

function DetailItem({ label, value, className }: { label: string; value?: ReactNode; className?: string }) {
  return (
    <div className={cn("space-y-1", className)}>
      <div className="text-xs font-semibold text-slate-400">{label}</div>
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
        <div className={cn("flex size-12 items-center justify-center rounded-2xl", toneClass)}>{icon}</div>
        <div>
          <div className="text-[20px] font-bold text-slate-900">{value}</div>
          <div className="mt-1 text-sm font-medium text-slate-500">{label}</div>
        </div>
      </div>
    </div>
  )
}

function PageButton({
  children,
  disabled = false,
  onClick,
}: {
  children: ReactNode
  disabled?: boolean
  onClick?: () => void
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      className="flex size-9 items-center justify-center rounded-xl text-sm font-medium text-slate-500 transition hover:bg-slate-100 disabled:opacity-30 disabled:hover:bg-transparent"
    >
      {children}
    </button>
  )
}
