"use client"

import { useState } from "react"
import {
  Plus,
  RefreshCw,
  Search,
  MessageSquare,
  CheckCircle2,
  Clock,
  AlertCircle,
  MoreHorizontal,
  Mail,
  User,
  Phone,
  PlayCircle
} from "lucide-react"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Textarea } from "@/components/ui/textarea"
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
import { toast } from "sonner"

interface Feedback {
  id: string
  user_id: string
  user_name: string
  type: "功能异常" | "产品建议" | "投诉" | "其他"
  content: string
  images: string[]
  status: "待处理" | "处理中" | "已完成"
  created_at: string
  disposal_result?: string
  handled_at?: string
}

const MOCK_FEEDBACKS: Feedback[] = [
  {
    id: "FB-001",
    user_id: "U10086",
    user_name: "运营负责人",
    type: "功能异常",
    content: "点击发布按钮后，页面卡死，无法跳转到成功页面。",
    images: ["https://picsum.photos/seed/fb1/200/200"],
    status: "待处理",
    created_at: "2026-05-02 10:00"
  },
  {
    id: "FB-002",
    user_id: "U10021",
    user_name: "内容审核员",
    type: "产品建议",
    content: "希望增加热点趋势的周报导出功能，方便查看长期趋势。",
    images: [],
    status: "处理中",
    created_at: "2026-05-01 14:30"
  },
  {
    id: "FB-003",
    user_id: "Admin",
    user_name: "管理员代录",
    type: "投诉",
    content: "用户致电反映账号权限异常，经查为系统升级导致的缓存问题。",
    images: [],
    status: "已完成",
    created_at: "2026-05-01 09:15",
    disposal_result: "已清理后台缓存，权限已恢复正常。已回访用户。",
    handled_at: "2026-05-01 10:00"
  }
]

