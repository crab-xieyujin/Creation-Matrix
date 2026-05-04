import { notFound } from "next/navigation"

import { CompliancePage } from "@/components/compliance-shell"
import { complianceSections } from "@/lib/compliance-data"

export function generateStaticParams() {
  return complianceSections.map((section) => ({ section: section.slug }))
}

export default async function ComplianceSectionPage({
  params,
}: {
  params: Promise<{ section: string }>
}) {
  const { section: slug } = await params
  const section = complianceSections.find((item) => item.slug === slug)

  if (!section) {
    notFound()
  }

  return <CompliancePage section={section} />
}