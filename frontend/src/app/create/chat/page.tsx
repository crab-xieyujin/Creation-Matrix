"use client"

import { useState, useRef, useEffect, useMemo, Suspense } from "react"
import { useSearchParams, useRouter } from "next/navigation"
import {
  Send,
  Trash2,
  Bot,
  ArrowLeft,
  Sparkles,
  Check,
  ChevronDown
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { cn } from "@/lib/utils"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Separator } from "@/components/ui/separator"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8081"

// ??????????????? API ??
interface Writer {
  id: number
  name: string
  avatar: string
  direction: string
  bio?: string
  systemPrompt: string
  skills?: string[]
}

const ALL_WRITERS: Writer[] = [
  {
    id: 1,
    name: "墨染青衣",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Annie",
    direction: "情感成长",
    bio: "细腻感性的情感治愈系作家，擅长洞察人心。",
    systemPrompt: "你是一个温柔细腻的情感作家...",
  },
  {
    id: 2,
    name: "江湖笔客",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Jack",
    direction: "时事评论",
    bio: "辞藻犀利、见地独到的时事评论员。",
    systemPrompt: "你是一个犀利冷静的评论家...",
  },
  {
    id: 3,
    name: "旅行达人",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Sara",
    direction: "旅行攻略",
    systemPrompt: "你是一个热衷于探索世界的旅行达人...",
  },
  {
    id: 4,
    name: "科技观察者",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Felix",
    direction: "科技数码",
    systemPrompt: "你是一个专业的科技测评博主...",
  }
]

interface Message {
  id: string
  role: "user" | "assistant"
  content: string
  timestamp: string
  agentName?: string
}

interface ModelConfig {
  id: string
  name: string
  provider: string
  status: string
}

const createConversationId = () => {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID()
  }
  return `conv-${Date.now()}-${Math.random().toString(36).slice(2)}`
}

const getModelIcon = (provider = "", name = "") => {
  const label = `${provider} ${name}`.toLowerCase()
  if (label.includes("智谱") || label.includes("zhipu") || label.includes("glm")) return "智"
  if (label.includes("doubao") || label.includes("豆包") || label.includes("volc")) return "豆"
  if (label.includes("openai") || label.includes("gpt")) return "O"
  if (label.includes("claude") || label.includes("anthropic")) return "C"
  if (label.includes("gemini") || label.includes("google")) return "G"
  return "AI"
}

