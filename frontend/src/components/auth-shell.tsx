"use client"

import { useState } from "react"
import Link from "next/link"
import {
  BarChart3,
  EyeOff,
  LockKeyhole,
  Mail,
  Phone,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react"

import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { agreementContent } from "@/lib/compliance-data"

type AuthMode = "login" | "register"
type AgreementType = "user" | "privacy"

export function AuthShell({ defaultMode }: { defaultMode: AuthMode }) {
  const [mode, setMode] = useState<AuthMode>(defaultMode)
  const [agreed, setAgreed] = useState(false)
  const [agreementModal, setAgreementModal] = useState<AgreementType | null>(null)

  const isRegister = mode === "register"

  return (
    <main className="fixed inset-0 z-50 min-h-screen overflow-auto bg-[#f6f7ff] text-slate-950">
      <div className="grid min-h-screen lg:grid-cols-[1.08fr_1fr]">
        <BrandPanel />

        <section className="flex min-h-screen items-center justify-center bg-white/55 px-5 py-8 lg:px-14">
          <div className="w-full max-w-[610px] rounded-2xl border border-slate-200/80 bg-white px-6 py-7 shadow-[0_24px_80px_rgba(15,23,42,0.10)] sm:px-9 sm:py-9">
            <div className="mb-10 grid grid-cols-2 border-b border-slate-200">
              <Link
                href="/login"
                onClick={() => setMode("login")}
                className={`pb-5 text-center text-base font-semibold transition ${
                  !isRegister
                    ? "border-b-2 border-[#4b32ff] text-[#4b32ff]"
                    : "text-slate-500 hover:text-slate-900"
                }`}
              >
                登录
              </Link>
              <Link
                href="/register"
                onClick={() => setMode("register")}
                className={`pb-5 text-center text-base font-semibold transition ${
                  isRegister
                    ? "border-b-2 border-[#4b32ff] text-[#4b32ff]"
                    : "text-slate-500 hover:text-slate-900"
                }`}
              >
                注册
              </Link>
            </div>

            <div className="mb-8">
              <h1 className="text-2xl font-bold tracking-tight">
                {isRegister ? "创建您的账号" : "欢迎回来"}
              </h1>
            </div>
            <form className="space-y-6">
              <Field label="手机号码" htmlFor="phone">
                <Phone className="size-4 text-slate-400" />
                <Input
                  id="phone"
                  inputMode="tel"
                  placeholder="请输入手机号"
                  className="h-12 border-0 bg-transparent px-2 shadow-none focus-visible:ring-0"
                />
              </Field>

              <div className="space-y-2">
                <Label htmlFor="code" className="text-[15px] font-semibold text-slate-700">
                  验证码
                </Label>
                <div className="flex h-12 items-center rounded-lg border border-slate-200 bg-white px-3 shadow-sm transition focus-within:border-[#4b32ff]/60 focus-within:ring-3 focus-within:ring-[#4b32ff]/10">
                  <Mail className="size-4 text-slate-400" />
                  <Input
                    id="code"
                    placeholder="请输入验证码"
                    className="h-11 border-0 bg-transparent px-2 shadow-none focus-visible:ring-0"
                  />
                  <button type="button" className="shrink-0 text-sm font-semibold text-[#4b32ff]">
                    获取验证码
                  </button>
                </div>
              </div>

              <Field
                label="密码"
                htmlFor="password"
                trailing={<EyeOff className="size-4 text-slate-400" />}
              >
                <LockKeyhole className="size-4 text-slate-400" />
                <Input
                  id="password"
                  type="password"
                  placeholder="请输入密码"
                  className="h-12 border-0 bg-transparent px-2 shadow-none focus-visible:ring-0"
                />
              </Field>

              {isRegister ? (
                <Field
                  label="确认密码"
                  htmlFor="confirmPassword"
                  trailing={<EyeOff className="size-4 text-slate-400" />}
                >
                  <LockKeyhole className="size-4 text-slate-400" />
                  <Input
                    id="confirmPassword"
                    type="password"
                    placeholder="请再次输入密码"
                    className="h-12 border-0 bg-transparent px-2 shadow-none focus-visible:ring-0"
                  />
                </Field>
              ) : null}

              {isRegister ? (
                <label className="flex items-center gap-3 text-[15px] text-slate-600">
                  <Checkbox checked={agreed} onCheckedChange={(value) => setAgreed(Boolean(value))} />
                  <span>
                    我已阅读并同意
                    <button type="button" onClick={() => setAgreementModal("user")} className="mx-1 font-semibold text-[#4b32ff]">
                      用户服务协议
                    </button>
                    和
                    <button type="button" onClick={() => setAgreementModal("privacy")} className="mx-1 font-semibold text-[#4b32ff]">
                      隐私政策
                    </button>
                  </span>
                </label>
              ) : (
                <div className="flex items-center justify-between text-sm">
                  <label className="flex items-center gap-2 text-slate-500">
                    <Checkbox />
                    记住登录状态
                  </label>
                  <button type="button" onClick={() => setAgreementModal("privacy")} className="font-semibold text-[#4b32ff]">
                    忘记密码
                  </button>
                </div>
              )}

              <Button className="h-13 w-full rounded-lg bg-[#4b32ff] text-base font-semibold text-white shadow-[0_14px_32px_rgba(75,50,255,0.30)] hover:bg-[#3825d9]" disabled={isRegister && !agreed}>
                {isRegister ? "注册" : "登录"}
              </Button>

              <p className="text-center text-[15px] text-slate-500">
                {isRegister ? "已有账号？" : "还没有账号？"}
                <Link href={isRegister ? "/login" : "/register"} className="ml-3 font-semibold text-[#4b32ff]">
                  {isRegister ? "立即登录" : "立即注册"}
                </Link>
              </p>
            </form>
          </div>
        </section>
      </div>

      {agreementModal ? (
        <AgreementModal
          type={agreementModal}
          onClose={() => setAgreementModal(null)}
          onAgree={() => {
            setAgreed(true)
            setAgreementModal(null)
          }}
        />
      ) : null}
    </main>
  )
}

function AgreementModal({
  type,
  onClose,
  onAgree,
}: {
  type: AgreementType
  onClose: () => void
  onAgree: () => void
}) {
  const agreement = agreementContent[type]
  const [hasReadToEnd, setHasReadToEnd] = useState(false)

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center bg-slate-950/28 px-5 backdrop-blur-[1px]">
      <section className="flex max-h-[82vh] w-full max-w-[900px] flex-col rounded-2xl bg-white shadow-[0_30px_120px_rgba(15,23,42,0.24)]">
        <header className="flex shrink-0 items-center justify-between border-b border-slate-100 px-8 py-6">
          <h2 className="text-[30px] font-extrabold tracking-tight text-slate-950">{agreement.title}</h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full p-2 text-slate-500 transition hover:bg-slate-100 hover:text-slate-900"
            aria-label="关闭"
          >
            <X className="size-5" />
          </button>
        </header>

        <div
          className="flex-1 overflow-y-auto px-8 pb-5 pt-5 text-[16px] leading-8 text-slate-700"
          onScroll={(event) => {
            const target = event.currentTarget
            const isAtEnd = target.scrollTop + target.clientHeight >= target.scrollHeight - 8
            if (isAtEnd) {
              setHasReadToEnd(true)
            }
          }}
        >
          <div className="mb-7 space-y-2 text-[16px] font-semibold text-slate-700">
            <p>更新时间：{agreement.updatedAt}</p>
            <p>生效时间：{agreement.effectiveAt ?? agreement.updatedAt}</p>
          </div>

          {agreement.intro ? (
            <FormattedText className="mb-4" text={agreement.intro} />
          ) : null}

          {agreement.sections.map((section) => (
            <section key={section.heading} className="border-t border-slate-200 py-4">
              <h3 className="mb-3 text-[30px] font-extrabold tracking-tight text-slate-950">{section.heading}</h3>
              <FormattedText text={section.body} />
            </section>
          ))}
        </div>

        <footer className="flex justify-end px-8 py-5">
          <Button
            type="button"
            onClick={onAgree}
            disabled={!hasReadToEnd}
            className="bg-[#4b32ff] text-white disabled:bg-slate-300 disabled:text-slate-600"
          >
            同意并继续
          </Button>
        </footer>
      </section>
    </div>
  )
}

