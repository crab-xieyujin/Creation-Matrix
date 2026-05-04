"use client"

import { useMemo, useState } from "react"
import { CheckCircle2, Upload } from "lucide-react"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"

export default function ComplaintPage() {
  const [submitted, setSubmitted] = useState(false)
  const [contentId, setContentId] = useState("")
  const [complaintType, setComplaintType] = useState("misleading")
  const [description, setDescription] = useState("")
  const [contact, setContact] = useState("")
  const [isSubmitting, setIsSubmitting] = useState(false)
  const complaintId = useMemo(() => "CP202604240001", [])

  return (
    <div className="min-h-screen bg-slate-50">
      <ComplianceHeader title="内容申诉" description="如果您发现生成的内容存在偏差或侵权，请在此提交申诉。" backHref="/compliance" />
      <main className="mx-auto max-w-4xl p-6">
        {submitted ? (
          <Card className="border-emerald-200 bg-white">
            <CardHeader>
              <div className="flex items-center gap-3">
                <CheckCircle2 className="size-8 text-emerald-600" />
                <div>
                  <CardTitle>提交成功</CardTitle>
                  <CardDescription>申诉编号为 {complaintId}，我们将在 24 小时内完成复核并通知您。</CardDescription>
                </div>
              </div>
            </CardHeader>
          </Card>
        ) : (
          <Card className="bg-white">
            <CardHeader>
              <CardTitle>投诉举报提交表单</CardTitle>
              <CardDescription>请提供详细信息，帮助我们优化算法并保障合规。</CardDescription>
            </CardHeader>
            <CardContent>
              <form
                className="space-y-5"
                onSubmit={async (event) => {
                  event.preventDefault()
                  setIsSubmitting(true)
                  try {
                    await fetch(`${process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8081"}/api/compliance/complaints`, {
                      method: "POST",
                      headers: { "Content-Type": "application/json" },
                      body: JSON.stringify({
                        user_id: "web-user",
                        content_id: contentId,
                        type: complaintType,
                        description,
                        contact,
                      }),
                    })
                  } catch {
                    // The evidence page should still demonstrate the user flow when the API is offline.
                  } finally {
                    setIsSubmitting(false)
                  }
                  setSubmitted(true)
                }}
              >
                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label>问题类型</Label>
                    <Select value={complaintType} onValueChange={(value) => setComplaintType(value ?? "other")}>
                      <SelectTrigger className="w-full">
                        <SelectValue placeholder="请选择问题类型" />
                      </SelectTrigger>
                      <SelectContent>
                        <SelectItem value="illegal">违法违规</SelectItem>
                        <SelectItem value="bad-info">不良信息</SelectItem>
                        <SelectItem value="infringement">侵权内容</SelectItem>
                        <SelectItem value="misleading">虚假误导</SelectItem>
                        <SelectItem value="privacy">个人隐私</SelectItem>
                        <SelectItem value="other">其他</SelectItem>
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="contentId">内容编号</Label>
                    <Input id="contentId" name="contentId" value={contentId} onChange={(event) => setContentId(event.target.value)} placeholder="例如 AI202604240001" />
                  </div>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="description">问题描述</Label>
                  <textarea
                    id="description"
                    name="description"
                    value={description}
                    onChange={(event) => setDescription(event.target.value)}
                    className="min-h-32 w-full rounded-lg border bg-background px-3 py-2 text-sm outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
                    placeholder="请描述您认为存在的问题，便于审核人员复核"
                  />
                </div>

                <div className="grid gap-4 md:grid-cols-2">
                  <div className="space-y-2">
                    <Label htmlFor="contact">联系方式</Label>
                    <Input id="contact" name="contact" value={contact} onChange={(event) => setContact(event.target.value)} placeholder="手机号或邮箱" />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="attachment">附件材料</Label>
                    <div className="flex h-9 items-center gap-2 rounded-lg border px-3 text-sm text-muted-foreground">
                      <Upload className="size-4" />
                      支持截图或证明材料，演示版暂不上传
                    </div>
                  </div>
                </div>
                <div className="rounded-lg border bg-blue-50 p-3 text-sm text-blue-800">
                  提交后将生成投诉编号，用于后续处理跟踪。
                </div>
                <Button type="submit" disabled={isSubmitting}>
                  {isSubmitting ? "提交中..." : "提交投诉举报"}
                </Button>
              </form>
            </CardContent>
          </Card>
        )}
      </main>
    </div>
  )
}
