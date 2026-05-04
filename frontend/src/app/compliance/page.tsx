import Link from "next/link"
import { CheckCircle2 } from "lucide-react"

import { ComplianceHeader, SectionLinkCard } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { complianceOverview, complianceSections, requiredPages, screenshotChecklist } from "@/lib/compliance-data"

export default function ComplianceHomePage() {
  return (
    <div className="flex min-h-screen flex-col bg-slate-50/50 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-xl bg-[#F8F9FA]">
        <ComplianceHeader
          title="算法备案整改中心"
          description="以新增治理页面为主，集中承接内容治理、审核留痕与审计查询能力。"
        />

        <main className="flex-1 overflow-auto p-4 lg:p-8">
          <div className="mx-auto max-w-6xl space-y-6">
            <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
              {complianceOverview.map((item) => (
                <Card key={item.label} className="border-slate-200 bg-white shadow-none">
                  <CardHeader>
                    <div className="flex items-center justify-between gap-3">
                      <CardTitle className="text-base text-slate-900">{item.label}</CardTitle>
                      <Badge variant="outline" className="border-emerald-300 bg-emerald-50 text-emerald-700">
                        {item.status}
                      </Badge>
                    </div>
                    <CardDescription>{item.value}</CardDescription>
                  </CardHeader>
                </Card>
              ))}
            </section>

            <section className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
              <Card className="border-slate-200 bg-white shadow-none">
                <CardHeader>
                  <CardTitle>必备功能页面</CardTitle>
                  <CardDescription>按展示、投诉、追溯和留痕场景梳理必要页面。</CardDescription>
                </CardHeader>
                <CardContent className="grid gap-3 md:grid-cols-2">
                  {requiredPages.map((page) => {
                    const Icon = page.icon
                    return (
                      <Link
                        key={page.href}
                        href={page.href}
                        className="flex items-center gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 transition hover:bg-slate-100"
                      >
                        <Icon className="size-5 text-slate-700" />
                        <span className="font-medium text-slate-900">{page.title}</span>
                      </Link>
                    )
                  })}
                </CardContent>
              </Card>

              <Card className="border-slate-200 bg-white shadow-none">
                <CardHeader>
                  <CardTitle>截图材料</CardTitle>
                  <CardDescription>用于备案整改或审核复盘的留存材料。</CardDescription>
                </CardHeader>
                <CardContent className="space-y-2">
                  {screenshotChecklist.map((item) => (
                    <div key={item} className="flex items-center gap-2 text-sm text-slate-700">
                      <CheckCircle2 className="size-4 text-emerald-600" />
                      {item}
                    </div>
                  ))}
                </CardContent>
              </Card>
            </section>

            <section>
              <div className="mb-3">
                <h2 className="text-lg font-semibold text-slate-900">合规治理模块</h2>
                <p className="text-sm text-slate-500">按功能模块查看整改进度和对应证据。</p>
              </div>
              <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
                {complianceSections.map((section) => (
                  <SectionLinkCard
                    key={section.slug}
                    href={`/compliance/${section.slug}`}
                    title={section.title}
                    description={section.subtitle}
                    icon={section.icon}
                  />
                ))}
              </div>
            </section>
          </div>
        </main>
      </div>
    </div>
  )
}