function FormattedText({ text, className = "" }: { text: string; className?: string }) {
  return (
    <div className={`space-y-2 ${className}`}>
      {text.split("\n\n").map((paragraph) => {
        const trimmed = paragraph.trim()
        if (!trimmed) {
          return null
        }

        return (
          <p key={trimmed} className="whitespace-pre-line font-normal text-slate-700">
            {renderInlineEmphasis(trimmed)}
          </p>
        )
      })}
    </div>
  )
}

function renderInlineEmphasis(text: string) {
  const parts = text.split(/(【[^】]+】|《[^》]+》|“[^”]+”|[0-9]+\.\s[^；\n]+[；]?)/g)

  return parts.map((part, index) => {
    if (!part) {
      return null
    }

    const shouldEmphasize =
      /^【[^】]+】/.test(part) ||
      /^《[^》]+》/.test(part) ||
      /^“[^”]+”/.test(part) ||
      /^[0-9]+\.\s/.test(part)

    return shouldEmphasize ? (
      <strong key={`${part}-${index}`} className="font-bold text-slate-950">
        {part}
      </strong>
    ) : (
      <span key={`${part}-${index}`}>{part}</span>
    )
  })
}

function Field({
  label,
  htmlFor,
  children,
  trailing,
}: {
  label: string
  htmlFor: string
  children: React.ReactNode
  trailing?: React.ReactNode
}) {
  return (
    <div className="space-y-2">
      <Label htmlFor={htmlFor} className="text-[15px] font-semibold text-slate-700">
        {label}
      </Label>
      <div className="flex h-12 items-center rounded-lg border border-slate-200 bg-white px-3 shadow-sm transition focus-within:border-[#4b32ff]/60 focus-within:ring-3 focus-within:ring-[#4b32ff]/10">
        {children}
        {trailing}
      </div>
    </div>
  )
}

