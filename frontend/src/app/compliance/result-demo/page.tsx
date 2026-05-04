import Link from "next/link"
import { Copy, Download, Flag, Sparkles } from "lucide-react"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { resultDemo } from "@/lib/compliance-data"

export default function ResultDemoPage() {
  return (
    <div className="min-h-screen bg-slate-50">
      <ComplianceHeader title="生成结果显性标识示例" description="演示用户首次看到生成结果时，直接可见 AI 生成标识、内容编号和投诉入口。" backHref="/compliance" />
      <main className="p-6">
        <Card className="mx-auto max-w-4xl border-blue-100 bg-white shadow-sm">
          <CardHeader>
            <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
              <div>
                <div className="mb-3 flex items-center gap-2">
                  <Badge className="bg-blue-700 text-white">
                    <Sparkles className="size-3" />
                    AI生成
                  </Badge>
                  <span className="rounded-full bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
                    内容编号和审核状态将保留
                  </span>
                </div>
                <CardTitle className="text-xl">{resultDemo.title}</CardTitle>
                <CardDescription className="mt-2">
                  内容编号：{resultDemo.contentId} · 任务编号：{resultDemo.taskId} · 生成时间：{resultDemo.createdAt}
                </CardDescription>
              </div>
              <Link href={`/complaints/new?contentId=${resultDemo.contentId}`} className="inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm hover:bg-slate-50">
                <Flag className="size-4" />
                投诉 / 举报
              </Link>
            </div>
          </CardHeader>
          <CardContent className="space-y-5">
            <article className="rounded-xl border bg-slate-50 p-5 leading-8 text-slate-800">
              {resultDemo.body}
            </article>

            <div className="grid gap-3 md:grid-cols-2">
              <div className="rounded-lg border bg-amber-50 p-3 text-sm text-amber-800">
                复制内容含 AI 生成属性，请注意甄别使用。
              </div>
              <div className="rounded-lg border bg-amber-50 p-3 text-sm text-amber-800">
                导出文档首页将保留“AI生成内容”说明和内容编号。
              </div>
            </div>

            <div className="flex flex-wrap gap-2">
              <Button variant="outline">
                <Copy className="size-4" />
                澶嶅埗缁撴灉
              </Button>
              <Button variant="outline">
                <Download className="size-4" />
                瀵煎嚭鏂囨。
              </Button>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  )
}
