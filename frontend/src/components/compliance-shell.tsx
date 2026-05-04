import Link from "next/link"
import { ArrowLeft, Camera, Search } from "lucide-react"
import type { ComponentType, ReactNode } from "react"

import { Badge } from "@/components/ui/badge"
import { Button, buttonVariants } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import type { ComplianceSection } from "@/lib/compliance-data"
import { cn } from "@/lib/utils"

export function ComplianceHeader({
  title,
  description,
  backHref,
  actions,
}: {
  title: string
  description?: string
  backHref?: string
  actions?: ReactNode
}) {
  return (
    <header className="border-b bg-white">
      <div className="flex h-14 items-center gap-2 px-4">
        <div className="flex min-w-0 flex-1 items-center gap-2">
          <SidebarTrigger className="-ml-1" />
          <Separator orientation="vertical" className="mx-2 h-4" />
          {backHref ? (
            <Link href={backHref} className="inline-flex items-center gap-1 text-xs text-slate-500 transition hover:text-slate-900">
              <ArrowLeft className="size-3.5" />
              返回
            </Link>
          ) : null}
          <div className="min-w-0">
            <h1 className="truncate text-sm font-semibold text-slate-900">{title}</h1>
            {description ? <p className="truncate text-xs text-slate-500">{description}</p> : null}
          </div>
        </div>
        {actions ? <div className="flex items-center gap-2">{actions}</div> : null}
      </div>
    </header>
  )
}

export function CompliancePage({ section }: { section: ComplianceSection }) {
  const Icon = section.icon

  return (
    <div className="flex min-h-screen flex-col bg-slate-50/50 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-xl bg-[#F8F9FA] shadow-sm">
        <ComplianceHeader title={section.title} description={section.subtitle} backHref="/compliance" />
        <main className="flex-1 overflow-auto p-4 lg:p-8">
          <div className="mx-auto max-w-6xl space-y-6">
            <section className="grid gap-4 lg:grid-cols-[1.3fr_0.9fr]">
              <Card className="border-slate-200 bg-white shadow-none">
                <CardHeader>
                  <div className="flex items-center gap-3">
                    <div className="rounded-xl bg-slate-900 p-3 text-white">
                      <Icon className="size-5" />
                    </div>
                    <div>
                      <CardTitle>{section.title}</CardTitle>
                      <CardDescription>{section.description}</CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="grid gap-3 md:grid-cols-2">
                  {section.evidence.map((item) => (
                    <div key={item} className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700">
                      <Camera className="size-4 text-slate-500" />
                      {item}
                    </div>
                  ))}
                </CardContent>
              </Card>

              <Card className="border-slate-200 bg-white shadow-none">
                <CardHeader>
                  <CardTitle>查询条件</CardTitle>
                  <CardDescription>支持按关键字段筛选和查询，方便留存记录。</CardDescription>
                </CardHeader>
                <CardContent className="space-y-3">
                  <div className="flex items-center gap-2">
                    <Input placeholder={`搜索 ${section.filters[0] ?? "关键词"}`} />
                    <Button variant="outline" className="shrink-0">
                      <Search className="size-4" />
                      查询
                    </Button>
                  </div>
                  <div className="flex flex-wrap gap-2">
                    {section.filters.map((filter) => (
                      <Badge key={filter} variant="outline" className="border-slate-200 bg-slate-50 text-slate-600">
                        {filter}
                      </Badge>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </section>

            <Card className="border-slate-200 bg-white shadow-none">
              <CardHeader>
                <CardTitle>{section.title}记录</CardTitle>
                <CardDescription>用于支撑监管查询、留痕截图和内部审计。</CardDescription>
              </CardHeader>
              <CardContent className="overflow-x-auto">
                <Table>
                  <TableHeader>
                    <TableRow>
                      {section.table.columns.map((column) => (
                        <TableHead key={column} className="whitespace-nowrap text-slate-500">
                          {column}
                        </TableHead>
                      ))}
                    </TableRow>
                  </TableHeader>
                  <TableBody>
                    {section.table.rows.map((row) => (
                      <TableRow key={row.join("-")}>
                        {row.map((cell, index) => (
                          <TableCell key={`${cell}-${index}`} className={cn("whitespace-nowrap text-slate-700", index === 0 && "font-medium text-slate-900")}>
                            {renderStatus(cell)}
                          </TableCell>
                        ))}
                      </TableRow>
                    ))}
                  </TableBody>
                </Table>
              </CardContent>
            </Card>

            <Card className="border-slate-200 bg-white shadow-none">
              <CardHeader>
                <CardTitle>{section.detail.title}</CardTitle>
                <CardDescription>保留关键证据字段，方便截图和复核。</CardDescription>
              </CardHeader>
              <CardContent className="grid gap-3 md:grid-cols-2">
                {section.detail.items.map((item) => (
                  <div key={item.label} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="text-xs text-slate-500">{item.label}</div>
                    <div className="mt-1 text-sm font-medium text-slate-900">{item.value}</div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        </main>
      </div>
    </div>
  )
}

export function SectionLinkCard({
  href,
  title,
  description,
  icon: Icon,
}: {
  href: string
  title: string
  description: string
  icon: ComponentType<{ className?: string }>
}) {
  return (
    <Link href={href} className="group rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition hover:-translate-y-0.5 hover:border-slate-300 hover:shadow-md">
      <div className="flex items-start gap-3">
        <div className="rounded-xl bg-slate-900 p-2 text-white">
          <Icon className="size-5" />
        </div>
        <div>
          <div className="font-medium text-slate-900">{title}</div>
          <p className="mt-1 text-sm text-slate-500">{description}</p>
        </div>
      </div>
    </Link>
  )
}

export function PrimaryLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <Link href={href} className={buttonVariants({ variant: "default" })}>
      {children}
    </Link>
  )
}

export function EmptyState({
  title,
  description,
}: {
  title: string
  description?: string
}) {
  return (
    <div className="rounded-xl border border-dashed border-slate-200 bg-white p-8 text-center">
      <div className="text-sm font-medium text-slate-900">{title}</div>
      {description ? <p className="mt-2 text-sm text-slate-500">{description}</p> : null}
    </div>
  )
}

function renderStatus(value: string) {
  const highRisk = ["高风险", "命中规则", "已下架"].includes(value)
  const pending = ["待处理", "待复核", "展示中"].includes(value)
  const success = ["启用", "已通过", "通过", "已完成"].includes(value)

  if (highRisk) {
    return <Badge variant="destructive">{value}</Badge>
  }

  if (pending) {
    return <Badge variant="outline" className="border-amber-300 bg-amber-50 text-amber-700">{value}</Badge>
  }

  if (success) {
    return <Badge variant="outline" className="border-emerald-300 bg-emerald-50 text-emerald-700">{value}</Badge>
  }

  return value
}
