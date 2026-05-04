"use client"

import { useState, useEffect } from "react"
import { Cpu, Plus, Settings2, Trash2, CheckCircle2, Loader2, Globe, Shield, AlertCircle } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Switch } from "@/components/ui/switch"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import { cn } from "@/lib/utils"
import axios from "axios"
import { toast } from "sonner"

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8081"

export default function ModelsPage() {
  const [models, setModels] = useState<any[]>([])
  const [loading, setLoading] = useState(true)
  const [isAddOpen, setIsAddOpen] = useState(false)
  const [saving, setSaving] = useState(false)
  const [editingModel, setEditingModel] = useState<any>({
    id: "",
    name: "",
    provider: "OpenAI",
    apiKey: "",
    baseUrl: "https://api.openai.com/v1",
    status: "active",
    type: "LLM",
    description: "",
    capabilities: ["文本"]
  })

  const fetchModels = async () => {
    try {
      const res = await axios.get(`${API_BASE}/api/settings/models`)
      setModels(res.data)
    } catch (error) {
      toast.error("加载模型列表失败")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchModels()
  }, [])

  const handleSave = async () => {
    if (!editingModel.id || !editingModel.name) {
      toast.warning("请填写模型 ID 和名称")
      return
    }
    setSaving(true)
    try {
      await axios.post(`${API_BASE}/api/settings/models`, editingModel)
      toast.success("模型配置已保存")
      setIsAddOpen(false)
      fetchModels()
    } catch (error) {
      toast.error("保存失败")
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async (id: string) => {
    if (!confirm("确定要删除此模型配置吗？")) return
    try {
      await axios.delete(`${API_BASE}/api/settings/models/${id}`)
      toast.success("已移除模型")
      fetchModels()
    } catch (error) {
      toast.error("删除失败")
    }
  }

  const toggleStatus = async (model: any) => {
    const updated = { ...model, status: model.status === "active" ? "inactive" : "active" }
    try {
      await axios.post(`${API_BASE}/api/settings/models`, updated)
      fetchModels()
    } catch (error) {
      toast.error("状态更新失败")
    }
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="size-8 animate-spin text-violet-600" />
      </div>
    )
  }

  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-right-4 duration-500">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <div className="size-2 rounded-full bg-violet-600" />
          <h2 className="text-lg font-bold text-slate-900">模型仓库</h2>
        </div>
        <Button
          onClick={() => {
            setEditingModel({
              id: "",
              name: "",
              provider: "OpenAI",
              apiKey: "",
              baseUrl: "https://api.openai.com/v1",
              status: "active",
              type: "LLM",
              description: "",
              capabilities: ["文本"]
            })
            setIsAddOpen(true)
          }}
          className="bg-slate-900 hover:bg-slate-800 text-white rounded-xl h-10 px-6 gap-2 font-bold shadow-sm transition-all active:scale-95"
        >
          <Plus className="size-4" />
          添加新模型        </Button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 2xl:grid-cols-3 gap-6">
        {models.map((model) => (
          <div 
            key={model.id}
            className={cn(
              "p-6 rounded-[24px] border transition-all flex flex-col gap-5",
              model.status === "active" 
                ? "bg-white border-slate-100 shadow-sm hover:shadow-md hover:border-violet-100" 
                : "bg-slate-50/50 border-slate-200 opacity-80"
            )}
          >
            <div className="flex items-start justify-between">
              <div className="flex gap-4">
                <div className={cn(
                  "size-12 rounded-2xl flex items-center justify-center shadow-sm",
                  model.status === "active" ? "bg-violet-600 text-white" : "bg-slate-200 text-slate-500"
                )}>
                  <Cpu className="size-6" />
                </div>
                <div>
                  <h3 className="font-bold text-slate-900 flex items-center gap-2">
                    {model.name}
                    {model.status === "active" ? (
                      <Badge className="bg-emerald-50 text-emerald-600 border-none text-[10px] h-4 font-bold px-1.5">运行中</Badge>
                    ) : (
                      <Badge className="bg-slate-200 text-slate-500 border-none text-[10px] h-4 font-bold px-1.5">已禁用</Badge>
                    )}
                  </h3>
                  <div className="text-[10px] font-bold text-slate-400 mt-0.5 tracking-wider uppercase">ID: {model.id}</div>
                </div>
              </div>
              <Switch 
                checked={model.status === "active"} 
                onCheckedChange={() => toggleStatus(model)}
              />
            </div>

            <p className="text-sm text-slate-500 leading-relaxed min-h-[40px]">
              {model.description || "暂无描述"}
            </p>

            <div className="flex flex-wrap gap-2">
              <Badge variant="outline" className="rounded-lg text-[10px] bg-slate-50/50 font-bold">{model.provider}</Badge>
              {model.capabilities?.map((cap: string) => (
                <Badge key={cap} variant="outline" className="rounded-lg text-[10px] bg-slate-50/50">{cap}</Badge>
              ))}
            </div>

            <div className="pt-4 border-t border-slate-50 flex items-center justify-between mt-auto">
              <div className="flex items-center gap-4">
                <div className="flex items-center gap-1.5 text-[11px] font-bold text-slate-400">
                  <CheckCircle2 className="size-3.5 text-emerald-500" />
                  配置已就绪                </div>
              </div>
              <div className="flex gap-2">
                <Button 
                  variant="ghost" 
                  size="icon" 
                  className="size-8 rounded-lg text-slate-400 hover:text-slate-900 hover:bg-slate-100"
                  onClick={() => {
                    setEditingModel(model)
                    setIsAddOpen(true)
                  }}
                >
                  <Settings2 className="size-4" />
                </Button>
                <Button 
                  variant="ghost" 
                  size="icon" 
                  className="size-8 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50"
                  onClick={() => handleDelete(model.id)}
                >
                  <Trash2 className="size-4" />
                </Button>
              </div>
            </div>
          </div>
        ))}
        
        <button 
          onClick={() => {
            setEditingModel({
              id: "",
              name: "",
              provider: "OpenAI",
              apiKey: "",
              baseUrl: "https://api.openai.com/v1",
              status: "active",
              type: "LLM",
              description: "",
              capabilities: ["文本"]
            })
            setIsAddOpen(true)
          }}
          className="p-6 rounded-[24px] border border-dashed border-slate-200 flex flex-col items-center justify-center text-center gap-3 hover:bg-slate-50 transition-all group min-h-[220px]"
        >
          <div className="size-12 rounded-full bg-slate-100 flex items-center justify-center group-hover:scale-110 transition-all">
            <Plus className="size-6 text-slate-400" />
          </div>
          <div>
            <div className="text-sm font-bold text-slate-500">添加自定义模型</div>
            <p className="text-xs text-slate-400 mt-1">支持 OpenAI, Claude 等兼容接口</p>
          </div>
        </button>
      </div>

      <Dialog open={isAddOpen} onOpenChange={setIsAddOpen}>
        <DialogContent className="sm:max-w-[500px] rounded-[24px] p-8 border-none shadow-2xl">
          <DialogHeader>
            <DialogTitle className="text-xl font-bold text-slate-900">模型配置</DialogTitle>
            <DialogDescription className="text-slate-500 text-sm">
              配置 AI 模型的连接参数。目前支持所有 OpenAI 兼容格式。            </DialogDescription>
          </DialogHeader>

          <div className="grid gap-6 py-4">
             <div className="grid grid-cols-2 gap-4">
                <div className="space-y-2">
                  <Label className="text-xs font-bold text-slate-500 ml-1">模型 ID (唯一标识)</Label>
                  <Input 
                    placeholder="gpt-4o" 
                    value={editingModel.id}
                    onChange={e => setEditingModel({...editingModel, id: e.target.value})}
                    className="h-11 rounded-xl border-slate-200"
                  />
                </div>
                <div className="space-y-2">
                  <Label className="text-xs font-bold text-slate-500 ml-1">显示名称</Label>
                  <Input 
                    placeholder="GPT-4 Omni" 
                    value={editingModel.name}
                    onChange={e => setEditingModel({...editingModel, name: e.target.value})}
                    className="h-11 rounded-xl border-slate-200"
                  />
                </div>
             </div>

             <div className="space-y-2">
                <Label className="text-xs font-bold text-slate-500 ml-1">API Key</Label>
                <div className="relative">
                  <Shield className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-slate-400" />
                  <Input 
                    type="password"
                    placeholder="sk-..." 
                    value={editingModel.apiKey}
                    onChange={e => setEditingModel({...editingModel, apiKey: e.target.value})}
                    className="pl-10 h-11 rounded-xl border-slate-200"
                  />
                </div>
             </div>

             <div className="space-y-2">
                <Label className="text-xs font-bold text-slate-500 ml-1">Base URL</Label>
                <div className="relative">
                  <Globe className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-slate-400" />
                  <Input 
                    placeholder="https://api.openai.com/v1" 
                    value={editingModel.baseUrl}
                    onChange={e => setEditingModel({...editingModel, baseUrl: e.target.value})}
                    className="pl-10 h-11 rounded-xl border-slate-200"
                  />
                </div>
             </div>

             <div className="space-y-2">
                <Label className="text-xs font-bold text-slate-500 ml-1">描述 (可选)</Label>
                <Input 
                  placeholder="用于生成高质量推文的模型" 
                  value={editingModel.description}
                  onChange={e => setEditingModel({...editingModel, description: e.target.value})}
                  className="h-11 rounded-xl border-slate-200"
                />
             </div>
          </div>

          <DialogFooter className="pt-6 border-t border-slate-100">
            <Button variant="ghost" onClick={() => setIsAddOpen(false)} className="rounded-xl font-bold">取消</Button>
            <Button 
              onClick={handleSave}
              disabled={saving}
              className="bg-violet-600 hover:bg-violet-700 text-white rounded-xl font-bold px-8 shadow-lg shadow-violet-200 transition-all active:scale-95"
            >
              {saving ? <Loader2 className="size-4 animate-spin" /> : "保存配置"}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
      )
}
