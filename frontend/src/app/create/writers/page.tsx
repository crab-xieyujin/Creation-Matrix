"use client"

import { useState } from "react"
import { useRouter } from "next/navigation"
import {
  Search,
  Star,
  RotateCcw,
  ChevronLeft,
  ChevronRight,
  RefreshCw,
  Plus,
  Target,
  Zap,
  Info,
  Camera,
  X,
  User,
  Cpu,
  Wrench,
  Globe,
  Image as ImageIcon,
  FileText,
  LineChart,
  MoreHorizontal,
  Edit2,
  Trash2
} from "lucide-react"

import { ComplianceHeader } from "@/components/compliance-shell"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue
} from "@/components/ui/select"
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"
import { Label } from "@/components/ui/label"
import { cn } from "@/lib/utils"

// 初始模拟数据
const INITIAL_WRITERS = [
  {
    id: 1,
    name: "墨染青衣",
    level: "Lv.5",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Annie",
    platforms: "小红书 / 知乎 / 头条",
    direction: "情感成长 / 自我提升",
    style: "温暖治愈 / 细腻走心",
    genre: "故事 / 散文 / 书评",
    bio: "治愈系文字创作者，擅长用细腻的笔触打动人心。我的创作核心是引发读者情感共鸣，通过温情而不失深度的文字，在快节奏的时代给读者提供心灵的慰藉",
    rating: 4.9,
    tasks: 1286
  },
  {
    id: 2,
    name: "江湖笔客",
    level: "Lv.5",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Jack",
    platforms: "头条 / 百家号/ 知乎",
    direction: "时事评论 / 社会热点",
    style: "犀利深度/ 逻辑严谨",
    genre: "评论 / 观点 / 分析",
    bio: "深度思考，理性表达。我擅长从复杂的社会现象中剥离本质，用严密的逻辑和犀利的笔触为读者提供独特的观察视角，是您在海量信息中寻找真知的向导",
    rating: 4.8,
    tasks: 2350
  },
  {
    id: 3,
    name: "星河漫游",
    level: "Lv.4",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Sara",
    platforms: "小红书/ 抖音 / 视频号",
    direction: "旅行攻略 / 生活方式",
    style: "清新文艺 / 轻松活泼",
    genre: "攻略 / 分享 / 图文",
    bio: "热爱生活与远方，擅长用文字和图片记录美好，带您的读者环游星辰大海",
    rating: 4.7,
    tasks: 986
  },
  {
    id: 4,
    name: "科技小达人",
    level: "Lv.4",
    avatar: "https://api.dicebear.com/7.x/avataaars/svg?seed=Felix",
    platforms: "头条 / B站/ 知乎",
    direction: "科技数码 / 产品评测",
    style: "专业客观 / 通俗易懂",
    genre: "测评 / 科普 / 教程",
    bio: "数码科技爱好者。我致力于将复杂的硬核科技知识转化成通俗易懂的科普内容，用专业且有温度的评测为消费决策提供参考",
    rating: 4.8,
    tasks: 1472
  }
]

