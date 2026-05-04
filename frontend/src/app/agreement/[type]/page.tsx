import { notFound } from "next/navigation"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { agreementContent } from "@/lib/compliance-data"

export function generateStaticParams() {
  return [{ type: "user" }, { type: "privacy" }]
}

export default async function AgreementPage({
  params,
}: {
  params: Promise<{ type: "user" | "privacy" }>
}) {
  const { type } = await params
  const agreement = agreementContent[type]

  if (!agreement) {
    notFound()
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <ComplianceHeader title={agreement.title} description={`协议版本：${agreement.version} · 更新日期：${agreement.updatedAt}`} backHref="/compliance" />
      <main className="mx-auto max-w-4xl space-y-4 p-6">
        <Card className="bg-white">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>{agreement.title}</CardTitle>
              <Badge variant="outline">{agreement.version}</Badge>
            </div>
            <CardDescription>以下关键条款用于保护用户权益和算法存证、修改申请。</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            {agreement.sections.map((section, index) => (
              <section key={section.heading} className="rounded-xl border bg-slate-50 p-4">
                <h2 className="font-semibold">
                  {index + 1}. {section.heading}
                </h2>
                <p className="mt-2 leading-7 text-slate-700">{section.body}</p>
              </section>
            ))}
          </CardContent>
        </Card>
      </main>
    </div>
  )
}