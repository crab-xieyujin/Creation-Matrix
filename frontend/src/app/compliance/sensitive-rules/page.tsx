"use client"

import { useCallback, useEffect, useState } from "react"
import type { ReactNode } from "react"
import axios from "axios"
import {
  Check,
  ChevronLeft,
  ChevronRight,
  Clock3,
  PauseCircle,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  X,
} from "lucide-react"
import { toast } from "sonner"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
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
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"

import { cn } from "@/lib/utils"

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8081"

type SensitiveRule = {
  rule_id: string
  keyword: string
  category: string
  risk_level: string
  action: string
  status: string
  match_mode?: string
  note?: string
  updated_by: string
  updated_at: string
}

type SensitiveRulesPageResponse = {
  items: SensitiveRule[]
  total: number
  total_all: number
  enabled_count: number
  disabled_count: number
  last_updated: string
  page: number
  page_size: number
}

type RuleForm = {
  category: string
  keywords: string
  match_mode: string
  status: string
  note: string
  updated_by: string
}

const defaultForm: RuleForm = {
  category: "",
  keywords: "",
  match_mode: "精确匹配",
  status: "启用",
  note: "",
  updated_by: "admin",
}

const categoryOptions = [
  "政治",
  "暴力恐怖",
  "色情低俗",
  "违法犯罪",
  "低俗辱骂",
  "虚假信息",
  "个人信息",
  "其他问题",
]
const matchOptions = ["精确匹配", "模糊匹配", "正则匹配"]
const pageSizeOptions = [10, 20, 50]