export default function WritersPage() {
  const router = useRouter()
  const [writers, setWriters] = useState(INITIAL_WRITERS)
  const [search, setSearch] = useState("")
  const [loading, setLoading] = useState(false)
  const [activeTab, setActiveTab] = useState("identity")
  const [isEditMode, setIsEditMode] = useState(false)
  const [editingId, setEditingId] = useState<number | null>(null)

  const [isAddOpen, setIsAddOpen] = useState(false)
  const [isDetailOpen, setIsDetailOpen] = useState(false)
  const [selectedWriter, setSelectedWriter] = useState<any>(null)

  const [newWriter, setNewWriter] = useState({
    name: "",
    platforms: "",
    direction: "",
    style: "",
    genre: "",
    bio: "",
    avatar: `https://api.dicebear.com/7.x/avataaars/svg?seed=${Math.random()}`,
    systemPrompt: "",
    skills: [] as string[]
  })

  const handleRefresh = () => {
    setLoading(true)
    setTimeout(() => setLoading(false), 600)
  }

  const handleAddWriter = () => {
    if (!newWriter.name) return

    if (isEditMode && editingId !== null) {
      setWriters(writers.map(w => w.id === editingId ? { ...w, ...newWriter } : w))
    } else {
      const writerToAdd = {
        ...newWriter,
        id: Date.now(),
        level: "Lv.1",
        rating: 5.0,
        tasks: 0
      }
      setWriters([writerToAdd, ...writers])
    }

    setIsAddOpen(false)
    setIsEditMode(false)
    setEditingId(null)
    setActiveTab("identity")
    setNewWriter({
      name: "",
      platforms: "",
      direction: "",
      style: "",
      genre: "",
      bio: "",
      avatar: `https://api.dicebear.com/7.x/avataaars/svg?seed=${Math.random()}`,
      systemPrompt: "",
      skills: []
    })
  }

  const handleEditClick = (writer: any) => {
    setNewWriter({
      name: writer.name,
      platforms: writer.platforms,
      direction: writer.direction,
      style: writer.style,
      genre: writer.genre || "",
      bio: writer.bio,
      avatar: writer.avatar,
      systemPrompt: writer.systemPrompt || "",
      skills: writer.skills || []
    })
    setEditingId(writer.id)
    setIsEditMode(true)
    setIsAddOpen(true)
    setActiveTab("identity")
  }

  return (
    <div className="flex h-screen flex-col bg-slate-50/60 p-2 lg:p-4 overflow-hidden">
      <div className="flex flex-1 flex-col overflow-hidden rounded-[20px] border border-slate-200 bg-white shadow-sm">

        <ComplianceHeader
          title="选择写手"
          actions={
            <Button variant="ghost" size="icon" onClick={handleRefresh} disabled={loading} className="text-slate-400 hover:text-violet-600">
              <RefreshCw className={cn("size-4", loading && "animate-spin")} />
            </Button>
          }
        />

        <main className="flex-1 overflow-y-auto px-4 pb-6 pt-4 lg:px-8">
          <div className="w-full space-y-6">

            {/* Filter & Action Bar - 进一步精简：去掉字段名和重复的刷新按钮 */}
            <div className="flex flex-wrap items-center gap-x-4 gap-y-4 py-2 border-b border-slate-50">
              <Button
                onClick={() => setIsAddOpen(true)}
                className="bg-violet-600 hover:bg-violet-700 text-white rounded-xl h-10 px-6 gap-2 font-bold shadow-sm shadow-violet-200 transition-all active:scale-95 shrink-0"
              >
                <Plus className="size-4" />
                添加写手
              </Button>

              <div className="h-6 w-px bg-slate-100 hidden lg:block mx-2" />

              <Select defaultValue="全部平台">
                <SelectTrigger className="h-10 w-[140px] border-slate-100 bg-slate-50/50 rounded-xl">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="全部平台">全部平台</SelectItem>
                  <SelectItem value="xhs">小红书</SelectItem>
                  <SelectItem value="toutiao">今日头条</SelectItem>
                </SelectContent>
              </Select>

              <Select defaultValue="全部方向">
                <SelectTrigger className="h-10 w-[140px] border-slate-100 bg-slate-50/50 rounded-xl">
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="全部方向">全部方向</SelectItem>
                  <SelectItem value="tech">科技数码</SelectItem>
                </SelectContent>
              </Select>

              {/* 搜索框移至右*/}
              <div className="relative ml-auto w-full lg:w-[320px]">
                <Search className="absolute left-3 top-1/2 size-4 -translate-y-1/2 text-slate-400" />
                <Input
                  placeholder="搜索写手名称或关键词"
                  className="h-10 pl-10 border-slate-100 bg-slate-50/50 rounded-xl text-sm transition-all focus:border-violet-300"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                />
              </div>
            </div>

            {/* Writers Grid */}
            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
              {writers.map((writer) => (
                <WriterCard
                  key={writer.id}
                  writer={writer}
                  onClick={() => {
                    setSelectedWriter(writer)
                    setIsDetailOpen(true)
                  }}
                  onEdit={() => handleEditClick(writer)}
                />
              ))}
            </div>

            {/* Footer Pagination */}
            <div className="flex items-center justify-between border-t border-slate-100 pt-8 pb-4">
              <div className="text-sm font-medium text-slate-400">共{writers.length}位写手</div>
              <div className="flex items-center gap-6">
                <div className="flex items-center gap-1">
                  <PaginationButton disabled><ChevronLeft className="size-4" /></PaginationButton>
                  <PaginationButton active>1</PaginationButton>
                  <PaginationButton><ChevronRight className="size-4" /></PaginationButton>
                </div>
              </div>
            </div>
          </div>
        </main>
      </div>

      {/* 写手详情弹窗 */}
      <Dialog open={isDetailOpen} onOpenChange={setIsDetailOpen}>
        <DialogContent className="max-w-2xl rounded-[24px] p-0 overflow-hidden border-none shadow-2xl">
          {/* 增加隐藏标题以满足可访问性要求*/}
          <DialogHeader className="sr-only">
            <DialogTitle>{selectedWriter?.name} 的详细档案</DialogTitle>
          </DialogHeader>

          <div className="relative h-32 bg-gradient-to-r from-violet-600 to-indigo-600" />
          <div className="px-8 pb-8 -mt-12 relative">
            <img
              src={selectedWriter?.avatar}
              className="size-24 rounded-[32px] border-4 border-white bg-white shadow-lg mb-4"
            />
            <div className="flex items-center justify-between mb-6">
              <div className="space-y-1">
                <div className="flex items-center gap-3">
                  <h2 className="text-2xl font-bold text-slate-900">{selectedWriter?.name}</h2>
                  <Badge className="bg-violet-100 text-violet-700 border-none font-bold">{selectedWriter?.level}</Badge>
                </div>
                <p className="text-slate-400 text-sm">{selectedWriter?.direction} | {selectedWriter?.platforms}</p>
              </div>
              <div className="flex gap-2">
                <Button
                  onClick={() => router.push(`/create/chat?agentId=${selectedWriter?.id}`)}
                  className="bg-violet-600 hover:bg-violet-700 text-white font-bold px-8 rounded-xl h-11"
                >
                  选择TA</Button>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-4 mb-8">
              <StatBox label="综合评分" value={selectedWriter?.rating} icon={<Star className="size-4 text-amber-400 fill-amber-400" />} />
              <StatBox label="任务完成" value={selectedWriter?.tasks} icon={<Target className="size-4 text-violet-500" />} />
              <StatBox label="响应级别" value="极快" icon={<Zap className=" size-4 text-emerald-500" />} />
            </div>

            <div className="space-y-6">
              <section className="space-y-3">
                <h4 className="text-sm font-bold text-slate-900 flex items-center gap-2">
                  <Info className="size-4 text-violet-600" />
                  写手人设简介</h4>
                <div className="text-sm text-slate-600 leading-relaxed bg-slate-50 p-4 rounded-2xl border border-slate-100">
                  {selectedWriter?.bio}
                </div>
              </section>

              <section className="grid grid-cols-2 gap-6">
                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">擅长风格</h4>
                  <div className="flex flex-wrap gap-2">
                    {selectedWriter?.style.split(" / ").map((s: string) => <Badge key={s} variant="outline" className="rounded-lg">{s}</Badge>)}
                  </div>
                </div>
                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">适用平台</h4>
                  <div className="flex flex-wrap gap-2">
                    {selectedWriter?.platforms.split(" / ").map((p: string) => <Badge key={p} variant="outline" className="bg-slate-50 border-slate-200 rounded-lg">{p}</Badge>)}
                  </div>
                </div>
              </section>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* 新增写手弹窗 */}
      <Dialog open={isAddOpen} onOpenChange={setIsAddOpen}>
        <DialogContent className="max-w-4xl h-[600px] rounded-[24px] p-0 border-none shadow-2xl overflow-hidden flex flex-col">
          <div className="flex flex-1 overflow-hidden">
            {/* 左侧侧边栏*/}
            <div className="w-56 bg-slate-50 border-r border-slate-100 p-6 flex flex-col gap-2">
              <div className="mb-6 px-2">
                <h2 className="text-lg font-bold text-slate-900">{isEditMode ? "编辑写手" : "入驻新写"}</h2>
                < p className="text-xs text-slate-500 mt-1">{isEditMode ? "调整 Agent 配置" : "配置您的创作 Agent"}</p>
              </div>

              <SidebarTab
                active={activeTab === "identity"}
                onClick={() => setActiveTab("identity")}
                icon={<User className="size-4" />}
                label="身份 (Identity)"
              />
              <SidebarTab
                active={activeTab === "capability"}
                onClick={() => setActiveTab("capability")}
                icon={<Cpu className="size-4" />}
                label="能力 (Capability)"
              />
              <SidebarTab
                active={activeTab === "skills"}
                onClick={() => setActiveTab("skills")}
                icon={<Wrench className="size-4" />}
                label="技能 (Skills)"
              />
            </div>

            {/* 右侧内容区 */}
            <div className="flex-1 flex flex-col overflow-hidden bg-white">
              <div className="flex-1 overflow-y-auto p-8">
                {activeTab === "identity" && (
                  <div className="space-y-6 animate-in fade-in slide-in-from-right-2 duration-300">
                    <div className="flex items-center gap-6 mb-8">
                      <div className="relative group cursor-pointer shrink-0">
                        <img src={newWriter.avatar} className="size-24 rounded-[32px] border-4 border-slate-50 shadow-sm transition-all group-hover:opacity-70" />
                        <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-all">
                          <Camera className="size-6 text-white" />
                        </div>
                      </div>
                      <div>
                        <h3 className="text-sm font-bold text-slate-900">写手头像</h3>
                        <p className="text-xs text-slate-500 mt-1">点击预览随机生成的头像</p>
                        <Button
                          variant="outline"
                          size="sm"
                          className="mt-3 h-8 rounded-lg text-xs"
                          onClick={() => setNewWriter({ ...newWriter, avatar: `https://api.dicebear.com/7.x/avataaars/svg?seed=${Math.random()}` })}
                        >
                          随机更换
                        </Button>
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-6">
                      <div className="space-y-2">
                        <Label className="text-xs font-bold text-slate-500">写手姓名</Label>
                        <Input
                          placeholder="如：笔尖诗人"
                          className="h-11 rounded-xl border-slate-200 focus:ring-violet-500/20"
                          value={newWriter.name}
                          onChange={(e) => setNewWriter({ ...newWriter, name: e.target.value })}
                        />
                      </div>
                      <div className="space-y-2">
                        <Label className="text-xs font-bold text-slate-500">擅长平台</Label>
                        <Input
                          placeholder="如：今日头条 / 小红书"
                          className="h-11 rounded-xl border-slate-200"
                          value={newWriter.platforms}
                          onChange={(e) => setNewWriter({ ...newWriter, platforms: e.target.value })}
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-6">
                      <div className="space-y-2">
                        <Label className="text-xs font-bold text-slate-500">创作方向</Label>
                        <Input
                          placeholder="如：时事热点 / 情感故事"
                          className="h-11 rounded-xl border-slate-200"
                          value={newWriter.direction}
                          onChange={(e) => setNewWriter({ ...newWriter, direction: e.target.value })}
                        />
                      </div>
                      <div className="space-y-2">
                        <Label className="text-xs font-bold text-slate-500">写作风格</Label>
                        <Input
                          placeholder="如：犀利幽默 / 深度专业"
                          className="h-11 rounded-xl border-slate-200"
                          value={newWriter.style}
                          onChange={(e) => setNewWriter({ ...newWriter, style: e.target.value })}
                        />
                      </div>
                    </div>

                    <div className="space-y-2">
                      <Label className="text-xs font-bold text-slate-500">写手人设简介</Label>
                      <textarea
                        placeholder="描述该写手的人设背景，AI 将基于此生成对应风格的内容"
                        className="w-full min-h-[120px] rounded-xl border border-slate-200 p-4 text-sm focus:outline-none focus:ring-2 focus:ring-violet-500/20 transition-all"
                        value={newWriter.bio}
                        onChange={(e) => setNewWriter({ ...newWriter, bio: e.target.value })}
                      />
                    </div>
                  </div>
                )}

                {activeTab === "capability" && (
                  <div className="space-y-6 animate-in fade-in slide-in-from-right-2 duration-300">
                    <div className="space-y-2">
                      <div className="flex items-center justify-between">
                        <Label className="text-xs font-bold text-slate-500">System Prompt (核心设定)</Label>
                        <Badge variant="outline" className="text-[10px] text-violet-600 border-violet-100">核心配置</Badge>
                      </div>
                      <p className="text-xs text-slate-400">定义 Agent 的底层运行逻辑、回复限制以及核心价值观</p>
                      <textarea
                        placeholder="你是一名资深的今日头条创作者，擅长捕捉社会热点并撰写具有传播力的深度评..."
                        className="w-full h-[300px] font-mono rounded-xl border border-slate-200 p-4 text-sm focus:outline-none focus:ring-2 focus:ring-violet-500/20 bg-slate-50/30 transition-all"
                        value={newWriter.systemPrompt}
                        onChange={(e) => setNewWriter({ ...newWriter, systemPrompt: e.target.value })}
                      />
                    </div>
                  </div>
                )}

                {activeTab === "skills" && (
                  <div className="space-y-6 animate-in fade-in slide-in-from-right-2 duration-300">
                    <h3 className="text-sm font-bold text-slate-900 mb-4">技能包配置 (Skill Packages)</h3>
                    <div className="grid grid-cols-2 gap-4">
                      <SkillItem
                        icon={<Globe className="size-4 text-blue-500" />}
                        title="实时网页搜索"
                        description="允许 Agent 访问互联网获取最新资讯"
                        checked={newWriter.skills.includes("search")}
                        onChange={(checked) => {
                          const skills = checked
                            ? [...newWriter.skills, "search"]
                            : newWriter.skills.filter(s => s !== "search")
                          setNewWriter({ ...newWriter, skills })
                        }}
                      />
                      <SkillItem
                        icon={<ImageIcon className="size-4 text-pink-500" />}
                        title="DALL-E 文生图"
                        description="根据文章内容自动生成高质量配图"
                        checked={newWriter.skills.includes("draw")}
                        onChange={(checked) => {
                          const skills = checked
                            ? [...newWriter.skills, "draw"]
                            : newWriter.skills.filter(s => s !== "draw")
                          setNewWriter({ ...newWriter, skills })
                        }}
                      />
                      <SkillItem
                        icon={<FileText className="size-4 text-amber-500" />}
                        title="文件深度解析"
                        description="支持读取 PDF/Word 等多种文档素材"
                        checked={newWriter.skills.includes("file")}
                        onChange={(checked) => {
                          const skills = checked
                            ? [...newWriter.skills, "file"]
                            : newWriter.skills.filter(s => s !== "file")
                          setNewWriter({ ...newWriter, skills })
                        }}
                      />
                      <SkillItem
                        icon={<LineChart className="size-4 text-emerald-500" />}
                        title="数据趋势分析"
                        description="分析热度走势并生成专业预测图表"
                        checked={newWriter.skills.includes("chart")}
                        onChange={(checked) => {
                          const skills = checked
                            ? [...newWriter.skills, "chart"]
                            : newWriter.skills.filter(s => s !== "chart")
                          setNewWriter({ ...newWriter, skills })
                        }}
                      />
                    </div>

                    <div className="mt-8 p-4 rounded-xl border border-dashed border-slate-200 bg-slate-50/50 flex items-center justify-center">
                      <p className="text-xs text-slate-400 italic">更多 Agent 技能包正在开发中...</p>
                    </div>
                  </div>
                )}
              </div>

              <DialogFooter className="px-8 py-5 border-t border-slate-100 bg-white">
                <Button variant="ghost" onClick={() => {
                  setIsAddOpen(false)
                  setIsEditMode(false)
                  setEditingId(null)
                }} className="rounded-xl font-bold">取消</Button>
                <Button onClick={handleAddWriter} className="bg-violet-600 hover:bg-violet-700 text-white rounded-xl font-bold px-10 shadow-lg shadow-violet-200 transition-all active:scale-95">
                  {isEditMode ? "保存修改" : "确认添加"}
                </Button>
              </DialogFooter>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  )
}

