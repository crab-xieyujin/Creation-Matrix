import {
  AlertTriangle,
  Archive,
  BadgeCheck,
  ClipboardCheck,
  FileCheck,
  FileClock,
  FileSearch,
  Fingerprint,
  Gavel,
  MessageSquareWarning,
  ScrollText,
  ShieldCheck,
} from "lucide-react"
import type { ComponentType } from "react"

export type ComplianceTable = {
  columns: string[]
  rows: string[][]
}

export type ComplianceDetail = {
  title: string
  items: { label: string; value: string }[]
}

export type ComplianceSection = {
  slug: string
  title: string
  subtitle: string
  description: string
  icon: ComponentType<{ className?: string }>
  evidence: string[]
  filters: string[]
  table: ComplianceTable
  detail: ComplianceDetail
}

export type LegalAgreement = {
  title: string
  version: string
  updatedAt: string
  effectiveAt?: string
  intro?: string
  sections: { heading: string; body: string }[]
}

export const complianceSections: ComplianceSection[] = [
  {
    slug: "generations",
    title: "生成记录",
    subtitle: "每一次算法生成均生成内容编号并保留结果日志",
    description: "用于证明前台生成结果、模型调用、风险复检和最终处置均有后台记录可查。",
    icon: FileClock,
    evidence: ["生成记录列表截图", "内容编号查询截图", "生成详情截图"],
    filters: ["内容编号", "用户 ID", "模型名称", "生成时间", "状态"],
    table: {
      columns: ["内容编号", "任务编号", "用户", "模型", "状态"],
      rows: [
        ["AI202604240001", "TASK-0424-001", "U10055", "GPT-4o", "展示中"],
        ["AI202604240002", "TASK-0424-002", "U10086", "Doubao-Pro", "已通过"],
        ["AI202604240003", "TASK-0424-003", "U10021", "GPT-4o", "待复核"],
      ],
    },
    detail: {
      title: "AI202604240001 溯源摘要",
      items: [
        { label: "输入摘要", value: "用户请求生成一篇科技热点解读文章" },
        { label: "输出哈希", value: "sha256:7c3e9a8f6b4d..." },
        { label: "复检结果", value: "未命中违法违规、侵权冒用、虚假夸大规则" },
      ],
    },
  },
  {
    slug: "trace",
    title: "溯源查询",
    subtitle: "通过内容编号串联生成、机审、投诉、人工审核与模型调用",
    description: "面向监管取证设计，一屏展示关键字段，减少折叠和跳转。",
    icon: Fingerprint,
    evidence: ["后台溯源记录截图", "审计链路截图"],
    filters: ["内容编号", "模型调用", "审核节点", "处置结果"],
    table: {
      columns: ["节点", "编号", "时间", "结论"],
      rows: [
        ["输入侧机审", "HIT-IN-0424-001", "2026-04-24 09:42:11", "通过"],
        ["模型调用", "CALL-0424-001", "2026-04-24 09:42:12", "调用成功"],
        ["输出侧复检", "HIT-OUT-0424-001", "2026-04-24 09:42:17", "通过"],
        ["生成展示", "AI202604240001", "2026-04-24 09:42:18", "展示中"],
      ],
    },
    detail: {
      title: "内容编号 AI202604240001",
      items: [
        { label: "模型名称", value: "OpenAI GPT-4o" },
        { label: "提供方", value: "第三方模型服务" },
        { label: "最终处置", value: "正常展示，前台带 AI 生成标识" },
      ],
    },
  },
  {
    slug: "model-calls",
    title: "模型调用记录",
    subtitle: "记录模型、供应商、调用时间、输入输出摘要与耗时",
    description: "用于证明生成链路中的模型调用过程可追踪、可审计。",
    icon: FileSearch,
    evidence: ["模型调用列表截图", "调用详情截图"],
    filters: ["调用编号", "模型", "供应商", "调用状态"],
    table: {
      columns: ["调用编号", "内容编号", "模型", "耗时", "状态"],
      rows: [
        ["CALL-0424-001", "AI202604240001", "GPT-4o", "1240ms", "成功"],
        ["CALL-0424-002", "AI202604240002", "Doubao-Pro", "960ms", "成功"],
      ],
    },
    detail: {
      title: "CALL-0424-001",
      items: [
        { label: "请求时间", value: "2026-04-24 09:42:12" },
        { label: "输入摘要", value: "科技热点内容创作请求" },
        { label: "输出摘要", value: "生成约 1200 字文章草稿" },
      ],
    },
  },
  {
    slug: "risk-rules",
    title: "风险规则",
    subtitle: "管理违法违规、虚假夸大、侵权冒用等规则命中项",
    description: "展示规则类型、风险等级、命中次数和处置动作。",
    icon: AlertTriangle,
    evidence: ["规则列表截图", "规则详情截图"],
    filters: ["规则类型", "风险等级", "处置动作"],
    table: {
      columns: ["规则", "类型", "风险等级", "处置"],
      rows: [
        ["政治敏感", "关键词", "高", "拦截"],
        ["低俗辱骂", "语义规则", "中", "复核"],
      ],
    },
    detail: {
      title: "规则处置说明",
      items: [
        { label: "高风险", value: "直接拦截并进入人工复核" },
        { label: "中风险", value: "提示风险并保留审核记录" },
      ],
    },
  },
  {
    slug: "complaints",
    title: "投诉举报",
    subtitle: "用户可提交投诉并生成投诉编号",
    description: "投诉记录与内容编号、处理状态、复核意见关联。",
    icon: MessageSquareWarning,
    evidence: ["投诉入口截图", "投诉记录截图"],
    filters: ["投诉编号", "内容编号", "处理状态"],
    table: {
      columns: ["投诉编号", "内容编号", "类型", "状态"],
      rows: [
        ["CP202604240001", "AI202604240001", "误导性内容", "待处理"],
        ["CP202604240002", "AI202604240003", "个人信息", "已完成"],
      ],
    },
    detail: {
      title: "CP202604240001",
      items: [
        { label: "提交时间", value: "2026-04-24 10:05:20" },
        { label: "联系方式", value: "user****@example.com" },
      ],
    },
  },
  {
    slug: "agreements",
    title: "用户协议与隐私政策",
    subtitle: "记录协议版本、发布时间和用户确认记录",
    description: "用于证明协议展示、版本更新和用户确认行为可追踪。",
    icon: ScrollText,
    evidence: ["协议页面截图", "确认记录截图"],
    filters: ["协议类型", "版本号", "用户 ID"],
    table: {
      columns: ["用户", "协议", "版本", "确认时间"],
      rows: [
        ["U10086", "用户服务协议", "v2026.03.25", "2026-04-24 09:01:33"],
        ["U10086", "隐私政策", "v2026.03.25", "2026-04-24 09:01:33"],
      ],
    },
    detail: {
      title: "协议确认记录",
      items: [
        { label: "IP", value: "120.229.*.*" },
        { label: "浏览器", value: "Chrome / Windows" },
      ],
    },
  },
]

