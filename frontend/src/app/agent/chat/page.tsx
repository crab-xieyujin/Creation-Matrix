"use client"

import { useState, useRef, useEffect } from "react"
import {
  Send,
  Trash2,
  User,
  Bot,
  ArrowLeft,
  Search,
  CheckCircle2,
  MoreVertical,
  Plus
} from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { ScrollArea } from "@/components/ui/scroll-area"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Badge } from "@/components/ui/badge"
import { cn } from "@/lib/utils"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Separator } from "@/components/ui/separator"

const INITIAL_AGENTS = [
  {
    id: 1,
    name: "墨染青衣",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Annie",
    direction: "情感成长",
    systemPrompt: "你是一个温柔细腻的情感作家...",
  },
  {
    id: 2,
    name: "江湖笔客",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Jack",
    direction: "时事评论",
    systemPrompt: "你是一个犀利冷静的评论家...",
  },
  {
    id: 3,
    name: "星河漫游者",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Sara",
    direction: "旅行攻略",
  },
  {
    id: 4,
    name: "科技小达人",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Felix",
    direction: "科技数码",
  }
]

interface Message {
  id: string
  role: "user" | "assistant"
  content: string
  timestamp: string
  agentName?: string
}

export default function AgentChatPage() {
  const [selectedAgent, setSelectedAgent] = useState<any>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState("")
  const [isTyping, setIsTyping] = useState(false)
  const scrollRef = useRef<HTMLDivElement>(null)

  // 自动滚动到底部
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight
    }
  }, [messages, isTyping])

  const handleSend = async () => {
    if (!input.trim() || !selectedAgent) return

    const userMsg: Message = {
      id: Date.now().toString(),
      role: "user",
      content: input,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
    }

    setMessages(prev => [...prev, userMsg])
    setInput("")
    setIsTyping(true)

    try {
      const response = await fetch("http://localhost:8081/api/agent/chat", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          messages: [...messages, userMsg].map(m => ({
            role: m.role,
            content: m.content
          })),
          system_prompt: selectedAgent.systemPrompt || "",
          skills: selectedAgent.skills || []
        })
      })

      const data = await response.json()

      if (data.status === "success") {
        const aiMsg: Message = {
          id: Date.now().toString(),
          role: "assistant",
          content: data.content,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
          agentName: selectedAgent.name
        }
        setMessages(prev => [...prev, aiMsg])
      } else {
        throw new Error(data.detail || "请求失败")
      }
    } catch (error: any) {
      console.error("Chat error:", error)
      const errorMsg: Message = {
        id: Date.now().toString(),
        role: "assistant",
        content: `抱歉，通讯中断了：${error.message}`,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' }),
        agentName: "系统"
      }
      setMessages(prev => [...prev, errorMsg])
    } finally {
      setIsTyping(false)
    }
  }

  if (!selectedAgent) {
    return (
      <div className="flex flex-col h-full bg-slate-50/50 p-6 overflow-hidden">
        <div className="mb-8 text-center">
          <h1 className="text-3xl font-bold text-slate-900">智能创作工作室</h1>
          <p className="text-slate-500 mt-2">请先选择一个写手（Agent）开启对话创作</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 max-w-6xl mx-auto w-full">
          {INITIAL_AGENTS.map(agent => (
            <div
              key={agent.id}
              onClick={() => setSelectedAgent(agent)}
              className="group bg-white rounded-[24px] p-6 border border-slate-100 shadow-sm hover:shadow-xl hover:border-violet-200 transition-all cursor-pointer flex flex-col items-center text-center"
            >
              <div className="relative mb-4">
                <Avatar className="size-20 border-4 border-slate-50 group-hover:border-violet-100 transition-all">
                  <AvatarImage src={agent.avatar} />
                  <AvatarFallback>{agent.name[0]}</AvatarFallback>
                </Avatar>
                <div className="absolute -bottom-1 -right-1 bg-emerald-500 size-4 rounded-full border-2 border-white" />
              </div>
              <h3 className="text-lg font-bold text-slate-900">{agent.name}</h3>
              <Badge variant="secondary" className="mt-2 bg-slate-100 text-slate-600 border-none">{agent.direction}</Badge>
              <Button className="mt-6 w-full rounded-xl bg-violet-600 hover:bg-violet-700 text-white font-bold opacity-0 group-hover:opacity-100 transition-all">
                开启创作              </Button>
            </div>
          ))}

          <div className="bg-slate-100/50 rounded-[24px] p-6 border border-dashed border-slate-200 flex flex-col items-center justify-center text-center hover:bg-slate-100 transition-all cursor-pointer group">
            <div className="size-12 rounded-full bg-white border border-slate-200 flex items-center justify-center mb-4 group-hover:scale-110 transition-all">
              <Plus className="size-6 text-slate-400" />
            </div>
            <p className="text-sm font-bold text-slate-500">入驻更多写手</p>
            <p className="text-xs text-slate-400 mt-1">在“签约写手”模块中配置</p>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full bg-white overflow-hidden relative">
      {/* Header */}
      <header className="h-16 flex items-center justify-between px-6 border-b border-slate-100 shrink-0">
        <div className="flex items-center gap-4">
          <Button
            variant="ghost"
            size="icon"
            className="size-9 rounded-full text-slate-400 hover:text-slate-900"
            onClick={() => setSelectedAgent(null)}
          >
            <ArrowLeft className="size-5" />
          </Button>
          <div className="flex items-center gap-3">
            <Avatar className="size-9 border border-slate-100">
              <AvatarImage src={selectedAgent.avatar} />
              <AvatarFallback>{selectedAgent.name[0]}</AvatarFallback>
            </Avatar>
            <div>
              <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                {selectedAgent.name}
                <span className="size-2 rounded-full bg-emerald-500" />
              </div>
              <div className="text-[10px] text-slate-400 font-medium">正在对话中...</div>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            className="rounded-lg text-slate-500 hover:text-rose-600 hover:bg-rose-50 font-bold text-xs gap-2"
            onClick={() => setMessages([])}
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
            <div className="flex flex-col items-center justify-center py-20 text-center space-y-4">
              <div className="size-16 rounded-[24px] bg-white border border-slate-100 flex items-center justify-center shadow-sm">
                <Bot className="size-8 text-violet-600" />
              </div>
              <div className="space-y-1">
                <h2 className="text-xl font-bold text-slate-900">我是您的专属写手 {selectedAgent.name}</h2>
                <p className="text-sm text-slate-500">您可以直接给我发送创作需求，我会竭尽全力为您完成。</p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 mt-4">
                <QuickCommand label="帮我写篇关于AI的热点文" onClick={setInput} />
                <QuickCommand label="制定本周的小红书选题" onClick={setInput} />
                <QuickCommand label="根据这个链接仿写一篇" onClick={setInput} />
              </div>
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
                msg.role === "user" ? "border-slate-200" : "border-violet-100 bg-violet-50"
              )}>
                <AvatarImage src={msg.role === "user" ? "" : selectedAgent.avatar} />
                <AvatarFallback className={msg.role === "user" ? "bg-slate-100 text-slate-500" : "bg-violet-100 text-violet-600"}>
                  {msg.role === "user" ? "CN" : "AI"}
                </AvatarFallback>
              </Avatar>

              <div className={cn(
                "flex flex-col max-w-[80%]",
                msg.role === "user" ? "items-end" : "items-start"
              )}>
                <div className="flex items-center gap-2 mb-1.5 px-1">
                  <span className="text-[11px] font-bold text-slate-900">{msg.role === "user" ? "我" : msg.agentName}</span>
                  < span className="text-[10px] text-slate-400">{msg.timestamp}</span>
                </div>
                <div className={cn(
                  "px-5 py-3 rounded-[20px] text-[14px] leading-relaxed shadow-sm",
                  msg.role === "user"
                    ? "bg-violet-600 text-white rounded-tr-none"
                    : "bg-white border border-slate-100 text-slate-800 rounded-tl-none"
                )}>
                  {msg.content}
                </div>
              </div>
            </div>
          ))}

          {isTyping && (
            <div className="flex gap-4 animate-in fade-in duration-300">
              <Avatar className="size-10 border border-violet-100 bg-violet-50 shadow-sm shrink-0">
                <AvatarImage src={selectedAgent.avatar} />
                <AvatarFallback className="bg-violet-100 text-violet-600">AI</AvatarFallback>
              </Avatar>
              <div className="flex flex-col items-start">
                <div className="flex items-center gap-2 mb-1.5 px-1">
                  <span className="text-[11px] font-bold text-slate-900">{selectedAgent.name}</span>
                </div>
                <div className="bg-white border border-slate-100 px-5 py-3 rounded-[20px] rounded-tl-none shadow-sm flex items-center gap-1.5">
                  <span className="size-1.5 rounded-full bg-violet-400 animate-bounce" />
                  <span className="size-1.5 rounded-full bg-violet-400 animate-bounce [animation-delay:0.2s]" />
                  <span className="size-1.5 rounded-full bg-violet-400 animate-bounce [animation-delay:0.4s]" />
                </div>
              </div>
            </div>
          )}
        </div>
      </ScrollArea>

      {/* Input Area */}
      <div className="p-6 bg-white border-t border-slate-100 shrink-0">
        <div className="max-w-4xl mx-auto">
          <div className="relative group">
            <textarea
              rows={1}
              placeholder="输入您的创作需求或问题..."
              className="w-full bg-slate-50 border-none rounded-[24px] py-4 pl-6 pr-14 text-sm focus:ring-2 focus:ring-violet-500/20 transition-all resize-none min-h-[56px] max-h-[200px]"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault()
                  handleSend()
                }
              }}
            />
            <Button
              size="icon"
              className={cn(
                "absolute right-2 bottom-2 size-10 rounded-full transition-all",
                input.trim() ? "bg-violet-600 text-white scale-100" : "bg-slate-200 text-slate-400 scale-90"
              )}
              onClick={handleSend}
              disabled={!input.trim() || isTyping}
            >
              <Send className="size-5" />
            </Button>
          </div>
          <p className="text-[10px] text-center text-slate-400 mt-3">
            内容由 AI 生成，请注意核实。按 Enter 发送，Shift + Enter 换行。          </p>
        </div>
      </div>
    </div>
  )
}

function QuickCommand({ label, onClick }: { label: string, onClick: (v: string) => void }) {
  return (
    <button
      onClick={() => onClick(label)}
      className="px-4 py-2 rounded-full border border-slate-200 bg-white text-xs text-slate-600 hover:border-violet-300 hover:text-violet-600 hover:bg-violet-50 transition-all"
    >
      {label}
    </button>
  )
}