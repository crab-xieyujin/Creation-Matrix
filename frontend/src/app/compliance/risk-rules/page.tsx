"use client"

import { useState } from "react"
import {
  Plus,
  RefreshCw,
  Search,
  Settings2,
  PlayCircle
} from "lucide-react"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table"
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { cn } from "@/lib/utils"

interface RiskRule {
  id: string
  name: string
  category: string
  level: string
  action: string
  status: "启用" | "停用"
  updated_at: string
}

const MOCK_RULES: RiskRule[] = [
  { id: "1", name: "政治敏感管控逻辑", category: "政治敏感", level: "高", action: "拦截并提醒用户", status: "启用", updated_at: "2026-04-20 10:00" },
  {
    id: "2", name: "推广引流合规处理", category: "涉嫌广告推广", level: "低", action: "提醒用户注意", status: "启用", updated_at: "2026-04 - 21 14: 30" },
  { id: "3", name: "暴恐违禁严控", category: "暴恐违禁", level: "高", action: "拦截并上报审核", status: "启用", updated_at: "2026-04-22 09:15" },
  { id: "4", name: "恶意攻击防护", category: "恶意攻击", level: "中", action: "提醒用户并上报审核", status: "启用", updated_at: "2026-04-23 16:45" },
]

export default function RiskRulesPage() {
  const [rules, setRules] = useState<RiskRule[]>(MOCK_RULES)
  const [keyword, setKeyword] = useState("")
  const [isDialogOpen, setIsDialogOpen] = useState(false)
  const [editingRule, setEditingRule] = useState<RiskRule | null>(null)
  const [form, setForm] = useState<Partial<RiskRule>>({
    name: "",
    category: "政治敏感",
    level: "中",
    action: "拦截并提醒用户",
    status: "启用"
  })

  const normalizeStatus = (status: string) => status === "禁用" ? "停用" : status
  const isEnabled = (status: string) => normalizeStatus(status) === "启用"

  const handleOpenAdd = () => {
    setEditingRule(null)
    setForm({
      name: "",
      category: "政治敏感",
      level: "中",
      action: "拦截并提醒用户",
      status: "启用"
    })
    setIsDialogOpen(true)
  }

  const handleOpenEdit = (rule: RiskRule) => {
    setEditingRule(rule)
    setForm(rule)
    setIsDialogOpen(true)
  }

  const handleSave = () => {
    if (editingRule) {
      setRules(rules.map(r => r.id === editingRule.id ? { ...r, ...form } as RiskRule : r))
    } else {
      const newRule: RiskRule = {
        ...form,
        id: Math.random().toString(36).substr(2, 9),
        updated_at: new Date().toLocaleString()
      } as RiskRule
      setRules([newRule, ...rules])
    }
    setIsDialogOpen(false)
  }

  const renderLevelBadge = (level: string) => {
    switch (level) {
      case "高":
        return <Badge className="bg-rose-50 text-rose-600 hover:bg-rose-50 border-rose-100 rounded-full px-2.5 py-0.5 text-xs font-medium">高风险</Badge>
          case "中":
          return <Badge className="bg-amber-50 text-amber-600 hover:bg-amber-50 border-amber-100 rounded-full px-2.5 py-0.5 text-xs font-medium">中风险</Badge>
            case "低":
            return <Badge className="bg-blue-50 text-blue-600 hover:bg-blue-50 border-blue-100 rounded-full px-2.5 py-0.5 text-xs font-medium">低风险</Badge>
              default:
              return <Badge variant="outline" className="rounded-full">{level}</Badge>
    }
  }

  const handleToggleStatus = (rule: RiskRule) => {
    const nextStatus = rule.status === "启用" ? "停用" : "启用"
    setRules(rules.map(r => r.id === rule.id ? {...r, status: nextStatus } : r))
  }

  const handleDelete = (id: string) => {
                setRules(rules.filter(r => r.id !== id))
              }

  const renderStatus = (status: string) => {
    const enabled = status === "启用"
              return (
              <span className="inline-flex items-center gap-2 text-sm text-slate-700">
                <span className={cn("size-2 rounded-full", enabled ? "bg-emerald-500" : "bg-slate-400")} />
                {enabled ? "已启用" : "已禁用"}
              </span>
              )
  }

              return (
              <div className="flex min-h-screen flex-col bg-slate-50/60 p-2 lg:p-4">
                <div className="flex flex-1 flex-col overflow-hidden rounded-[20px] border border-slate-200 bg-white">
                  <ComplianceHeader
                    title="风险管控规则"
                    actions={
                      <Button variant="ghost" size="icon" className="text-slate-500">
                        <RefreshCw className="size-4" />
                      </Button>
                    }
                  />

                  <div className="flex-1 overflow-auto px-5 pb-5 pt-4 lg:px-6">
                    <div className="space-y-5">
                      <div className="bg-violet-50/50 border border-violet-100 p-4 rounded-2xl flex items-start gap-3">
                        <div className="bg-violet-100 p-2 rounded-xl text-violet-600 shrink-0">
                          <Settings2 className="size-5" />
                        </div>
                        <div className="space-y-1">
                          <h4 className="text-sm font-bold text-slate-900">自动化管控逻辑</h4>
                          <p className="text-xs text-slate-500 leading-relaxed">
                            在这里配置 AI 创作过程中的自动化处置逻辑。系统会根据规则自动执行拦截、警告或审核任务，目前 99% 的风险命中由系统自动闭环处理。
                </p>
                        </div>
                      </div>

                      <section className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
                        <div className="flex items-center gap-3">
                          <Button
                            onClick={() => {
                              console.log("Add Rule button clicked")
                              handleOpenAdd()
                            }}
                            className="rounded-xl gap-2 h-11 px-6 text-sm font-medium transition-all"
                          >
                            <Plus className="size-4" />
                            新增规则
                          </Button>
                        </div>

                        <div className="relative w-full lg:w-[270px]">
                          <Search className="absolute right-4 top-1/2 size-4 -translate-y-1/2 text-slate-300" />
                          <Input
                            placeholder="搜索规则名称、分类..."
                            className="h-11 rounded-xl border-slate-200 bg-white pr-10 text-sm"
                            value={keyword}
                            onChange={(e) => setKeyword(e.target.value)}
                          />
                        </div>
                      </section>

                      <section className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
                        <Table>
                          <TableHeader className="bg-slate-50/50">
                            <TableRow className="h-14 border-slate-100 hover:bg-transparent">
                              <TableHead className="px-6 font-semibold text-[15px] text-slate-900">规则名称</TableHead>
                              <TableHead className="font-semibold text-[15px] text-slate-900">适用风险类别</TableHead>
                              <TableHead className="font-semibold text-[15px] text-slate-900">触发风险等级</TableHead>
                              <TableHead className="font-semibold text-[15px] text-slate-900">执行处置工作</TableHead>
                              <TableHead className="font-semibold text-[15px] text-slate-900">状态</TableHead>
                                <TableHead className="font-semibold text-[15px] text-slate-900">更新时间</TableHead>
                                <TableHead className="text-center px-6 font-semibold text-[15px] text-slate-900">操作</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {rules.map((rule) => (
                              <TableRow key={rule.id} className="h-14 border-slate-100 hover:bg-slate-50/30">
                                <TableCell className="px-6 font-medium text-slate-800">{rule.name}</TableCell>
                                <TableCell className="text-slate-600">{rule.category}</TableCell>
                                <TableCell>{renderLevelBadge(rule.level)}</TableCell>
                                <TableCell>
                                  <span className="inline-flex items-center gap-1.5 text-xs font-bold text-violet-600 bg-violet-50 px-3 py-1 rounded-full">
                                    <PlayCircle className="size-3" />
                                    {rule.action}
                                  </span>
                                </TableCell>
                                <TableCell>{renderStatus(rule.status)}</TableCell>
                                <TableCell className="text-slate-500 text-xs font-mono">{rule.updated_at}</TableCell>
                                <TableCell className="text-center px-6">
                                  <div className="flex items-center justify-center gap-4 text-[15px] font-medium">
                                    <button
                                      type="button"
                                      className="text-violet-600 transition hover:text-violet-500"
                                      onClick={() => handleOpenEdit(rule)}
                                    >
                                      编辑
                                    </button>
                                    <button
                                      type="button"
                                      className={cn(
                                        "transition",
                                        rule.status === "启用"
                                          ? "text-amber-600 hover:text-amber-500"
                                          : "text-emerald-600 hover:text-emerald-500"
                                      )}
                                      onClick={() => handleToggleStatus(rule)}
                                    >
                                      {rule.status === "启用" ? "禁用" : "启用"}
                                    </button>
                                    <button
                                      type="button"
                                      className="text-rose-600 transition hover:text-rose-500"
                                      onClick={() => handleDelete(rule.id)}
                                    >
                                      删除
                                    </button>
                                  </div>
                                </TableCell>
                              </TableRow>
                            ))}
                          </TableBody>
                        </Table>
                      </section>
                    </div>
                  </div>
                </div>

                {/* Add/Edit Dialog */}
                <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
                  <DialogContent className="max-w-md rounded-2xl">
                    <DialogHeader>
                      <DialogTitle>{editingRule ? "编辑管控规则" : "新增管控规则"}</DialogTitle>
                    </DialogHeader>
                    <div className="grid gap-4 py-4">
                      <div className="grid gap-2">
                        <Label htmlFor="name">规则名称</Label>
                        <Input
                          id="name"
                          value={form.name}
                          onChange={(e) => setForm({ ...form, name: e.target.value })}
                          placeholder="请输入规则名称" 
                className="rounded-xl"
              />
                      </div>
                      <div className="grid grid-cols-2 gap-4">
                        <div className="grid gap-2">
                          <Label>风险类别</Label>
                          <Select value={form.category} onValueChange={(v) => setForm({ ...form, category: v })}>
                            <SelectTrigger className="rounded-xl">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="政治敏感">政治敏感</SelectItem>
                              <SelectItem value="暴恐违禁">暴恐违禁</SelectItem>
                              <SelectItem value="涉嫌广告推广">涉嫌广告推广</SelectItem>
                              <SelectItem value="恶意攻击">恶意攻击</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                        <div className="grid gap-2">
                          <Label>风险等级</Label>
                          <Select value={form.level} onValueChange={(v) => setForm({ ...form, level: v })}>
                            <SelectTrigger className="rounded-xl">
                              <SelectValue />
                            </SelectTrigger>
                            <SelectContent>
                              <SelectItem value="高">高风险</SelectItem>
                    <SelectItem value="中">中风险</SelectItem>
                              <SelectItem value="低">低风险</SelectItem>
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="grid gap-2">
                              <Label>执行处置工作</Label>
                              <Select value={form.action} onValueChange={(v) => setForm({ ...form, action: v })} modal={false}>
                                <SelectTrigger className="rounded-xl">
                                  <SelectValue />
                                </SelectTrigger>
                                <SelectContent>
                                  <SelectItem value="拦截并提醒用户">拦截并提醒用户</SelectItem>
                  <SelectItem value="提醒用户注意">提醒用户注意</SelectItem>
                                <SelectItem value="拦截并上报审核">拦截并上报审核</SelectItem>
                  <SelectItem value="提醒用户并上报审核">提醒用户并上报审核</SelectItem>
                            </SelectContent>
                          </Select>
                        </div>
                      </div>
                      <DialogFooter>
                        <Button variant="ghost" onClick={() => setIsDialogOpen(false)} className="rounded-xl">取消</Button>
                        <Button onClick={handleSave} className="rounded-xl px-10 font-bold h-10 transition-all">保存规则</Button>
                      </DialogFooter>
                  </DialogContent>
                </Dialog>
              </div>
              )
}