function SidebarTab({ active, onClick, icon, label }: { active: boolean, onClick: () => void, icon: React.ReactNode, label: string }) {
  return (
    <button
      onClick={onClick}
      className={cn(
        "flex items-center gap-3 px-4 py-3 rounded-xl text-sm font-bold transition-all",
        active
          ? "bg-white text-violet-600 shadow-sm border border-slate-100"
          : "text-slate-500 hover:bg-white/60 hover:text-slate-900"
      )}
    >
      {icon}
      {label}
    </button>
  )
}

function SkillItem({ icon, title, description, checked, onChange }: { icon: React.ReactNode, title: string, description: string, checked: boolean, onChange: (checked: boolean) => void }) {
  return (
    <div
      className={cn(
        "p-4 rounded-2xl border transition-all cursor-pointer flex flex-col gap-3",
        checked
          ? "bg-violet-50/30 border-violet-200 ring-1 ring-violet-200"
          : "bg-white border-slate-100 hover:border-slate-200"
      )}
      onClick={() => onChange(!checked)}
    >
      <div className="flex items-center justify-between">
        <div className="size-8 rounded-lg bg-white border border-slate-100 flex items-center justify-center shadow-sm">
          {icon}
        </div>
        <div className={cn(
          "size-5 rounded-full border flex items-center justify-center transition-all",
          checked ? "bg-violet-600 border-violet-600" : "border-slate-200"
        )}>
          {checked && <X className="size-3 text-white rotate-45" />}
        </div>
      </div>
      <div>
        <div className="text-xs font-bold text-slate-900">{title}</div>
        <p className="text-[10px] text-slate-400 mt-1 line-clamp-1">{description}</p>
      </div>
    </div>
  )
}