function BrandPanel() {
  return (
    <section className="relative hidden min-h-screen flex-col justify-between overflow-hidden px-9 py-7 lg:flex">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_38%_38%,rgba(112,93,255,0.18),transparent_28%),linear-gradient(135deg,#f7f8ff_0%,#f1f1ff_100%)]" />
      <div className="absolute left-[19%] top-[31%] h-[430px] w-[520px] rounded-[42px] bg-[#8270ff]/12 blur-[1px]" />
      <div className="absolute left-[36%] top-[27%] h-[510px] w-[330px] rounded-[26px] bg-[#4b32ff]/10" />

      <div className="relative z-10 flex items-center gap-4">
        <div className="grid size-12 place-items-center rounded-xl bg-slate-950 shadow-lg">
          <div className="size-7 rounded-full border-[5px] border-[#7064ff] bg-slate-900 ring-2 ring-slate-500/50" />
        </div>
        <div>
          <div className="text-2xl font-black tracking-tight">媒体矩阵创作 Agent</div>
          <div className="text-sm font-semibold text-slate-500">Matrix Control Center</div>
        </div>
      </div>

      <div className="relative z-10 mx-auto w-full max-w-[760px]">
        <div className="mb-20 ml-16">
          <h2 className="text-4xl font-black tracking-tight">媒体矩阵 · 智能中枢</h2>
          <p className="mt-6 max-w-[390px] text-lg font-semibold leading-8 text-slate-500">
            整合多平台资源，智能分析热点趋势，助力内容创作与传播决策。
          </p>
        </div>

        <div className="relative h-[460px]">
          <FloatingDashboard />
          <FloatingHotspot />
          <FloatingHistory />
          <FloatingChart />
          <FloatingBadge className="left-[-10px] top-[255px]" />
          <FloatingBadge className="right-[10px] top-[348px] rotate-6" />
        </div>
      </div>

      <div className="relative z-10 text-sm font-semibold text-slate-500">© 2026 万物构想 保留所有权利</div>
    </section>
  )
}

function FloatingDashboard() {
  return (
    <div className="absolute left-[90px] top-[10px] h-[210px] w-[410px] -rotate-[-3deg] rounded-xl border border-slate-200 bg-white/95 p-4 shadow-[0_22px_60px_rgba(93,79,180,0.16)]">
      <div className="mb-5 flex items-center gap-2 text-xs font-bold">
        <ShieldCheck className="size-4" />
        Dashboard
      </div>
      <div className="mb-4 text-sm font-black">账号矩阵 (Accounts)</div>
      <div className="grid grid-cols-3 gap-4">
        {["科技 AI", "主号", "添加新账号"].map((item, index) => (
          <div key={item} className="rounded-lg border border-slate-100 bg-white p-3 shadow-sm">
            <div className="mb-2 flex items-center justify-between">
              <span className="truncate text-xs font-black">{item}</span>
              <span
                className={
                  index < 2
                    ? "size-2 rounded-full bg-emerald-500"
                    : "grid size-6 place-items-center rounded-full bg-[#4b32ff]/10 text-[#4b32ff]"
                }
              >
                {index < 2 ? "" : "+"}
              </span>
            </div>
            <div className="text-[10px] font-semibold text-slate-400">
              {index === 0 ? "科技" : index === 1 ? "AI 治理" : ""}
            </div>
            {index < 2 ? (
              <div className="mt-8 rounded-md bg-[#4b32ff]/8 px-3 py-2 text-center text-[10px] font-bold text-[#4b32ff]">
                Run Account
              </div>
            ) : null}
          </div>
        ))}
      </div>
    </div>
  )
}