function ChatContent() {
  const searchParams = useSearchParams()
  const router = useRouter()
  const agentId = searchParams.get("agentId")

  const selectedAgent = useMemo(
    () => (agentId ? ALL_WRITERS.find((writer) => writer.id.toString() === agentId) ?? null : null),
    [agentId]
  )
  const [models, setModels] = useState<ModelConfig[]>([])
  const [selectedModel, setSelectedModel] = useState<ModelConfig | null>(null)
  const [isLoadingModels, setIsLoadingModels] = useState(true)
  const [conversationId, setConversationId] = useState("")
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [isTyping, setIsTyping] = useState(false)
  const scrollRef = useRef<HTMLDivElement>(null)
  const conversationStorageKey = useMemo(
    () => `toutiao:create-chat:${agentId ?? "general"}`,
    [agentId]
  )

  // 根据 URL 参数初始化 Agent
  useEffect(() => {
    let isMounted = true

    const fetchModels = async () => {
      try {
        const response = await fetch(`${API_BASE}/api/settings/models`)
        if (!response.ok) {
          throw new Error("Failed to load models")
        }
        const data = await response.json()
        const activeModels = Array.isArray(data)
          ? data.filter((model) => model.status === "active")
          : []
        if (!isMounted) return
        setModels(activeModels)
        setSelectedModel((current) => {
          if (current && activeModels.some((model) => model.id === current.id)) {
            return current
          }
          return activeModels[0] ?? null
        })
      } catch (error) {
        console.error("Failed to load models:", error)
        if (isMounted) {
          setModels([])
          setSelectedModel(null)
        }
      } finally {
        if (isMounted) {
          setIsLoadingModels(false)
        }
      }
    }

    void fetchModels()

    return () => {
      isMounted = false
    }
  }, [])

  // 消息更新后滚动到底部
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages, isTyping])

  useEffect(() => {
    const loadConversationId = () => {
      let storedId = window.localStorage.getItem(conversationStorageKey)
      if (!storedId) {
        storedId = createConversationId()
        window.localStorage.setItem(conversationStorageKey, storedId)
      }
      setConversationId(storedId)
    }

    void Promise.resolve().then(loadConversationId)
  }, [conversationStorageKey])

  useEffect(() => {
    if (!conversationId) return

    let isMounted = true
    const fetchConversation = async () => {
      try {
        const response = await fetch(`${API_BASE}/api/conversations/${conversationId}/messages`)
        if (!response.ok) return
        const data = await response.json()
        if (!isMounted || !Array.isArray(data.messages)) return
        setMessages(data.messages.map((message: { role: "user" | "assistant"; content: string; created_at?: string }, index: number) => ({
          id: `${conversationId}-${index}`,
          role: message.role,
          content: message.content,
          timestamp: message.created_at
            ? new Date(message.created_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
            : "",
          agentName: message.role === "assistant" ? selectedAgent?.name || "AI 鍔╂墜" : undefined
        })))
      } catch (error) {
        console.error("Failed to load conversation:", error)
      }
    }

    void fetchConversation()

    return () => {
      isMounted = false
    }
  }, [conversationId, selectedAgent?.name])

const handleSend = async () => {
  if (!input.trim()) return
  if (!selectedModel) return
  if (!conversationId) return

  const userMsg: Message = {
    id: Date.now().toString(),
    role: "user",
    content: input,
    timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  }

  setMessages(prev => [...prev, userMsg])
  setInput("")
  setIsTyping(true)

  try {
    const response = await fetch(`${API_BASE}/api/conversations/${conversationId}/messages`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        content: userMsg.content,
        system_prompt: selectedAgent?.systemPrompt || "你是一个专业的内容创作助手。",
        skills: selectedAgent?.skills || [],
        model: selectedModel.id
      })
    })

    const data = await response.json()

    if (data.status === "success") {
      const aiMsg: Message = {
        id: Date.now().toString(),
        role: "assistant",
        content: data.content,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        agentName: selectedAgent?.name || "AI 助手"
      }
      setMessages(prev => [...prev, aiMsg])
    } else {
      throw new Error(data.detail || "请求失败")
    }
  } catch (error) {
    console.error("Chat error:", error)
    const message = error instanceof Error ? error.message : "请求失败"
    const errorMsg: Message = {
      id: Date.now().toString(),
      role: "assistant",
      content: `抱歉，通讯中断了：${message}`,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      agentName: "系统"
    }
    setMessages(prev => [...prev, errorMsg])
  } finally {
    setIsTyping(false)
  }
}

const handleClearConversation = () => {
  const nextId = createConversationId()
  window.localStorage.setItem(conversationStorageKey, nextId)
  setConversationId(nextId)
  setMessages([])
}

