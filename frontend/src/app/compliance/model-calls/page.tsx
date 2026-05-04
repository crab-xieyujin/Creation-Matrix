"use client"

import { useState } from "react"
import {
  RefreshCw,
  Search,
  Activity,
  CheckCircle2,
  Clock,
  AlertCircle,
  FileJson,
  Cpu,
  BarChart3,
  ExternalLink,
  ChevronLeft,
  ChevronRight,
  Banknote,
  Layers,
  ShieldCheck,
  TrendingUp,
  Copy,
  X,
  FileText,
  Check
} from "lucide-react"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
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
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { cn } from "@/lib/utils"

interface ModelCall {
  id: string
  content_id: string
  timestamp: string
  model_name: string
  version: string
  provider: string
  caller: string
  type: string
  duration: string
  status: "成功" | "失败" | "超时"
  error_code: string
  risk_disposal: string
  request_tokens: number
  cached_tokens: number
  response_tokens: number
  total_tokens: number
}

const MOCK_CALLS: ModelCall[] = [
  {
    id: "CALL-20260502001",
    content_id: "AI20260502001",
    timestamp: "2026-05-02 15:30:45",
    model_name: "GPT-4o",
    version: "v2.1.0",
    provider: "OpenAI",
    caller: "智能客服-小程序",
    type: "chat/completions",
    duration: "842ms",
    status: "成功",
    error_code: "-",
    risk_disposal: "机审通过",
    request_tokens: 1256,
    cached_tokens: 512,
    response_tokens: 2048,
    total_tokens: 3816
  },
  {
    id: "CALL-20260502002",
    content_id: "AI20260502002",
    timestamp: "2026-05-02 15:30:12",
    model_name: "DeepSeek-R1",
    version: "v1.3.2",
    provider: "DeepSeek",
    caller: "内容创作平台",
    type: "chat/completions",
    duration: "1286ms",
    status: "成功",
    error_code: "-",
    risk_disposal: "正常展示",
    request_tokens: 2048,
    cached_tokens: 0,
    response_tokens: 3276,
    total_tokens: 5324
  },
  {
    id: "CALL-20260502003",
    content_id: "AI20260502003",
    timestamp: "2026-05-02 15:29:58",
    model_name: "Embedding-3",
    version: "v1.0.1",
    provider: "OpenAI",
    caller: "知识库服务",
    type: "embeddings",
    duration: "312ms",
    status: "成功",
    error_code: "-",
    risk_disposal: "机审通过",
    request_tokens: 512,
    cached_tokens: 256,
    response_tokens: 0,
    total_tokens: 768
  },
  {
    id: "CALL-20260502004",
    content_id: "AI20260502004",
    timestamp: "2026-05-02 15:29:18",
    model_name: "GLM-4-Plus",
    version: "v1.6.0",
    provider: "ZhipuAI",
    caller: "AI助手-Web",
    type: "chat/completions",
    duration: "1024ms",
    status: "失败",
    error_code: "500",
    risk_disposal: "--",
    request_tokens: 1536,
    cached_tokens: 0,
    response_tokens: 2048,
    total_tokens: 3584
  }
]