export default function SensitiveRulesPage() {
  const [rules, setRules] = useState<SensitiveRule[]>([])
  const [loading, setLoading] = useState(false)
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [isSaving, setIsSaving] = useState(false)
  const [dialogTab, setDialogTab] = useState("manual")
  const [statusFilter, setStatusFilter] = useState("全部状态")
  const [keyword, setKeyword] = useState("")
  const [debouncedKeyword, setDebouncedKeyword] = useState("")
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(10)
  const [totalFiltered, setTotalFiltered] = useState(0)
  const [totalCount, setTotalCount] = useState(0)
  const [enabledCount, setEnabledCount] = useState(0)
  const [disabledCount, setDisabledCount] = useState(0)
  const [lastUpdated, setLastUpdated] = useState("--")
  const [selectedIds, setSelectedIds] = useState<string[]>([])
  const [editingRule, setEditingRule] = useState<SensitiveRule | null>(null)
  const [jsonPayload, setJsonPayload] = useState("")
  const [form, setForm] = useState<RuleForm>(defaultForm)

  const fetchRules = useCallback(async () => {
    setLoading(true)
    try {
      const response = await axios.get<SensitiveRulesPageResponse>(
        `${API_BASE}/api/compliance/sensitive-rules-page`,
        {
          params: {
            page,
            page_size: pageSize,
            keyword: debouncedKeyword,
            status: mapStatusFilterToApi(statusFilter),
          },
          timeout: 15000,
        }
      )
      setRules(response.data.items)
      setTotalFiltered(response.data.total)
      setTotalCount(response.data.total_all)
      setEnabledCount(response.data.enabled_count)
      setDisabledCount(response.data.disabled_count)
      setLastUpdated(response.data.last_updated || "--")
      setSelectedIds([])
    } catch {
      toast.error("敏感词数据加载失败")
    } finally {
      setLoading(false)
    }
  }, [debouncedKeyword, page, pageSize, statusFilter])

  useEffect(() => {
    const timer = window.setTimeout(() => setDebouncedKeyword(keyword.trim()), 300)
    return () => window.clearTimeout(timer)
  }, [keyword])

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchRules()
    }, 0)
    return () => window.clearTimeout(timer)
  }, [fetchRules])

  const totalPages = Math.max(1, Math.ceil(totalFiltered / pageSize))
  const currentPage = Math.min(page, totalPages)
  const pagedRules = rules
  const allVisibleSelected =
    pagedRules.length > 0 && pagedRules.every((rule) => selectedIds.includes(rule.rule_id))
  const visiblePages = buildVisiblePages(currentPage, totalPages)

  function openCreateDialog() {
    setEditingRule(null)
    setDialogTab("manual")
    setForm(defaultForm)
    setJsonPayload("")
    setIsDialogOpen(true)
  }

  function openEditDialog(rule: SensitiveRule) {
    setEditingRule(rule)
    setDialogTab("manual")
    setForm({
      category: rule.category,
      keywords: rule.keyword,
      match_mode: rule.match_mode || "精确匹配",
      status: normalizeStatus(rule.status),
      note: rule.note || "",
      updated_by: rule.updated_by || "admin",
    })
    setJsonPayload("")
    setIsDialogOpen(true)
  }

  async function createOneRule(ruleKeyword: string) {
    await axios.post(`${API_BASE}/api/compliance/sensitive-rules`, {
      keyword: ruleKeyword,
      category: form.category,
      risk_level: mapCategoryToRisk(form.category),
      action: mapMatchModeToAction(form.match_mode),
      status: normalizeStatus(form.status),
      match_mode: form.match_mode,
      note: form.note,
      updated_by: form.updated_by,
    })
  }

  async function handleSave() {
    setIsSaving(true)
    try {
      if (dialogTab === "json") {
        const payload = JSON.parse(jsonPayload || "[]") as Array<Record<string, string>>
        if (!Array.isArray(payload) || payload.length === 0) {
          throw new Error("empty-json")
        }

        for (const item of payload) {
          await axios.post(`${API_BASE}/api/compliance/sensitive-rules`, {
            keyword: item.keyword || item.word,
            category: item.category || "其他问题",
            risk_level: item.risk_level || mapCategoryToRisk(item.category || "其他问题"),
            action: item.action || mapMatchModeToAction(item.match_mode || "精确匹配"),
            status: normalizeStatus(item.status || "启用"),
            match_mode: item.match_mode || "精确匹配",
            note: item.note || "",
            updated_by: item.updated_by || "admin",
          })
        }
      } else if (editingRule) {
        await axios.put(`${API_BASE}/api/compliance/sensitive-rules/${editingRule.rule_id}`, {
          keyword: form.keywords.trim(),
          category: form.category,
          risk_level: mapCategoryToRisk(form.category),
          action: mapMatchModeToAction(form.match_mode),
          status: normalizeStatus(form.status),
          match_mode: form.match_mode,
          note: form.note,
          updated_by: form.updated_by,
        })
      } else {
        const keywords = form.keywords
          .split("\n")
          .map((item) => item.trim())
          .filter(Boolean)

        if (keywords.length === 0) {
          throw new Error("empty-keyword")
        }

        for (const item of keywords) {
          await createOneRule(item)
        }
      }

      toast.success(editingRule ? "规则已更新" : "规则已创建")
      setIsDialogOpen(false)
      await fetchRules()
    } catch {
      toast.error("保存失败，请检查输入")
    } finally {
      setIsSaving(false)
    }
  }

  async function handleToggleStatus(rule: SensitiveRule) {
    const nextStatus = normalizeStatus(rule.status) === "启用" ? "停用" : "启用"
    try {
      await axios.put(`${API_BASE}/api/compliance/sensitive-rules/${rule.rule_id}`, {
        keyword: rule.keyword,
        category: rule.category,
        risk_level: rule.risk_level,
        action: rule.action,
        status: nextStatus,
        match_mode: rule.match_mode || "精确匹配",
        note: rule.note || "",
        updated_by: "admin",
      })
      toast.success(nextStatus === "启用" ? "已启用" : "已停用")
      await fetchRules()
    } catch {
      toast.error("状态更新失败")
    }
  }

  async function handleDelete(rule: SensitiveRule) {
    try {
      await axios.delete(`${API_BASE}/api/compliance/sensitive-rules/${rule.rule_id}?updated_by=admin`)
      toast.success("已删除")
      await fetchRules()
    } catch {
      toast.error("删除失败")
    }
  }

  function toggleSelectAll(checked: boolean | "indeterminate") {
    if (!checked) {
      setSelectedIds((current) =>
        current.filter((id) => !pagedRules.some((rule) => rule.rule_id === id))
      )
      return
    }
    setSelectedIds((current) =>
      Array.from(new Set([...current, ...pagedRules.map((rule) => rule.rule_id)]))
    )
  }

  function toggleSelectOne(ruleId: string, checked: boolean | "indeterminate") {
    if (checked) {
      setSelectedIds((current) => Array.from(new Set([...current, ruleId])))
      return
    }
    setSelectedIds((current) => current.filter((id) => id !== ruleId))
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50/60 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-[20px] border border-slate-200 bg-white">
        <ComplianceHeader
          title="敏感词规则管理"
          actions={
            <Button
              onClick={() => void fetchRules()}
              variant="ghost"
              size="icon-sm"
              className="text-slate-500"
            >
              <RefreshCw className={cn("size-4", loading && "animate-spin")} />
            </Button>
          }
        />

        <div className="flex-1 overflow-auto px-5 pb-5 pt-4 lg:px-6">
          <div className="space-y-5">
            <section className="grid gap-4 lg:grid-cols-4">
              <StatCard
                icon={<ShieldAlert className="size-5 text-violet-600" />}
                label="敏感词总量"
                value={totalCount.toLocaleString("zh-CN")}
                tone="violet"
              />
              <StatCard
                icon={<Check className="size-5 text-emerald-600" />}
                label="已启用"
                value={enabledCount.toLocaleString("zh-CN")}
                tone="emerald"
              />
              <StatCard
                icon={<PauseCircle className="size-5 text-orange-500" />}
                label="已停用"
                value={disabledCount.toLocaleString("zh-CN")}
                tone="orange"
              />
              <StatCard
                icon={<Clock3 className="size-5 text-blue-600" />}
                label="最近更新时间"
                value={lastUpdated}
                tone="blue"
              />
            </section>

            <section className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                <Button
                  onClick={openCreateDialog}
                  className="rounded-xl gap-2 h-11 px-6 text-sm font-medium transition-all"
                >
                  <Plus className="size-4" />
                  新增敏感词规则
                </Button>
                <Select
                  value={statusFilter}
                  onValueChange={(value) => {
                    setStatusFilter(value ?? "全部状态")
                    setPage(1)
                  }}
                >
                  <SelectTrigger className="h-11 w-full rounded-xl border-slate-200 bg-white px-4 sm:w-44">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="全部状态">全部状态</SelectItem>
                    <SelectItem value="启用">已启用</SelectItem>
                    <SelectItem value="停用">已停用</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="relative w-full lg:w-[270px]">
                <Search className="pointer-events-none absolute right-4 top-1/2 size-4 -translate-y-1/2 text-slate-300" />
                <Input
                  value={keyword}
                  onChange={(event) => {
                    setKeyword(event.target.value)
                    setPage(1)
                  }}
                  placeholder="请输入关键词或分类"
                  className="h-11 rounded-xl border-slate-200 bg-white pr-10 text-sm"
                />
              </div>
            </section>

            <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
              <Table>
                <TableHeader>
                  <TableRow className="h-14 border-slate-100 hover:bg-transparent">
                    <TableHead className="w-12 px-5">
                      <Checkbox
                        checked={allVisibleSelected}
                        onCheckedChange={toggleSelectAll}
                      />
                    </TableHead>
                    <TableHead className="text-[15px] font-semibold text-slate-900">
                      敏感词
                    </TableHead>
                    <TableHead className="text-[15px] font-semibold text-slate-900">
                      分类
                    </TableHead>
                    <TableHead className="text-[15px] font-semibold text-slate-900">
                      状态
                    </TableHead>
                    <TableHead className="text-[15px] font-semibold text-slate-900">
                      匹配方式
                    </TableHead>
                    <TableHead className="text-[15px] font-semibold text-slate-900">
                      更新时间
                    </TableHead>
                    <TableHead className="text-center text-[15px] font-semibold text-slate-900">
                      操作
                    </TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {pagedRules.map((rule) => (
                    <TableRow key={rule.rule_id} className="h-14 border-slate-100">
                      <TableCell className="px-5">
                        <Checkbox
                          checked={selectedIds.includes(rule.rule_id)}
                          onCheckedChange={(checked) =>
                            toggleSelectOne(rule.rule_id, checked)
                          }
                        />
                      </TableCell>
                      <TableCell className="max-w-[280px] whitespace-normal font-medium text-slate-800">
                        {rule.keyword}
                      </TableCell>
                      <TableCell>{renderCategoryBadge(rule.category)}</TableCell>
                      <TableCell>{renderStatus(rule.status)}</TableCell>
                      <TableCell className="text-slate-700">
                        {rule.match_mode || "精确匹配"}
                      </TableCell>
                      <TableCell className="text-slate-700">{rule.updated_at}</TableCell>
                      <TableCell className="text-center">
                        <div className="flex items-center justify-center gap-4 text-[15px] font-medium">
                          <button
                            type="button"
                            className="text-violet-600 transition hover:text-violet-500"
                            onClick={() => openEditDialog(rule)}
                          >
                            编辑
                          </button>
                          <button
                            type="button"
                            className={cn(
                              "transition",
                              normalizeStatus(rule.status) === "启用"
                                ? "text-amber-600 hover:text-amber-500"
                                : "text-emerald-600 hover:text-emerald-500"
                            )}
                            onClick={() => void handleToggleStatus(rule)}
                          >
                            {normalizeStatus(rule.status) === "启用" ? "停用" : "启用"}
                          </button>
                          <button
                            type="button"
                            className="text-rose-600 transition hover:text-rose-500"
                            onClick={() => void handleDelete(rule)}
                          >
                            删除
                          </button>
                        </div>
                      </TableCell>
                    </TableRow>
                  ))}
                  {pagedRules.length === 0 ? (
                    <TableRow className="hover:bg-transparent">
                      <TableCell colSpan={7} className="h-28 text-center text-sm text-slate-500">
                        暂无符合条件的敏感词规则
                      </TableCell>
                    </TableRow>
                  ) : null}
                </TableBody>
              </Table>

              <div className="flex flex-col gap-4 border-t border-slate-100 px-6 py-4 lg:flex-row lg:items-center lg:justify-between">
                <div className="text-[15px] text-slate-500">
                  共 {totalFiltered.toLocaleString("zh-CN")} 条
                </div>
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                  <div className="flex items-center gap-2">
                    <PageButton
                      disabled={currentPage === 1}
                      onClick={() => setPage((value) => Math.max(1, value - 1))}
                    >
                      <ChevronLeft className="size-4" />
                    </PageButton>
                    {visiblePages.map((item, index) =>
                      item === "ellipsis" ? (
                        <span key={`ellipsis-${index}`} className="px-2 text-slate-400">
                          ...
                        </span>
                      ) : (
                        <PageButton
                          key={item}
                          active={item === currentPage}
                          onClick={() => setPage(item)}
                        >
                          {item}
                        </PageButton>
                      )
                    )}
                    <PageButton
                      disabled={currentPage === totalPages}
                      onClick={() => setPage((value) => Math.min(totalPages, value + 1))}
                    >
                      <ChevronRight className="size-4" />
                    </PageButton>
                  </div>

                  <Select
                    value={String(pageSize)}
                    onValueChange={(value) => {
                      setPageSize(Number(value))
                      setPage(1)
                    }}
                  >
                    <SelectTrigger className="h-10 w-[110px] rounded-xl border-slate-200 bg-white">
                      <SelectValue />
                    </SelectTrigger>
                    <SelectContent>
                      {pageSizeOptions.map((item) => (
                        <SelectItem key={item} value={String(item)}>
                          {item} 条/页
                        </SelectItem>
                      ))}
                    </SelectContent>
                  </Select>
                </div>
              </div>
            </section>
          </div>
        </div>
      </div>

      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="max-w-[500px] gap-0 overflow-hidden rounded-[22px] border-slate-200 p-0 [&>button]:hidden">
          <DialogHeader className="border-b border-slate-100 px-6 py-5 text-left">
            <DialogTitle className="text-[18px] font-semibold text-slate-900">
              {editingRule ? "编辑敏感词规则" : "新增敏感词规则"}
            </DialogTitle>
          </DialogHeader>
          <button
            type="button"
            onClick={() => setIsDialogOpen(false)}
            className="absolute right-5 top-5 text-slate-500 transition hover:text-slate-900"
          >
            <X className="size-5" />
          </button>

          <Tabs value={dialogTab} onValueChange={setDialogTab} className="gap-0">
            <TabsList
              variant="line"
              className="mx-6 mt-4 w-[calc(100%-48px)] justify-start border-b border-slate-100 p-0"
            >
              <TabsTrigger
                value="manual"
                className="h-11 rounded-none px-10 text-[15px] data-active:text-violet-600 after:bg-violet-600"
              >
                手动录入
              </TabsTrigger>
              <TabsTrigger
                value="json"
                className="h-11 rounded-none px-10 text-[15px] data-active:text-violet-600 after:bg-violet-600"
              >
                JSON 导入
              </TabsTrigger>
            </TabsList>

            <TabsContent value="manual" className="px-6 pb-6 pt-4">
              <div className="space-y-4">
                <Field label="分类" required>
                  <select
                    value={form.category}
                    onChange={(event) =>
                      setForm((current) => ({ ...current, category: event.target.value }))
                    }
                    className="h-11 w-full rounded-xl border border-slate-200 bg-white px-4 text-sm text-slate-700 outline-none transition focus:border-violet-300 focus:ring-4 focus:ring-violet-500/10"
                  >
                    <option value="">请选择分类</option>
                    {categoryOptions.map((item) => (
                      <option key={item} value={item}>
                        {item}
                      </option>
                    ))}
                  </select>
                </Field>

                <Field label="规则关键词" required>
                  <div className="space-y-2">
                    <textarea
                      value={form.keywords}
                      onChange={(event) =>
                        setForm((current) => ({ ...current, keywords: event.target.value }))
                      }
                      placeholder="请输入关键词，多个词换行分隔"
                      className="min-h-[132px] w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-700 outline-none transition focus:border-violet-300 focus:ring-4 focus:ring-violet-500/10"
                    />
                    <div className="text-right text-xs text-slate-400">
                      {form.keywords.length} / 5000
                    </div>
                  </div>
                </Field>

                <Field label="匹配方式">
                  <RadioGroup
                    value={form.match_mode}
                    options={matchOptions}
                    onChange={(value) =>
                      setForm((current) => ({ ...current, match_mode: value }))
                    }
                  />
                </Field>

                <Field label="状态">
                  <RadioGroup
                    value={form.status}
                    options={["启用", "停用"]}
                    onChange={(value) => setForm((current) => ({ ...current, status: value }))}
                  />
                </Field>

                <Field label="备注说明（选填）">
                  <div className="space-y-2">
                    <textarea
                      value={form.note}
                      onChange={(event) =>
                        setForm((current) => ({
                          ...current,
                          note: event.target.value.slice(0, 200),
                        }))
                      }
                      placeholder="请输入备注"
                      className="min-h-[56px] w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-700 outline-none transition focus:border-violet-300 focus:ring-4 focus:ring-violet-500/10"
                    />
                    <div className="text-right text-xs text-slate-400">
                      {form.note.length} / 200
                    </div>
                  </div>
                </Field>
              </div>
            </TabsContent>

            <TabsContent value="json" className="px-6 pb-6 pt-4">
              <div className="space-y-3">
                <Label className="text-sm font-medium text-slate-800">JSON 内容</Label>
                <textarea
                  value={jsonPayload}
                  onChange={(event) => setJsonPayload(event.target.value)}
                  placeholder='请输入 JSON 数组，例如：[{"keyword":"示例词","category":"政治","match_mode":"精确匹配"}]'
                  className="min-h-[260px] w-full rounded-xl border border-slate-200 bg-white px-4 py-3 text-sm text-slate-700 outline-none transition focus:border-violet-300 focus:ring-4 focus:ring-violet-500/10"
                />
              </div>
            </TabsContent>
          </Tabs>

          <DialogFooter className="border-t border-slate-100 px-6 py-4">
            <Button
              variant="outline"
              className="h-10 rounded-xl px-7"
              onClick={() => setIsDialogOpen(false)}
            >
              取消
            </Button>
            <Button
              className="h-10 rounded-xl px-7 font-bold transition-all"
              onClick={() => void handleSave()}
              disabled={isSaving}
            >
              {isSaving ? "保存中..." : "确认"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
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
  tone: "violet" | "emerald" | "orange" | "blue"
}) {
  const toneClass = {
    violet: "bg-violet-50",
    emerald: "bg-emerald-50",
    orange: "bg-orange-50",
    blue: "bg-blue-50",
  }[tone]

  return (
    <div className="rounded-2xl border border-slate-200 bg-white px-5 py-6">
      <div className="flex items-center gap-4">
        <div className={cn("flex size-12 items-center justify-center rounded-full", toneClass)}>
          {icon}
        </div>
        <div>
          <div className="text-[16px] font-semibold text-slate-900">{value}</div>
          <div className="mt-2 text-sm text-slate-500">{label}</div>
        </div>
      </div>
    </div>
  )
}