return (
  <div className="flex flex-col h-full bg-white overflow-hidden relative">
    {/* Header */}
    <header className="h-16 flex items-center justify-between px-6 border-b border-slate-100 shrink-0">
      <div className="flex items-center gap-4">
        {selectedAgent ? (
          <div className="flex items-center gap-3 animate-in fade-in slide-in-from-left-2 duration-300">
            <Button
              variant="ghost"
              size="icon"
              className="size-8 rounded-full text-slate-400"
              onClick={() => router.push("/create/chat")}
            >
              <ArrowLeft className="size-4" />
            </Button>
            <Avatar className="size-9 border border-violet-100 ring-2 ring-violet-50">
              <AvatarImage src={selectedAgent.avatar} />
              <AvatarFallback>{selectedAgent.name[0]}</AvatarFallback>
            </Avatar>
            <div>
              <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                {selectedAgent.name}
                <Badge variant="outline" className="text-[10px] h-4 px-1 bg-violet-50 text-violet-600 border-violet-100">Agent 模式</Badge>
              </div>
              <div className="text-[10px] text-slate-400 font-medium">{selectedAgent.direction} 创作专家</div>
            </div>
          </div>
        ) : (
            <div className="flex items-center gap-3">
              <div className="size-9 rounded-xl bg-slate-900 flex items-center justify-center text-white shadow-sm">
                <Sparkles className="size-5" />
              </div>
              <div>
                <div className="text-sm font-bold text-slate-900">通用创作助手</div>
                <div className="text-[10px] text-slate-400 font-medium">选择写手或直接开始对话</div>
              </div>
            </div>
          )}
        </div>

        <div className="flex items-center gap-2">
          <Button 
            variant="ghost" 
            size="sm" 
            className="rounded-lg text-slate-500 hover:text-rose-600 hover:bg-rose-50 font-bold text-xs gap-2"
            onClick={handleClearConversation}
          >
            <Trash2 className="size-3.5" />
            清空对话
          </Button>
          <Separator orientation="vertical" className="h-4 mx-2" />
          <SidebarTrigger className="text-slate-400" />
        </div>
      </header>

    {/* Chat Content */}
    <ScrollArea className="flex-1 bg-[#F9FAFB]/50" viewportRef={scrollRef}>
      <div className="max-w-4xl mx-auto py-10 px-6 space-y-8">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center py-20 text-center space-y-6">
            <div className={cn(
              "size-20 rounded-[32px] flex items-center justify-center shadow-xl animate-bounce duration-[2000ms]",
              selectedAgent ? "bg-violet-600 text-white" : "bg-slate-900 text-white"
            )}>
              {selectedAgent ? <Bot className="size-10" /> : <Sparkles className="size-10" />}
            </div>
            <div className="space-y-2 max-w-md">
              <h2 className="text-2xl font-bold text-slate-900">
                {selectedAgent ? `正在与 ${selectedAgent.name} 对话` : "开始内容创作"}
              </h2>
              <p className="text-sm text-slate-500 leading-relaxed">
                {selectedAgent
                  ? selectedAgent.bio || "这位写手将帮你完成内容创作。"
                  : "管理灵感、选题和创作思路，快速开始一次写作对话。"}
              </p>
            </div>
            {!selectedAgent && (
              <div className="grid grid-cols-2 gap-3 w-full max-w-sm">
                <QuickCommand label="写一篇今日头条科技热点" onClick={setInput} />
                <QuickCommand label="帮我写一段小红书文案" onClick={setInput} />
                <QuickCommand label="策划一个短视频脚本" onClick={setInput} />
                <QuickCommand label="拟写 5 个爆款标题" onClick={setInput} />
              </div>
            )}
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            className={cn(
              "flex gap-4 animate-in fade-in slide-in-from-bottom-2 duration-300",
              msg.role === "user" ? "flex-row-reverse" : "flex-row"
            )}
          >
            <Avatar className={cn(
              "size-10 border shadow-sm shrink-0 mt-1",
              msg.role === "user" ? "border-slate-200" : (selectedAgent ? "border-violet-100 bg-violet-50" : "border-slate-200 bg-slate-900")
            )}>
              <AvatarImage src={msg.role === "user" ? "" : selectedAgent?.avatar} />
              <AvatarFallback className={cn(
                "font-bold text-xs",
                msg.role === "user" ? "bg-slate-100 text-slate-500" : (selectedAgent ? "bg-violet-100 text-violet-600" : "bg-slate-900 text-white")
              )}>
                {msg.role === "user" ? "ME" : "AI"}
              </AvatarFallback>
            </Avatar>

            <div className={cn(
              "flex flex-col max-w-[85%]",
              msg.role === "user" ? "items-end" : "items-start"
            )}>
              <div className="flex items-center gap-2 mb-1.5 px-1">
                <span className="text-[11px] font-bold text-slate-900">{msg.role === "user" ? "我" : msg.agentName}</span>
                  < span className="text-[10px] text-slate-400">{msg.timestamp}</span>
              </div>
              <div className={cn(
                "px-5 py-3 rounded-[24px] text-[14px] leading-relaxed shadow-sm whitespace-pre-wrap",
                msg.role === "user"
                  ? (selectedAgent ? "bg-violet-600 text-white rounded-tr-none" : "bg-slate-900 text-white rounded-tr-none")
                  : "bg-white border border-slate-100 text-slate-800 rounded-tl-none"
              )}>
                {msg.content}
              </div>
            </div>
          </div>
        ))}

        {isTyping && (
          <div className="flex gap-4 animate-in fade-in duration-300">
            <Avatar className={cn(
              "size-10 border shadow-sm shrink-0",
              selectedAgent ? "border-violet-100 bg-violet-50" : "border-slate-200 bg-slate-900"
            )}>
              <AvatarImage src={selectedAgent?.avatar} />
              <AvatarFallback className={selectedAgent ? "bg-violet-100 text-violet-600" : "bg-slate-900 text-white"}>AI</AvatarFallback>
            </Avatar>
            <div className="flex flex-col items-start">
              <div className="flex items-center gap-2 mb-1.5 px-1">
                <span className="text-[11px] font-bold text-slate-900">{selectedAgent?.name || "AI 助手"}</span>
              </div>
              <div className="bg-white border border-slate-100 px-5 py-3 rounded-[20px] rounded-tl-none shadow-sm flex items-center gap-1.5">
                <span className={cn("size-1.5 rounded-full animate-bounce", selectedAgent ? "bg-violet-400" : "bg-slate-400")} />
                <span className={cn("size-1.5 rounded-full animate-bounce [animation-delay:0.2s]", selectedAgent ? "bg-violet-400" : "bg-slate-400")} />
                <span className={cn("size-1.5 rounded-full animate-bounce [animation-delay:0.4s]", selectedAgent ? "bg-violet-400" : "bg-slate-400")} />
              </div>
            </div>
          </div>
        )}
      </div>
    </ScrollArea>

    {/* Input Area */}
    <div className="p-6 bg-white border-t border-slate-100 shrink-0">
      <div className="max-w-4xl mx-auto">
        <div className="relative bg-slate-50 rounded-[28px] border border-slate-200/50 shadow-sm focus-within:ring-2 focus-within:ring-violet-500/10 focus-within:border-violet-500/20 transition-all p-2">
          <textarea
            rows={1}
            placeholder={selectedAgent ? `作为 ${selectedAgent.name}，请告诉我您的创作需求...` : "输入您的创作需求或问题..."}
            className="w-full bg-transparent border-none rounded-t-[20px] py-3 px-4 text-sm focus:ring-0 transition-all resize-none min-h-[44px] max-h-[200px]"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault()
                handleSend()
              }
            }}
          />

          <div className="flex items-center justify-between px-2 pb-1 pt-1">
            {/* Model Selector */}
            <DropdownMenu>
              <DropdownMenuTrigger render={
                <Button
                  variant="ghost"
                  size="sm"
                  disabled={isLoadingModels || models.length === 0}
                  className="h-8 gap-2 rounded-xl text-slate-500 hover:bg-white hover:text-violet-600 transition-all font-bold text-xs px-3 disabled:opacity-60"
                />
              }>
                <span className="text-base">{selectedModel ? getModelIcon(selectedModel.provider, selectedModel.name) : "AI"}</span>
                {isLoadingModels ? "加载模型..." : selectedModel?.name ?? "暂无可用模型"}
                <ChevronDown className="size-3 opacity-50" />
              </DropdownMenuTrigger>
              <DropdownMenuContent align="start" className="w-48 rounded-2xl p-1 shadow-xl border-slate-100">
                <div className="px-2 py-1.5 text-[10px] font-bold text-slate-400 uppercase tracking-wider">选择对话模型</div>
                {models.map((model) => (
                  <DropdownMenuItem
                    key={model.id}
                    onClick={() => setSelectedModel(model)}
                    className={cn(
                      "rounded-xl gap-2 cursor-pointer py-2 px-3 text-sm font-medium",
                      selectedModel?.id === model.id ? "text-violet-600 bg-violet-50" : "text-slate-600"
                    )}
                  >
                    <span className="text-base">{getModelIcon(model.provider, model.name)}</span>
                    <span className="flex-1">{model.name}</span>
                    {selectedModel?.id === model.id && <Check className="size-4" />}
                  </DropdownMenuItem>
                ))}
              </DropdownMenuContent>
            </DropdownMenu>

            <Button
              size="icon"
              className={cn(
                "size-9 rounded-full transition-all",
                input.trim()
                  ? (selectedAgent ? "bg-violet-600 text-white scale-100 shadow-md shadow-violet-200" : "bg-slate-900 text-white scale-100 shadow-md shadow-slate-200")
                  : "bg-slate-200 text-slate-400 scale-90"
              )}
              onClick={handleSend}
              disabled={!input.trim() || isTyping || !selectedModel}
            >
              <Send className="size-4" />
            </Button>
          </div>
        </div>
        <p className="text-[10px] text-center text-slate-400 mt-3 font-medium">
          内容由 AI 生成，请注意核实。按 Enter 发送，Shift + Enter 换行。
          </p>
      </div>
    </div>
  </div>
)
}

function QuickCommand({ label, onClick }: { label: string, onClick: (v: string) => void }) {
  return (
    <button
      onClick={() => onClick(label)}
      className="px-4 py-2.5 rounded-xl border border-slate-200 bg-white text-[12px] font-bold text-slate-600 hover:border-violet-300 hover:text-violet-600 hover:bg-violet-50 transition-all text-left shadow-sm"
    >
      {label}
    </button>
  )
}

export default function CreationChatPage() {
  return (
    <Suspense fallback={<div className="flex h-full items-center justify-center bg-slate-50/50">加载中...</div>}>
      <ChatContent />
    </Suspense>
  )
}