export default function ModelCallsPage() {
  const [calls] = useState<ModelCall[]>(MOCK_CALLS)
  const [keyword, setKeyword] = useState("")
  const [modelFilter, setModelFilter] = useState("全部模型")
  const [statusFilter, setStatusFilter] = useState("全部状态")
  const [selectedCall, setSelectedCall] = useState<ModelCall | null>(null)
  const [isDetailOpen, setIsDetailOpen] = useState(false)

  const filteredCalls = calls.filter(c =>
    (c.id.includes(keyword) || c.content_id.includes(keyword) || c.model_name.includes(keyword)) &&
    (modelFilter === "全部模型" || c.model_name === modelFilter) &&
    (statusFilter === "全部状态" || c.status === statusFilter)
  )

  const renderStatusBadge = (status: string) => {
    switch (status) {
      case "成功":
        return <Badge className="bg-emerald-50 text-emerald-600 border-emerald-100 rounded-full flex items-center gap-1 w-fit px-2 py-0.5"><CheckCircle2 className="size-3" />成功</Badge>
      case "失败":
        return <Badge className="bg-rose-50 text-rose-600 border-rose-100 rounded-full flex items-center gap-1 w-fit px-2 py-0.5"><AlertCircle className="size-3" />失败</Badge>
      case "超时":
        return <Badge className="bg-amber-50 text-amber-600 border-amber-100 rounded-full flex items-center gap-1 w-fit px-2 py-0.5"><Clock className="size-3" />超时</Badge>
      default:
        return <Badge variant="outline">{status}</Badge>
    }
  }

  return (
    <div className="flex min-h-screen flex-col bg-slate-50/60 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-[20px] border border-slate-200 bg-white">
        <ComplianceHeader
          title="模型调用记录"
          actions={
            <Button variant="ghost" size="icon" className="text-slate-500">
              <RefreshCw className="size-4" />
            </Button>
          }
        />

        <div className="flex-1 overflow-auto px-6 py-6">
          <div className="space-y-6">
            {/* Stats Section - Strict alignment with sensitive-rules */}
            <section className="grid gap-4 lg:grid-cols-6">
              <StatCard
                icon={<Layers className="size-5 text-blue-600" />}
                label="总调用次数"
                value="128,560"
                tone="blue"
              />
              <StatCard
                icon={<CheckCircle2 className="size-5 text-emerald-600" />}
                label="成功调用次数"
                value="120,326"
                tone="emerald"
              />
              <StatCard
                icon={<AlertCircle className="size-5 text-rose-600" />}
                label="失败调用次数"
                value="6,892"
                tone="rose"
              />
              <StatCard
                icon={<Clock className="size-5 text-indigo-600" />}
                label="平均响应时长"
                value="1,256 ms"
                tone="indigo"
              />
              <StatCard
                icon={<BarChart3 className="size-5 text-violet-600" />}
                label="Token 消耗总量"
                value="2,685,739,812"
                tone="violet"
              />
              <StatCard
                icon={<Banknote className="size-5 text-orange-500" />}
                label="调用费用估算"
                value="¥ 45,678.92"
                tone="orange"
              />
            </section>

            {/* Filter Bar - Strict alignment with sensitive-rules */}
            <section className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
              <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
                <Select value={modelFilter} onValueChange={setModelFilter}>
                  <SelectTrigger className="h-11 w-full rounded-xl border-slate-200 bg-white px-4 sm:w-44">
                    <SelectValue placeholder="模型选择" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="全部模型">全部模型</SelectItem>
                    <SelectItem value="GPT-4o">GPT-4o</SelectItem>
                    <SelectItem value="Doubao-Pro">Doubao-Pro</SelectItem>
                    <SelectItem value="Claude-3.5-Sonnet">Claude-3.5</SelectItem>
                  </SelectContent>
                </Select>
                <Select value={statusFilter} onValueChange={setStatusFilter}>
                  <SelectTrigger className="h-11 w-full rounded-xl border-slate-200 bg-white px-4 sm:w-40">
                    <SelectValue placeholder="返回状态" />
                  </SelectTrigger>
                  <SelectContent>
                    <SelectItem value="全部状态">全部状态</SelectItem>
                    <SelectItem value="成功">成功</SelectItem>
                    <SelectItem value="失败">失败</SelectItem>
                    <SelectItem value="超时">超时</SelectItem>
                  </SelectContent>
                </Select>
              </div>

              <div className="relative w-full lg:w-[280px]">
                <Search className="pointer-events-none absolute right-4 top-1/2 size-4 -translate-y-1/2 text-slate-300" />
                <Input
                  placeholder="搜索调用编号、内容编号"
                  className="h-11 rounded-xl border-slate-200 bg-white pr-10 text-sm focus:ring-violet-500"
                  value={keyword}
                  onChange={(e) => setKeyword(e.target.value)}
                />
              </div>
            </section>

            {/* Table Section - Strict alignment with sensitive-rules */}
            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white">
              <Table>
                <TableHeader className="bg-slate-50/50">
                  <TableRow className="h-14 border-slate-100 hover:bg-transparent">
                    <TableHead className="px-6 font-semibold text-[14px] text-slate-900 whitespace-nowrap">调用时间</TableHead>
                    <TableHead className="font-semibold text-[14px] text-slate-900 whitespace-nowrap">模型名称</TableHead>
                    <TableHead className="font-semibold text-[14px] text-slate-900 whitespace-nowrap">调用方</TableHead>
                    <TableHead className="font-semibold text-[14px] text-slate-900 whitespace-nowrap">接口类型</TableHead>
                    <TableHead className="font-semibold text-[14px] text-slate-900 whitespace-nowrap text-right">输入 Token</TableHead>
                    <TableHead className="font-semibold text-[14px] text-slate-900 whitespace-nowrap text-right">输出 Token</TableHead>
                    <TableHead className="font-semibold text-[14px] text-slate-900 whitespace-nowrap text-right">总 Token</TableHead>
                    <TableHead className="font-semibold text-[14px] text-slate-900 whitespace-nowrap text-right">响应时长(ms)</TableHead>
                    <TableHead className="font-semibold text-[14px] text-slate-900 whitespace-nowrap">调用状态</TableHead>
                    <TableHead className="font-semibold text-[14px] text-slate-900 whitespace-nowrap">错误码</TableHead>
                    <TableHead className="text-center px-6 font-semibold text-[14px] text-slate-900 whitespace-nowrap">操作</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {filteredCalls.map((call) => (
                    <TableRow key={call.id} className="h-16 border-slate-100 hover:bg-slate-50/30 transition-colors">
                      <TableCell className="px-6 text-slate-500 font-mono text-[13px] whitespace-nowrap">{call.timestamp}</TableCell>
                      <TableCell>
                        <div className="flex flex-col min-w-[120px]">
                          <span className="font-bold text-slate-700 text-[13px]">{call.model_name}</span>
                          <span className="text-[11px] text-slate-400 font-medium tracking-tight uppercase">{call.version}</span>
                        </div>
                      </TableCell>
                      <TableCell>
                        <span className="text-[13px] text-slate-600 font-medium whitespace-nowrap">{call.caller}</span>
                      </TableCell>
                      <TableCell>
                        <span className="text-[13px] text-slate-500 font-mono whitespace-nowrap">{call.type}</span>
                      </TableCell>
                      <TableCell className="text-right font-mono text-[13px] text-slate-600">{call.request_tokens.toLocaleString()}</TableCell>
                      <TableCell className="text-right font-mono text-[13px] text-slate-600">{call.response_tokens.toLocaleString()}</TableCell>
                      <TableCell className="text-right font-mono text-[13px] font-bold text-slate-700">{call.total_tokens.toLocaleString()}</TableCell>
                      <TableCell className="text-right">
                        <span className={cn(
                          "text-[13px] font-mono font-medium",
                          parseInt(call.duration) > 2000 ? "text-amber-600" : "text-slate-600"
                        )}>
                          {call.duration.replace('ms', '')}
                        </span>
                      </TableCell>
                      <TableCell>{renderStatusBadge(call.status)}</TableCell>
                      <TableCell className="text-[13px] text-slate-400 font-mono">{call.error_code}</TableCell>
                      <TableCell className="text-center px-6">
                        <button
                          type="button"
                          className="text-violet-600 transition hover:text-violet-500 font-bold text-[13px] whitespace-nowrap"
                          onClick={() => {
                            setSelectedCall(call)
                            setIsDetailOpen(true)
                          }}
                        >
                          查看详情
                        </button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>

              {/* Pagination Mock - Strict alignment */}
              <div className="flex items-center justify-between border-t border-slate-100 px-6 py-4 bg-slate-50/30">
                <div className="text-sm text-slate-500">共 {filteredCalls.length} 条记录</div>
                <div className="flex items-center gap-2">
                  <Button variant="outline" size="icon" className="size-8 rounded-lg" disabled>
                    <ChevronLeft className="size-4" />
                  </Button>
                  <Button variant="outline" size="sm" className="h-8 w-8 rounded-lg bg-violet-600 text-white border-violet-600">1</Button>
                  <Button variant="outline" size="icon" className="size-8 rounded-lg" disabled>
                    <ChevronRight className="size-4" />
                  </Button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Detail Dialog - Redesigned for High Fidelity Monitoring */}
      <Dialog open={isDetailOpen} onOpenChange={setIsDetailOpen}>
        <DialogContent className="max-w-[1000px] rounded-[24px] p-0 overflow-hidden border-none shadow-2xl bg-white flex flex-col h-[85vh]">
          <DialogHeader className="px-8 py-5 border-b border-slate-100 flex-shrink-0">
            <div className="flex items-center justify-between">
              <DialogTitle className="text-xl font-bold text-slate-900 flex items-center gap-2">
                <FileJson className="size-5 text-violet-600" />
                调用详情审计
              </DialogTitle>
            </div>
          </DialogHeader>

          <div className="flex flex-1 overflow-hidden">
            {/* Left Sidebar - Basic Info */}
            <aside className="w-[300px] border-r border-slate-100 bg-slate-50/30 p-6 overflow-y-auto shrink-0">
              <h3 className="text-sm font-bold text-slate-900 mb-6 flex items-center gap-2">
                <div className="w-1 h-4 bg-violet-600 rounded-full" />
                基本信息
              </h3>
              <div className="space-y-5">
                <InfoItem label="Trace ID" value={selectedCall?.id.replace('CALL', 'trace')} copyable />
                <InfoItem label="请求 ID" value={selectedCall?.id.replace('CALL', 'req')} copyable />
                <InfoItem label="调用时间" value={selectedCall?.timestamp} />
                <InfoItem label="模型名称 / 版本" value={`${selectedCall?.model_name} / ${selectedCall?.version}`} />
                <InfoItem label="调用方" value={selectedCall?.caller} />
                <InfoItem label="发起用户" value="user_10001 (张三)" />
                <InfoItem label="接口类型" value={selectedCall?.type} isCode />
                <div className="space-y-1.5">
                  <div className="text-[12px] text-slate-400 font-medium">调用状态</div>
                  {selectedCall && renderStatusBadge(selectedCall.status)}
                </div>
                <InfoItem label="响应时长" value={selectedCall?.duration} />
              </div>
            </aside>

            {/* Right Content - Tabbed Audit Info */}
            <main className="flex-1 flex flex-col overflow-hidden bg-white">
              <Tabs defaultValue="request" className="flex-1 flex flex-col">
                <TabsList className="bg-transparent border-b border-slate-100 rounded-none h-14 px-8 justify-start gap-8 flex-shrink-0">
                  <TabsTrigger value="request" className="h-full border-b-2 border-transparent data-[state=active]:border-violet-600 data-[state=active]:bg-transparent rounded-none px-0 text-sm font-bold text-slate-500 data-[state=active]:text-violet-600 transition-all">请求信息</TabsTrigger>
                  <TabsTrigger value="response" className="h-full border-b-2 border-transparent data-[state=active]:border-violet-600 data-[state=active]:bg-transparent rounded-none px-0 text-sm font-bold text-slate-500 data-[state=active]:text-violet-600 transition-all">响应信息</TabsTrigger>
                  <TabsTrigger value="token" className="h-full border-b-2 border-transparent data-[state=active]:border-violet-600 data-[state=active]:bg-transparent rounded-none px-0 text-sm font-bold text-slate-500 data-[state=active]:text-violet-600 transition-all">Token 明细</TabsTrigger>
                  <TabsTrigger value="trace" className="h-full border-b-2 border-transparent data-[state=active]:border-violet-600 data-[state=active]:bg-transparent rounded-none px-0 text-sm font-bold text-slate-500 data-[state=active]:text-violet-600 transition-all">调用链路</TabsTrigger>
                </TabsList>

                <div className="flex-1 overflow-y-auto p-8">
                  <TabsContent value="request" className="mt-0 space-y-6">
                    <section className="space-y-4">
                      <div className="flex items-center justify-between">
                        <h4 className="text-sm font-bold text-slate-700">请求参数</h4>
                        <CopyButton text={`{
  "model": "${selectedCall?.model_name}",
  "messages": [
    { "role": "system", "content": "你是一个智能助手" },
    { "role": "user", "content": "帮我写一段产品介绍文档" }
  ],
  "temperature": 0.7,
  "max_tokens": 1024,
  "stream": false,
  "top_p": 1,
  "frequency_penalty": 0,
  "presence_penalty": 0
}`} />
                      </div>
                      <CodeBlock code={`{
  "model": "${selectedCall?.model_name}",
  "messages": [
    { "role": "system", "content": "你是一个智能助手" },
    { "role": "user", "content": "帮我写一段产品介绍文档" }
  ],
  "temperature": 0.7,
  "max_tokens": 1024,
  "stream": false,
  "top_p": 1,
  "frequency_penalty": 0,
  "presence_penalty": 0
}`} color="emerald" />
                    </section>

                    <section className="space-y-4">
                      <div className="flex items-center justify-between">
                        <h4 className="text-sm font-bold text-slate-700">请求头信息</h4>
                        <CopyButton text={`{
  "Content-Type": "application/json",
  "Authorization": "Bearer sk-****",
  "X-Request-ID": "${selectedCall?.id.replace('CALL', 'req')}"
}`} />
                      </div>
                      <CodeBlock code={`{
  "Content-Type": "application/json",
  "Authorization": "Bearer sk-****",
  "X-Request-ID": "${selectedCall?.id.replace('CALL', 'req')}"
}`} color="slate" />
                    </section>
                  </TabsContent>

                  <TabsContent value="response" className="mt-0 space-y-6">
                    <section className="space-y-4">
                      <div className="flex items-center justify-between">
                        <h4 className="text-sm font-bold text-slate-700">响应结果</h4>
                        <CopyButton text={`{
  "id": "chatcmpl-923...",
  "object": "chat.completion",
  "created": 171465...,
  "model": "${selectedCall?.model_name}",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant", 
      "content": "这款新产品采用了最新的矩阵控制技术..."
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": ${selectedCall?.request_tokens},
    "completion_tokens": ${selectedCall?.response_tokens},
    "total_tokens": ${selectedCall?.total_tokens}
  }
}`} />
                      </div>
                      <CodeBlock code={`{
  "id": "chatcmpl-923...",
  "object": "chat.completion",
  "created": 171465...,
  "model": "${selectedCall?.model_name}",
  "choices": [{
    "index": 0,
    "message": {
      "role": "assistant", 
      "content": "这款新产品采用了最新的矩阵控制技术..."
    },
    "finish_reason": "stop"
  }],
  "usage": {
    "prompt_tokens": ${selectedCall?.request_tokens},
    "completion_tokens": ${selectedCall?.response_tokens},
    "total_tokens": ${selectedCall?.total_tokens}
  }
}`} color="blue" />
                    </section>
                  </TabsContent>

                  <TabsContent value="token" className="mt-0">
                    <div className="grid gap-6">
                      <div className="grid grid-cols-4 gap-4">
                        <TokenCard label="输入 Token" value={selectedCall?.request_tokens || 0} unit="tokens" sub="Prompt Tokens" />
                        <TokenCard label="缓存命中" value={selectedCall?.cached_tokens || 0} unit="tokens" sub="Cached Tokens" tone="emerald" />
                        <TokenCard label="输出 Token" value={selectedCall?.response_tokens || 0} unit="tokens" sub="Completion Tokens" />
                        <TokenCard label="总计 Token" value={selectedCall?.total_tokens || 0} unit="tokens" sub="Total Usage" primary />
                      </div>

                      <div className="rounded-2xl border border-slate-100 bg-slate-50/50 p-6 space-y-4">
                        <h4 className="text-sm font-bold text-slate-900">费用计算明细</h4>
                        <div className="space-y-3">
                          <div className="flex items-center justify-between text-sm">
                            <span className="text-slate-500">输入费用 (¥0.01 / 1k tokens)</span>
                            <span className="font-mono text-slate-700">楼 {((selectedCall?.request_tokens || 0) * 0.00001).toFixed(4)}</span>
                          </div>
                          <div className="flex items-center justify-between text-sm">
                            <span className="text-slate-500">输出费用 (¥0.03 / 1k tokens)</span>
                            <span className="font-mono text-slate-700">楼 {((selectedCall?.response_tokens || 0) * 0.00003).toFixed(4)}</span>
                          </div>
                          <div className="h-px bg-slate-200" />
                          <div className="flex items-center justify-between">
                            <span className="font-bold text-slate-900">总计估算费用</span>
                            <span className="font-mono font-bold text-violet-600">¥ {(((selectedCall?.request_tokens || 0) * 0.00001) + ((selectedCall?.response_tokens || 0) * 0.00003)).toFixed(4)}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </TabsContent>

                  <TabsContent value="trace" className="mt-0">
                    <div className="space-y-8 py-4">
                      <TraceStep title="应用发起请求" time="15:30:44.200" status="success" desc="智能客服-小程序 模块正常调用" />
                      <TraceStep title="API 网关转发" time="15:30:44.205" status="success" desc="通过内部网关节点: cn-hangzhou-01" />
                      <TraceStep title="合规引擎前置检测" time="15:30:44.210" status="success" desc="前置敏感词检测通过" />
                      <TraceStep title="第三方模型响应" time={selectedCall?.timestamp.split(' ')[1] || ""} status={selectedCall?.status === "失败" ? "error" : "success"} desc={`${selectedCall?.provider} 响应耗时: ${selectedCall?.duration}`} />
                      <TraceStep title="合规引擎后置检测" time="15:30:45.050" status="success" desc="返回内容风险等级: 低" isLast />
                    </div>
                  </TabsContent>
                </div>
              </Tabs>
            </main>
          </div>

          <DialogFooter className="px-8 py-4 bg-slate-50/50 border-t border-slate-100 flex-shrink-0">
            <Button onClick={() => setIsDetailOpen(false)} className="rounded-xl px-10 font-bold text-xs h-10 transition-all">
              关闭窗口
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function InfoItem({ label, value, copyable = false, isCode = false }: { label: string, value?: string, copyable?: boolean, isCode?: boolean }) {
  const [copied, setCopied] = useState(false)

  const handleCopy = () => {
    if (!value) return
    navigator.clipboard.writeText(value)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <div className="space-y-1.5">
      <div className="text-[12px] text-slate-400 font-medium">{label}</div>
      <div className="flex items-center gap-2 group">
        <span className={cn(
          "text-[13px] font-medium text-slate-700",
          isCode && "font-mono bg-slate-100 px-1.5 py-0.5 rounded text-[12px]"
        )}>
          {value || "--"}
        </span>
        {copyable && (
          <button
            className={cn(
              "transition-all",
              copied ? "text-emerald-500 opacity-100" : "opacity-0 group-hover:opacity-100 text-slate-300 hover:text-violet-600"
            )}
            onClick={handleCopy}
          >
            {copied ? <Check className="size-3" /> : <Copy className="size-3" />}
          </button>
        )}
      </div>
    </div>
  )
}

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false)

  const handleCopy = () => {
    navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  return (
    <Button
      variant="ghost"
      size="sm"
      className={cn(
        "h-7 text-[10px] gap-1 transition-all",
        copied ? "text-emerald-500 bg-emerald-50 hover:bg-emerald-100" : "text-slate-400 hover:text-violet-600"
      )}
      onClick={handleCopy}
    >
      {copied ? <Check className="size-3" /> : <Copy className="size-3" />}
      {copied ? "已复制" : "复制"}
    </Button>
  )
}

function CodeBlock({ code, color = "slate" }: { code: string, color?: "emerald" | "slate" | "blue" }) {
  const colors = {
    emerald: "text-emerald-500",
    slate: "text-slate-400",
    blue: "text-blue-400"
  }

  return (
    <div className="bg-slate-950 rounded-2xl p-6 font-mono text-[12px] leading-relaxed relative overflow-hidden group">
      <div className={cn("absolute left-0 top-0 w-1 h-full", color === "emerald" ? "bg-emerald-500" : color === "blue" ? "bg-blue-500" : "bg-slate-500")} />
      <pre className={cn("whitespace-pre-wrap", colors[color])}>
        {code}
      </pre>
    </div>
  )
}

function TokenCard({ label, value, unit, sub, primary = false, tone = "default" }: { label: string, value: number, unit: string, sub: string, primary?: boolean, tone?: "default" | "emerald" }) {
  return (
    <div className={cn(
      "p-5 rounded-2xl border transition-all",
      primary ? "bg-violet-600 border-violet-600 text-white shadow-lg shadow-violet-200" :
        tone === "emerald" ? "bg-emerald-50 border-emerald-100 text-emerald-900" :
          "bg-white border-slate-100 text-slate-900"
    )}>
      <div className={cn(
        "text-[11px] font-bold uppercase tracking-wider",
        primary ? "text-violet-100" :
          tone === "emerald" ? "text-emerald-600" :
            "text-slate-400"
      )}>{label}</div>
      <div className="mt-2 flex items-baseline gap-1">
        <span className="text-2xl font-bold font-mono">{value.toLocaleString()}</span>
        <span className={cn("text-[10px]", primary ? "text-violet-200" : "text-slate-400")}>{unit}</span>
      </div>
      <div className={cn("mt-1 text-[10px] font-medium", primary ? "text-violet-200" : "text-slate-300")}>{sub}</div>
    </div>
  )
}

function TraceStep({ title, time, status, desc, isLast = false }: { title: string, time: string, status: "success" | "error", desc: string, isLast?: boolean }) {
  return (
    <div className="flex gap-4 relative">
      {!isLast && <div className="absolute left-[7px] top-[24px] w-[2px] h-[calc(100%+8px)] bg-slate-100" />}
      <div className={cn(
        "size-4 rounded-full border-2 mt-1 z-10 bg-white",
        status === "success" ? "border-emerald-500" : "border-rose-500"
      )} />
      <div className="flex-1 space-y-1 pb-4">
        <div className="flex items-center justify-between">
          <span className="text-sm font-bold text-slate-700">{title}</span>
          <span className="text-xs font-mono text-slate-400">{time}</span>
        </div>
        <p className="text-xs text-slate-500 leading-relaxed">{desc}</p>
      </div>
    </div>
  )
}

function StatCard({
  icon,
  label,
  value,
  tone,
}: {
  icon: React.ReactNode
  label: string
  value: string
  tone: "violet" | "emerald" | "orange" | "blue"
}) {
  const toneClass = {
    violet: "bg-violet-50",
    emerald: "bg-emerald-50",
    orange: "bg-orange-50",
    blue: "bg-blue-50",
  }[tone]

  return (
    <div className="rounded-2xl border border-slate-200 bg-white px-5 py-6 shadow-sm hover:shadow-md transition-all">
      <div className="flex items-center gap-4">
        <div className={cn("flex size-12 items-center justify-center rounded-full", toneClass)}>
          {icon}
        </div>
        <div>
          <div className="text-[18px] font-bold text-slate-900">{value}</div>
          <div className="mt-1 text-sm text-slate-500 font-medium">{label}</div>
        </div>
      </div>
    </div>
  )
}