function WriterCard({ writer, onClick, onEdit }: { writer: any, onClick: () => void, onEdit: () => void }) {
  const router = useRouter()
  return (
    <div
      className="group relative overflow-hidden rounded-[24px] border border-slate-100 bg-white p-6 shadow-sm transition-all hover:shadow-md hover:border-violet-100 cursor-pointer active:scale-[0.98]"
      onClick={onClick}
    >
      {/* 更多选项菜单 */}
      <div className="absolute top-4 right-4 z-10" onClick={(e) => e.stopPropagation()}>
        <DropdownMenu>
          <DropdownMenuTrigger render={<Button variant="ghost" size="icon" className="size-8 rounded-lg text-slate-400 hover:text-violet-600 hover:bg-violet-50 transition-colors" />}>
            <MoreHorizontal className="size-4" />
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="rounded-xl border-slate-100 shadow-xl p-1 w-32">
            <DropdownMenuItem
              onClick={onEdit}
              className="rounded-lg text-xs font-bold text-slate-600 focus:text-violet-600 focus:bg-violet-50 cursor-pointer py-2 px-3 flex gap-2"
            >
              <Edit2 className="size-3.5" />
              编辑写手
            </DropdownMenuItem>
            <DropdownMenuItem
              className="rounded-lg text-xs font-bold text-rose-600 focus:text-rose-600 focus:bg-rose-50 cursor-pointer py-2 px-3 flex gap-2"
              onClick={() => {
                // TODO: 实现删除功能
              }}
            >
              <Trash2 className="size-3.5" />
              移除入驻
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
      <div className="space-y-5">
        <div className="flex items-start justify-between">
          <div className="flex gap-4">
            <div className="relative shrink-0">
              <img
                src={writer.avatar}
                alt={writer.name}
                className="size-16 rounded-full bg-slate-50 object-cover border-2 border-slate-50 group-hover:border-violet-100 transition-colors"
              />
            </div>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <h3 className="text-[17px] font-bold text-slate-900">{writer.name}</h3>
                <Badge className="bg-violet-50 text-violet-600 hover:bg-violet-50 border-none text-[10px] h-5 px-1.5 font-bold">
                  {writer.level}
                </Badge>
              </div>
              <div className="space-y-1.5 mt-2">
                <DetailItem label="平台" value={writer.platforms} />
                <DetailItem label="方向" value={writer.direction} />
                <DetailItem label="风格" value={writer.style} />
              </div>
            </div>
          </div>
        </div>

        <div className="rounded-xl bg-violet-50/50 p-4 min-h-[64px] border border-violet-50/50">
          <p className="text-xs text-violet-700/80 leading-relaxed font-medium line-clamp-2">
            {writer.bio}
          </p>
        </div>

        <div className="flex items-center justify-between pt-1">
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-1">
              <Star className="size-3.5 fill-amber-400 text-amber-400" />
              <span className="text-xs font-bold text-slate-900">{writer.rating}</span>
            </div>
            <div className="text-[11px] text-slate-400">
              任务完成 <span className="font-bold text-slate-600">{writer.tasks}</span>
            </div>
          </div>
          <Button
            variant="outline"
            className="h-9 px-4 rounded-xl border-violet-200 text-violet-600 hover:bg-violet-600 hover:text-white font-bold text-xs transition-all stop-propagation"
            onClick={(e) => {
              e.stopPropagation();
              router.push(`/create/chat?agentId=${writer.id}`);
            }}
          >
            选择TA
          </Button>
        </div>
      </div>
    </div>
  )
}