export default function FeedbackManagementPage() {
  const [feedbacks, setFeedbacks] = useState<Feedback[]>(MOCK_FEEDBACKS)
  const [keyword, setKeyword] = useState("")
  const [isAddDialogOpen, setIsAddDialogOpen] = useState(false)
  const [isProcessDialogOpen, setIsProcessDialogOpen] = useState(false)
  const [selectedFeedback, setSelectedFeedback] = useState<Feedback | null>(null)

  const [addForm, setAddForm] = useState<Partial<Feedback>>({
    user_name: "",
    type: "其他",
    content: "",
    status: "待处理"
  })

  const [processForm, setProcessForm] = useState({
    result: "",
    notifyUser: true
  })

  const filteredFeedbacks = feedbacks.filter(f =>
    f.user_name.includes(keyword) ||
    f.content.includes(keyword) ||
    f.id.includes(keyword)
  )

  const handleOpenAdd = () => {
    setAddForm({
      user_name: "",
      type: "其他",
      content: "",
      status: "待处理"
    })
    setIsAddDialogOpen(true)
  }

  const handleAddFeedback = () => {
    if (!addForm.user_name || !addForm.content) {
      toast.error("请完善反馈信息")
      return
    }
    const newFeedback: Feedback = {
      ...addForm as Feedback,
      id: `FB-${Math.floor(Math.random() * 1000).toString().padStart(3, '0')}`,
      user_id: "Admin",
      images: [],
      created_at: new Date().toLocaleString('zh-CN', { hour12: false }).replace(/\//g, '-')
    }
    setFeedbacks([newFeedback, ...feedbacks])
    setIsAddDialogOpen(false)
    toast.success("反馈记录已新增")
  }

  const handleOpenProcess = (fb: Feedback) => {
    setSelectedFeedback(fb)
    setProcessForm({
      result: fb.disposal_result || "",
      notifyUser: true
    })
    setIsProcessDialogOpen(true)
  }

  const handleProcessFeedback = () => {
    if (!processForm.result) {
      toast.error("请输入处理结果")
      return
    }
    if (selectedFeedback) {
      setFeedbacks(feedbacks.map(f => f.id === selectedFeedback.id ? {
        ...f,
        status: "已完成",
        disposal_result: processForm.result,
        handled_at: new Date().toLocaleString('zh-CN', { hour12: false }).replace(/\//g, '-')
      } : f))

      if (processForm.notifyUser) {
        toast.success(`已处理并向用户 ${selectedFeedback.user_name} 发送站内信通知`)
      } else {
        toast.success("处理结果已记录")
      }
    }
    setIsProcessDialogOpen(false)
  }

  const renderStatusBadge = (status: string) => {
    switch (status) {
      case "待处理":
        return <Badge className="bg-amber-50 text-amber-600 border-amber-100 rounded-full flex items-center gap-1 w-fit"><AlertCircle className="size-3" />待处理</Badge>
      case "处理中":
        return <Badge className="bg-blue-50 text-blue-600 border-blue-100 rounded-full flex items-center gap-1 w-fit"><Clock className="size-3" />处理中</Badge>
      case "已完成":
        return <Badge className="bg-emerald-50 text-emerald-600 border-emerald-100 rounded-full flex items-center gap-1 w-fit"><CheckCircle2 className="size-3" />已完成</Badge>
      default:
        return <Badge variant="outline">{status}</Badge>
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50/60 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-[20px] border border-slate-200 bg-white">
        <ComplianceHeader
          title="投诉反馈管理"
          actions={
            <Button variant="ghost" size="icon" className="text-slate-500">
              <RefreshCw className="size-4" />
            </Button>
          }
        />

        <div className="flex-1 overflow-auto px-6 py-6">
          <div className="space-y-6">
            {/* Header / Actions */}
            <section className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="flex items-center gap-3">
                <Button
                  onClick={handleOpenAdd}
                  className="rounded-xl gap-2 h-11 px-6 text-sm font-medium transition-all"
                >
                  <Plus className="size-4" />
                  新增反馈记录
                </Button>
              </div>

              <div className="relative w-full lg:w-[320px]">
                <Search className="pointer-events-none absolute right-4 top-1/2 size-4 -translate-y-1/2 text-slate-300" />
                <Input
                  placeholder="搜索用户名、内容或编号"
                  className="h-11 rounded-xl border-slate-200 bg-white pr-10 text-sm focus:ring-violet-500"
                  value={keyword}
                  onChange={(e) => setKeyword(e.target.value)}
                />
              </div>
            </section>

            {/* Table Section */}
            <div className="overflow-hidden rounded-2xl border border-slate-100 bg-white shadow-sm">
              <Table>
                <TableHeader className="bg-slate-50/50">
                  <TableRow className="h-14 border-slate-100 hover:bg-transparent">
                    <TableHead className="px-6 font-semibold text-[15px] text-slate-900 w-[120px]">反馈编号</TableHead>
                    <TableHead className="font-semibold text-[15px] text-slate-900 w-[150px]">反馈人</TableHead>
                    <TableHead className="font-semibold text-[15px] text-slate-900 w-[120px]">反馈类型</TableHead>
                    <TableHead className="font-semibold text-[15px] text-slate-900">反馈内容</TableHead>
                    <TableHead className="font-semibold text-[15px] text-slate-900 w-[120px]">当前状态</TableHead>
                    <TableHead className="font-semibold text-[15px] text-slate-900 w-[180px]">提交时间</TableHead>
                    <TableHead className="text-center px-6 font-semibold text-[15px] text-slate-900 w-[120px]">操作</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredFeedbacks.map((fb) => (
                    <TableRow key={fb.id} className="group h-16 border-slate-50 hover:bg-slate-50/30 transition-colors">
                      <TableCell className="px-6 text-slate-500 font-mono text-xs">{fb.id}</TableCell>
                      <TableCell>
                        <div className="flex items-center gap-2">
                          <div className="size-8 rounded-full bg-slate-100 flex items-center justify-center text-slate-500">
                            <User className="size-4" />
                          </div>
                          <span className="font-medium text-slate-700">{fb.user_name}</span>
                        </div>
                      </TableCell>
                      <TableCell>
                        <span className={cn(
                          "px-2 py-0.5 rounded-full text-xs font-medium border",
                          fb.type === "投诉" ? "bg-rose-50 text-rose-600 border-rose-100" :
                            fb.type === "功能异常" ? "bg-amber-50 text-amber-600 border-amber-100" :
                              fb.type === "产品建议" ? "bg-emerald-50 text-emerald-600 border-emerald-100" :
                                "bg-slate-50 text-slate-600 border-slate-100"
                        )}>
                          {fb.type}
                        </span>
                      </TableCell>
                      <TableCell>
                        <p className="text-sm text-slate-600 line-clamp-1 max-w-[400px]">
                          {fb.content}
                        </p>
                      </TableCell>
                      <TableCell>{renderStatusBadge(fb.status)}</TableCell>
                      <TableCell className="text-slate-500 text-xs font-mono">{fb.created_at}</TableCell>
                      <TableCell className="text-center px-6">
                        <button
                          type="button"
                          className="text-violet-600 transition hover:text-violet-500 font-medium text-sm"
                          onClick={() => handleOpenProcess(fb)}
                        >
                          {fb.status === "已完成" ? "查看详情" : "处理反馈"}
                        </button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </div>
        </div>
      </div>

      {/* Add Dialog */}
      <Dialog open={isAddDialogOpen} onOpenChange={setIsAddDialogOpen}>
        <DialogContent className="max-w-[500px] rounded-2xl p-0 overflow-hidden border-none shadow-2xl">
          <DialogHeader className="px-6 py-4 border-b border-slate-100">
            <DialogTitle className="text-lg font-bold text-slate-900">新增反馈记录 (代录)</DialogTitle>
          </DialogHeader>
          <div className="p-6 space-y-5">
            <div className="grid gap-2">
              <Label className="text-sm font-semibold text-slate-700">反馈人姓名 / 来源</Label>
              <Input
                placeholder="例如：张先生 (电话反馈)"
                className="rounded-xl"
                value={addForm.user_name}
                onChange={(e) => setAddForm({ ...addForm, user_name: e.target.value })}
              />
            </div>
            <div className="grid gap-2">
              <Label className="text-sm font-semibold text-slate-700">反馈类型</Label>
              <Select
                value={addForm.type}
                onValueChange={(v) => setAddForm({ ...addForm, type: v as any })}
                modal={false}
              >
                <SelectTrigger className="rounded-xl">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="功能异常">功能异常</SelectItem>
                  <SelectItem value="产品建议">产品建议</SelectItem>
                  <SelectItem value="投诉">投诉</SelectItem>
                  <SelectItem value="其他">其他</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="grid gap-2">
              <Label className="text-sm font-semibold text-slate-700">反馈详细内容</Label>
              <Textarea
                placeholder="详细记录用户的诉求、问题描述等..."
                className="min-h-[120px] rounded-xl resize-none"
                value={addForm.content}
                onChange={(e) => setAddForm({ ...addForm, content: e.target.value })}
              />
            </div>
          </div>
          <DialogFooter className="px-6 py-4 bg-slate-50/50 border-t border-slate-100">
            <Button variant="outline" onClick={() => setIsAddDialogOpen(false)} className="rounded-xl">取消</Button>
            <Button onClick={handleAddFeedback} className="rounded-xl px-10 font-bold h-10 transition-all">保存记录</Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Process Dialog */}
      <Dialog open={isProcessDialogOpen} onOpenChange={setIsProcessDialogOpen}>
        <DialogContent className="max-w-[560px] rounded-2xl p-0 overflow-hidden border-none shadow-2xl">
          <DialogHeader className="px-6 py-4 border-b border-slate-100">
            <DialogTitle className="text-lg font-bold text-slate-900">处理投诉反馈</DialogTitle>
          </DialogHeader>
          <div className="p-6 space-y-6">
            {/* Feedback Info Box */}
            <div className="bg-slate-50 rounded-xl p-4 border border-slate-100 space-y-3">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-sm font-bold text-slate-900">
                  <User className="size-4 text-slate-400" />
                  {selectedFeedback?.user_name}
                </div>
                <span className="text-xs text-slate-400">{selectedFeedback?.created_at}</span>
              </div>
              <p className="text-sm text-slate-600 leading-relaxed italic">
                “{selectedFeedback?.content}”
              </p>
            </div>

            <div className="space-y-4">
              <div className="grid gap-2">
                <Label className="text-sm font-semibold text-slate-700">处置结果 / 回复内容</Label>
                <Textarea
                  placeholder="记录处理过程和给用户的最终答复..."
                  className="min-h-[140px] rounded-xl resize-none focus:ring-violet-500"
                  value={processForm.result}
                  onChange={(e) => setProcessForm({ ...processForm, result: e.target.value })}
                  disabled={selectedFeedback?.status === "已完成"}
                />
              </div>

              {selectedFeedback?.status !== "已完成" && (
                < div className="flex items-center gap-2 pt-2">
                  <input
                    type="checkbox"
                    id="notify"
                    className="size-4 rounded accent-violet-600"
                    checked={processForm.notifyUser}
                    onChange={(e) => setProcessForm({ ...processForm, notifyUser: e.target.checked })}
                  />
                  <Label htmlFor="notify" className="text-sm text-slate-600 cursor-pointer">
                    处理完成后通过站内信通知用户
                  </Label>
                </div>
              )}

              {selectedFeedback?.status === "已完成" && (
                < div className="flex items-center gap-2 text-xs text-slate-400 pt-2">
                  <Mail className="size-3.5" />
                  处理结果已于 {selectedFeedback.handled_at} 通知用户
                </div>
              )}
            </div>
          </div>
          <DialogFooter className="px-6 py-4 bg-slate-50/50 border-t border-slate-100">
            <Button variant="outline" onClick={() => setIsProcessDialogOpen(false)} className="rounded-xl">
              {selectedFeedback?.status === "已完成" ? "关闭" : "暂不处理"}
            </Button>
            {selectedFeedback?.status !== "已完成" && (
              < Button onClick={handleProcessFeedback} className="rounded-xl px-10 font-bold h-10 transition-all">
                确认处理完毕
              </Button>
            )}
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}