function FloatingHotspot() {
  const items = ["实时热点追踪", "账号矩阵管理", "内容合规留痕"]

  return (
    <div className="absolute right-[30px] top-[28px] h-[255px] w-[275px] rotate-2 rounded-xl border border-slate-200 bg-white/95 p-4 shadow-[0_20px_54px_rgba(93,79,180,0.14)]">
      <div className="mb-4 flex items-center justify-between">
        <div className="text-sm font-black text-[#4b32ff]">热点监控</div>
        <Sparkles className="size-4 text-[#4b32ff]" />
      </div>
      <div className="mb-4 rounded-lg bg-slate-50 p-3">
        <div className="text-xs font-black">DeepSeek V4 热点追踪</div>
        <div className="mt-1 text-[10px] font-semibold text-slate-400">实时监控 · 每 1 分钟更新</div>
      </div>
      <div className="space-y-3">
        {items.map((item, index) => (
          <div key={item} className="flex items-center gap-3 text-xs font-black">
            <span className="grid size-5 place-items-center rounded-full bg-amber-400 text-[10px] text-white">{index + 1}</span>
            <span className="truncate">{item}</span>
          </div>
        ))}
      </div>
    </div>
  )
}

function FloatingHistory() {
  const items = [
    "创始人躺平、听泉赏鉴喜茶，张雪峰这步棋打了谁的脸？",
    "1872万网友刷爆热榜：我国航天机器人亮相",
    "美军三航母集结后延中东，伊朗扛不住谁轮番打击？",
    "AI 通用通信协议联盟调停厂商生抢壁垒格局闹没戏...",
  ]

  return (
    <div className="absolute left-[10px] top-[238px] h-[170px] w-[580px] rotate-2 rounded-xl border border-slate-200 bg-white/95 p-5 shadow-[0_22px_60px_rgba(93,79,180,0.15)]">
      <div className="mb-4 text-sm font-black">创作记录 (History)</div>
      {items.map((item, index) => (
        <div key={item} className="grid grid-cols-[52px_1fr_86px] items-center gap-3 py-2 text-xs">
          <span className="font-semibold text-slate-400">draft</span>
          <span className="truncate font-bold">{item}</span>
          <span className="rounded-full bg-slate-100 px-2 py-1 text-center text-[10px] font-bold text-slate-400">
            {index === 0 ? "default" : "科技号 / AI 视角"}
          </span>
        </div>
      ))}
    </div>
  )
}

function FloatingChart() {
  return (
    <div className="absolute bottom-[6px] right-[75px] h-[190px] w-[350px] -rotate-[-3deg] rounded-2xl border border-slate-200 bg-white/95 p-5 shadow-[0_22px_60px_rgba(93,79,180,0.14)]">
      <div className="mb-4 text-sm font-black">热点趋势</div>
      <div className="relative h-[105px]">
        <svg viewBox="0 0 300 100" className="h-full w-full overflow-visible">
          <path
            d="M5 58 C30 75, 38 20, 60 43 S96 86, 124 48 S166 62, 188 50 S213 19, 235 42 S272 6, 295 35"
            fill="none"
            stroke="#4b32ff"
            strokeWidth="3"
          />
          <circle cx="150" cy="52" r="5" fill="#b7adff" stroke="#4b32ff" strokeWidth="2" />
        </svg>
        <div className="absolute left-[145px] top-[-3px] rounded-md bg-white px-2 py-1 text-xs font-black text-[#4b32ff] shadow-lg">
          8,231
        </div>
      </div>
      <div className="mt-1 flex justify-between text-[10px] font-semibold text-slate-400">
        <span>05-07</span>
        <span>05-14</span>
        <span>05-21</span>
        <span>05-28</span>
        <span>06-04</span>
        <span>06-11</span>
      </div>
    </div>
  )
}

function FloatingBadge({ className }: { className?: string }) {
  return (
    <div className={`absolute h-14 w-24 rounded-lg border border-[#d9d3ff] bg-white/55 shadow-sm ${className ?? ""}`}>
      <BarChart3 className="m-4 size-5 text-[#c7bdff]" />
    </div>
  )
}