function DetailItem({ label, value }: { label: string, value: string }) {
  return (
    <div className="flex items-center gap-2 text-[11px] font-medium">
      <span className="w-14 text-slate-400 shrink-0">{label}</span>
      <span className="text-slate-800 line-clamp-1">{value}</span>
    </div>
  )
}

function FilterItem({ label, children }: { label: string, children: React.ReactNode }) {
  return (
    <div className="flex items-center gap-3">
      <span className="text-sm font-semibold text-slate-400 shrink-0">{label}</span>
      {children}
    </div>
  )
}

function PaginationButton({ children, active, disabled }: { children: React.ReactNode, active?: boolean, disabled?: boolean }) {
  return (
    <Button
      variant={active ? "outline" : "ghost"}
      size="sm"
      disabled={disabled}
      className={cn(
        "h-8 w-8 p-0 rounded-lg font-bold text-xs transition-all",
        active ? "bg-violet-600 text-white border-violet-600 shadow-sm" : "text-slate-500 hover:text-violet-600 hover:bg-violet-50"
      )}
    >
      {children}
    </Button>
  )
}

function StatBox({ label, value, icon }: { label: string, value: any, icon: React.ReactNode }) {
  return (
    <div className="bg-slate-50/80 rounded-2xl p-4 border border-slate-100 flex flex-col gap-2">
      <div className="flex items-center gap-2 text-[11px] text-slate-400 font-bold uppercase tracking-wider">
        {icon}
        {label}
      </div>
      <div className="text-xl font-bold text-slate-900">{value}</div>
    </div>
  )
}