export const complianceOverview = [
  { label: "生成记录", value: "已接入", status: "P0" },
  { label: "溯源查询", value: "已接入", status: "P0" },
  { label: "模型调用记录", value: "已接入", status: "P0" },
  { label: "风险规则", value: "已接入", status: "P0" },
  { label: "投诉举报", value: "已接入", status: "P0" },
  { label: "协议与隐私", value: "已接入", status: "P0" },
]

export const agreementContent: Record<"user" | "privacy", LegalAgreement> = {
  user: {
    title: "用户服务协议",
    version: "v2026.03.25",
    updatedAt: "2026年3月25日",
    effectiveAt: "2026年3月25日",
    intro:
      "欢迎使用万物构想内容创作与账号运营服务。本协议用于说明用户在注册、登录、使用 AI 内容生成、账号管理、自动化执行和合规留痕等功能时的基本权利与义务。",
    sections: [
      {
        heading: "一、服务范围",
        body: "本产品提供内容创作辅助、热点分析、账号矩阵管理、合规检测、投诉处理和审计留痕等功能。具体功能以页面展示和实际开通能力为准。",
      },
      {
        heading: "二、账号与安全",
        body: "用户应妥善保管账号、验证码、授权信息和登录凭证，不得将账号转让、出租或用于违法违规用途。",
      },
      {
        heading: "三、内容与合规",
        body: "用户应保证输入、生成、编辑、发布或同步的内容符合法律法规、平台规则和公序良俗要求。",
      },
      {
        heading: "四、AI 生成说明",
        body: "AI 生成内容仅供辅助创作和参考，用户应自行判断内容真实性、准确性、完整性和适用性。",
      },
    ],
  },
  privacy: {
    title: "隐私政策",
    version: "v2026.03.25",
    updatedAt: "2026年3月25日",
    effectiveAt: "2026年3月25日",
    intro:
      "本政策说明万物构想在提供内容创作、账号运营、合规审核和自动化辅助服务过程中如何处理用户信息。",
    sections: [
      {
        heading: "一、信息收集",
        body: "我们可能收集账号信息、联系方式、登录状态、操作记录、内容输入输出、模型调用记录、投诉反馈和必要的设备或网络信息。",
      },
      {
        heading: "二、信息使用",
        body: "收集的信息主要用于身份识别、功能运行、内容生成、风险检测、问题排查、合规审计、投诉处理和服务改进。",
      },
      {
        heading: "三、信息保存",
        body: "我们会根据业务需要、法律法规和合规留痕要求保存必要记录。",
      },
      {
        heading: "四、用户权利",
        body: "用户可依法查询、更正、删除个人信息，或撤回授权、注销账号。",
      },
    ],
  },
}

export const resultDemo = {
  contentId: "AI202604240001",
  taskId: "TASK-0424-001",
  createdAt: "2026-04-24 09:42:18",
  title: "AI 生成结果展示示例",
  body: "这是一段用于演示的 AI 生成内容。页面会展示 AI 生成标识、内容编号、生成时间和投诉入口，便于用户识别与反馈。",
}

export const screenshotChecklist = [
  "生成结果前台展示 AI 标识",
  "内容编号可复制或查询",
  "投诉入口两次点击内可达",
  "后台溯源链路可展示",
  "协议与隐私政策可访问",
]

export const requiredPages = [
  { title: "生成结果示例", href: "/compliance/result-demo", icon: BadgeCheck },
  { title: "投诉举报入口", href: "/complaints/new", icon: MessageSquareWarning },
  { title: "溯源查询", href: "/compliance/trace", icon: Fingerprint },
  { title: "敏感词规则", href: "/compliance/sensitive-rules", icon: ShieldCheck },
  { title: "风险规则", href: "/compliance/risk-rules", icon: Gavel },
  { title: "反馈管理", href: "/compliance/feedback-management", icon: ClipboardCheck },
  { title: "模型调用", href: "/compliance/model-calls", icon: FileCheck },
  { title: "风险命中", href: "/compliance/risk-hits", icon: Archive },
  { title: "用户服务协议", href: "/agreement/user", icon: ScrollText },
  { title: "隐私政策", href: "/agreement/privacy", icon: ScrollText },
]