function Field({
  label,
  required = false,
  children,
}: {
  label: string
  required?: boolean
  children: ReactNode
}) {
  return (
    <div className="space-y-2">
      <Label className="text-sm font-medium text-slate-800">
        {label}
        {required ? <span className="ml-1 text-red-500">*</span> : null}
      </Label>
      {children}
    </div>
  )
}

function RadioGroup({
  value,
  options,
  onChange,
}: {
  value: string
  options: string[]
  onChange: (value: string) => void
}) {
  return (
    <div className="flex flex-wrap gap-6 pt-1">
      {options.map((item) => {
        const active = value === item
        return (
          <button
            key={item}
            type="button"
            onClick={() => onChange(item)}
            className="inline-flex items-center gap-2 text-sm text-slate-700"
          >
            <span
              className={cn(
                "flex size-4 items-center justify-center rounded-full border border-slate-300 bg-white",
                active && "border-violet-600"
              )}
            >
              <span
                className={cn(
                  "size-2 rounded-full bg-transparent",
                  active && "bg-violet-600"
                )}
              />
            </span>
            {item}
          </button>
        )
      })}
    </div>
  )
}

function renderCategoryBadge(category: string) {
  const tones: Record<string, string> = {
    政治: "border-violet-200 bg-violet-50 text-violet-600",
    暴力恐怖: "border-orange-200 bg-orange-50 text-orange-600",
    色情低俗: "border-rose-200 bg-rose-50 text-rose-600",
    违法犯罪: "border-blue-200 bg-blue-50 text-blue-600",
    低俗辱骂: "border-emerald-200 bg-emerald-50 text-emerald-600",
    虚假信息: "border-amber-200 bg-amber-50 text-amber-700",
    个人信息: "border-green-200 bg-green-50 text-green-600",
    其他问题: "border-slate-200 bg-slate-100 text-slate-600",
  }

  return (
    <Badge
      variant="outline"
      className={cn(
        "rounded-full border px-2.5 py-1 text-xs font-medium",
        tones[category] || "border-slate-200 bg-slate-50 text-slate-600"
      )}
    >
      {category}
    </Badge>
  )
}

function renderStatus(status: string) {
  const enabled = normalizeStatus(status) === "启用"
  return (
    <span className="inline-flex items-center gap-2 text-sm text-slate-700">
      <span className={cn("size-2 rounded-full", enabled ? "bg-emerald-500" : "bg-slate-400")} />
      {enabled ? "已启用" : "已停用"}
    </span>
  )
}

function PageButton({
  active = false,
  disabled = false,
  onClick,
  children,
}: {
  active?: boolean
  disabled?: boolean
  onClick: () => void
  children: ReactNode
}) {
  return (
    <button
      type="button"
      disabled={disabled}
      onClick={onClick}
      className={cn(
        "flex size-10 items-center justify-center rounded-xl border border-slate-200 bg-white text-sm text-slate-700 transition hover:border-violet-300 hover:text-violet-600 disabled:cursor-not-allowed disabled:opacity-40",
        active && "border-violet-200 bg-violet-50 text-violet-600"
      )}
    >
      {children}
    </button>
  )
}

function buildVisiblePages(page: number, totalPages: number): Array<number | "ellipsis"> {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, index) => index + 1)
  }
  if (page <= 4) {
    return [1, 2, 3, 4, 5, "ellipsis", totalPages]
  }
  if (page >= totalPages - 3) {
    return [1, "ellipsis", totalPages - 4, totalPages - 3, totalPages - 2, totalPages - 1, totalPages]
  }
  return [1, "ellipsis", page - 1, page, page + 1, "ellipsis", totalPages]
}

function mapCategoryToRisk(category: string) {
  if (["政治", "暴力恐怖", "违法犯罪"].includes(category)) {
    return "高"
  }
  if (["色情低俗", "低俗辱骂", "虚假信息"].includes(category)) {
    return "中"
  }
  return "低"
}

function mapMatchModeToAction(matchMode: string) {
  if (matchMode === "精确匹配") {
    return "直接拦截"
  }
  if (matchMode === "模糊匹配") {
    return "人工复核"
  }
  return "提示风险"
}

function normalizeStatus(status: string) {
  return status === "停用" ? "停用" : "启用"
}

function mapStatusFilterToApi(status: string) {
  if (status === "全部状态") {
    return "all"
  }
  return normalizeStatus(status)
}
