"use client";

import React, { useEffect, useState } from "react";
import axios from "axios";
import {
  Plus,
  Search,
  Trash2,
  RefreshCw,
  ExternalLink,
  Settings,
  Calendar,
  Layers,
  Sparkles,
  Database,
  CheckCircle,
  AlertTriangle,
  History,
  Tag,
  ArrowRight,
  TrendingUp,
  Flame,
  Eye,
  MessageSquare,
} from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Toaster, toast } from "sonner";
import { Separator } from "@/components/ui/separator";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Textarea } from "@/components/ui/textarea";
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogFooter,
  DialogDescription,
} from "@/components/ui/dialog";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8081";

interface TopicItem {
  id: number;
  title: string;
  content: string;
  url: string;
  cover: string;
  source: string;
  source_type: string;
  priority: number;
  tags: string;
  created_at: string;
  is_expired: boolean;
  remaining_hours: number;
  consumed_accounts: Array<{
    account_id: string;
    consumed_at: string;
  }>;
  tags_list: string[];
  hot?: string;
  comment_count?: number;
  read_count?: number;
}

interface MonitorAccount {
  id: string;
  name: string;
  url: string;
  last_fetched_at: string | null;
}

export default function TopicsPage() {
  // 数据列表与分页
  const [topics, setTopics] = useState<TopicItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const pageSize = 9;

  // 筛选器状态
  const [keyword, setKeyword] = useState("");
  const [selectedTag, setSelectedTag] = useState("all");
  const [selectedStatus, setSelectedStatus] = useState("all"); // all, active, expired
  const [selectedPriority, setSelectedPriority] = useState("all"); // all, 1 (fixed), 2 (daily)
  const [selectedConsumed, setSelectedConsumed] = useState("all"); // all, unconsumed, consumed

  // 常用便携标签
  const popularTags = ["科技", "AI", "财经", "历史", "娱乐", "社会", "体育", "大V监控"];

  // 模态弹窗状态
  const [isAddOpen, setIsAddOpen] = useState(false);
  const [isMonitorOpen, setIsMonitorOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);

  // 新增话题表单
  const [newTopic, setNewTopic] = useState({
    title: "",
    content: "",
    url: "",
    cover: "",
    priority: 2,
    tags: "",
  });

  // 监控大V相关状态
  const [monitors, setMonitors] = useState<MonitorAccount[]>([]);
  const [newMonitor, setNewMonitor] = useState({ name: "", url: "" });
  const [addingMonitor, setAddingMonitor] = useState(false);

  // 统计数据
  const [stats, setStats] = useState({
    totalCount: 0,
    activeCount: 0,
    expiredCount: 0,
    consumedCount: 0,
  });

  // 获取话题数据
  async function fetchTopics() {
    setLoading(true);
    try {
      const priorityParam = selectedPriority === "all" ? undefined : Number(selectedPriority);
      const res = await axios.get(`${API_BASE}/api/topics/pool`, {
        params: {
          page,
          page_size: pageSize,
          keyword,
          tag: selectedTag === "all" ? "" : selectedTag,
          priority: priorityParam,
          status: selectedStatus,
          consumed_status: selectedConsumed,
        },
      });
      if (res.data && res.data.status === "success") {
        setTopics(res.data.items);
        setTotal(res.data.total);
      }
    } catch {
      toast.error("获取话题数据失败");
    } finally {
      setLoading(false);
    }
  }

  // 获取监控账号和大盘统计 (统计可以直接拿一个大分页的未过滤数据做计算，以保持KISS原则)
  async function fetchMonitorsAndStats() {
    try {
      const [monitorsRes, allRes] = await Promise.all([
        axios.get<MonitorAccount[]>(`${API_BASE}/api/topics/monitors`),
        axios.get(`${API_BASE}/api/topics/pool`, { params: { page: 1, page_size: 1000 } }),
      ]);
      setMonitors(monitorsRes.data);

      if (allRes.data && allRes.data.status === "success") {
        const allItems = allRes.data.items as TopicItem[];
        const totalCount = allRes.data.total;
        const activeCount = allItems.filter((i) => !i.is_expired).length;
        const expiredCount = allItems.filter((i) => i.is_expired).length;
        // 累计消费次数 = 消费记录总数
        const consumedCount = allItems.reduce((acc, curr) => acc + curr.consumed_accounts.length, 0);

        setStats({
          totalCount,
          activeCount,
          expiredCount,
          consumedCount,
        });
      }
    } catch {
      console.error("加载统计或监控数据失败");
    }
  }

  // 依赖页码或筛选变化时刷新列表
  useEffect(() => {
    void fetchTopics();
  }, [page, selectedTag, selectedStatus, selectedPriority, selectedConsumed]);

  // 大盘和监控只在初始化以及有添加/同步操作后刷新
  useEffect(() => {
    void fetchMonitorsAndStats();
  }, []);

  // 执行搜索
  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    void fetchTopics();
  };

  // 一键手动同步监控大V文章
  const handleSyncMonitors = async () => {
    setSyncing(true);
    toast.info("正在起航！后台已开始同步大V最新文章，请稍候约10秒...");
    try {
      const res = await axios.post(`${API_BASE}/api/topics/monitors/sync`);
      if (res.data && res.data.status === "started") {
        // 每过 2 秒轮询一次，直到大盘统计更新或 10 秒后提示完成
        setTimeout(async () => {
          await fetchMonitorsAndStats();
          await fetchTopics();
          setSyncing(false);
          toast.success("大V最新热点同步完成！已自动刷新话题池。");
        }, 8000);
      }
    } catch {
      toast.error("发起同步失败，请检查后端网络");
      setSyncing(false);
    }
  };

  // 添加监控账号
  const handleAddMonitor = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newMonitor.name || !newMonitor.url) {
      toast.warning("请填入完整的账号名称与主页链接");
      return;
    }
    setAddingMonitor(true);
    try {
      const res = await axios.post(`${API_BASE}/api/topics/monitors`, newMonitor);
      if (res.data && res.data.status === "success") {
        toast.success(`成功添加监控大V: ${newMonitor.name}`);
        setNewMonitor({ name: "", url: "" });
        await fetchMonitorsAndStats();
      }
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "添加监控失败");
    } finally {
      setAddingMonitor(false);
    }
  };

  // 删除监控账号
  const handleDeleteMonitor = async (id: string) => {
    try {
      const res = await axios.delete(`${API_BASE}/api/topics/monitors/${id}`);
      if (res.data && res.data.status === "success") {
        toast.success("已取消该账号的监控");
        await fetchMonitorsAndStats();
      }
    } catch {
      toast.error("删除监控失败");
    }
  };

  // 添加话题入池
  const handleAddTopicSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTopic.title) {
      toast.warning("标题是必填项");
      return;
    }
    try {
      const tagsArray = newTopic.tags
        ? newTopic.tags.split(",").map((t) => t.trim()).filter((t) => t.length > 0)
        : [];
      
      const res = await axios.post(`${API_BASE}/api/topics/pool`, {
        ...newTopic,
        tags: tagsArray,
      });

      if (res.data && res.data.status === "success") {
        toast.success("手动塞入选题池成功！");
        setIsAddOpen(false);
        setNewTopic({ title: "", content: "", url: "", cover: "", priority: 2, tags: "" });
        await fetchMonitorsAndStats();
        await fetchTopics();
      }
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "塞入话题失败");
    }
  };

  // 物理删除话题
  const handleDeleteTopic = async (id: number) => {
    if (!window.confirm("确定要物理删除该选题吗？这会同步删除其下的所有消费记录。")) {
      return;
    }
    try {
      const res = await axios.delete(`${API_BASE}/api/topics/pool/${id}`);
      if (res.data && res.data.status === "success") {
        toast.success("话题已清理出库");
        await fetchMonitorsAndStats();
        await fetchTopics();
      }
    } catch {
      toast.error("删除话题失败");
    }
  };

  // 跳转并去创作
  const handleGoCreate = (topic: TopicItem) => {
    // 把当前选中的话题缓存至 LocalStorage 供写手创作使用
    localStorage.setItem("toutiao_selected_topic", JSON.stringify(topic));
    toast.success("已锁定制作者，即将前往创作中心！");
    setTimeout(() => {
      window.location.href = "/create/chat";
    }, 1000);
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-50/50 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-xl bg-[#F8F9FA]">
        
        {/* 页眉导航 */}
        <header className="flex h-14 shrink-0 items-center gap-2 border-b bg-white px-4">
          <div className="flex flex-1 items-center gap-2">
            <SidebarTrigger className="-ml-1" />
            <Separator orientation="vertical" className="mx-2 h-4" />
            <h1 className="text-sm font-bold tracking-tight text-slate-800 flex items-center gap-1.5">
              <Database className="h-4 w-4 text-indigo-600" />
              话题库与热点共享池
            </h1>
          </div>
          <div className="flex items-center gap-2">
            <Button
              onClick={() => setIsMonitorOpen(true)}
              variant="outline"
              size="sm"
              className="h-8 gap-1.5 text-slate-600 border-slate-200"
            >
              <Settings className="h-3.5 w-3.5" />
              <span className="text-xs">监控大V配置</span>
            </Button>
            <Button
              onClick={() => setIsAddOpen(true)}
              size="sm"
              className="h-8 gap-1 bg-indigo-600 hover:bg-indigo-700 text-white"
            >
              <Plus className="h-3.5 w-3.5" />
              <span className="text-xs font-semibold">人工塞话题</span>
            </Button>
          </div>
        </header>

        <div className="flex-1 overflow-y-auto p-4 lg:p-6 space-y-6">
          
          {/* 1. 顶层统计大盘 */}
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <Card className="border-none shadow-sm bg-white overflow-hidden relative group">
              <div className="absolute top-0 left-0 w-1 h-full bg-slate-400" />
              <CardContent className="p-4 flex items-center justify-between">
                <div>
                  <p className="text-xs font-medium text-slate-400">总库话题量</p>
                  <h3 className="text-2xl font-bold text-slate-800 mt-1">{stats.totalCount}</h3>
                </div>
                <div className="p-2 rounded-xl bg-slate-50 text-slate-400 group-hover:scale-110 transition-transform">
                  <Layers className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>

            <Card className="border-none shadow-sm bg-white overflow-hidden relative group">
              <div className="absolute top-0 left-0 w-1 h-full bg-emerald-500" />
              <CardContent className="p-4 flex items-center justify-between">
                <div>
                  <p className="text-xs font-medium text-slate-400">🔥 7天内新鲜</p>
                  <h3 className="text-2xl font-bold text-emerald-600 mt-1">{stats.activeCount}</h3>
                </div>
                <div className="p-2 rounded-xl bg-emerald-50 text-emerald-500 group-hover:scale-110 transition-transform">
                  <Sparkles className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>

            <Card className="border-none shadow-sm bg-white overflow-hidden relative group">
              <div className="absolute top-0 left-0 w-1 h-full bg-amber-500" />
              <CardContent className="p-4 flex items-center justify-between">
                <div>
                  <p className="text-xs font-medium text-slate-400">⏳ 超过7天失效</p>
                  <h3 className="text-2xl font-bold text-amber-500 mt-1">{stats.expiredCount}</h3>
                </div>
                <div className="p-2 rounded-xl bg-amber-50 text-amber-500 group-hover:scale-110 transition-transform">
                  <Calendar className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>

            <Card className="border-none shadow-sm bg-white overflow-hidden relative group">
              <div className="absolute top-0 left-0 w-1 h-full bg-indigo-500" />
              <CardContent className="p-4 flex items-center justify-between">
                <div>
                  <p className="text-xs font-medium text-slate-400">累计消费频次</p>
                  <h3 className="text-2xl font-bold text-indigo-600 mt-1">{stats.consumedCount}</h3>
                </div>
                <div className="p-2 rounded-xl bg-indigo-50 text-indigo-500 group-hover:scale-110 transition-transform">
                  <History className="h-5 w-5" />
                </div>
              </CardContent>
            </Card>
          </div>

          {/* 2. 检索与筛选栏 */}
          <Card className="border-none shadow-sm bg-white p-4">
            <div className="flex flex-col gap-4">
              {/* 搜索 */}
              <form onSubmit={handleSearch} className="flex gap-2 w-full">
                <div className="relative flex-1">
                  <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
                  <Input
                    placeholder="输入关键词检索选题标题或简介内容..."
                    value={keyword}
                    onChange={(e) => setKeyword(e.target.value)}
                    className="pl-9 h-9 border-slate-200 focus-visible:ring-indigo-500 w-full text-sm"
                  />
                </div>
                <Button type="submit" size="sm" className="bg-slate-800 hover:bg-slate-900 text-white h-9 px-4">
                  检索
                </Button>
              </form>

              <Separator className="bg-slate-100" />

              {/* 多维筛选 */}
              <div className="flex flex-wrap items-center gap-x-6 gap-y-3 text-xs">
                {/* 时效筛选 */}
                <div className="flex items-center gap-2">
                  <span className="text-slate-400 font-medium">生存期:</span>
                  <div className="flex gap-1">
                    {[
                      { id: "all", label: "全部" },
                      { id: "active", label: "新鲜 (7天内)" },
                      { id: "expired", label: "已失效" },
                    ].map((s) => (
                      <button
                        key={s.id}
                        onClick={() => { setSelectedStatus(s.id); setPage(1); }}
                        className={`px-2.5 py-1 rounded-full transition-all font-medium ${
                          selectedStatus === s.id
                            ? "bg-indigo-600 text-white shadow-sm"
                            : "bg-slate-50 text-slate-500 hover:bg-slate-100"
                        }`}
                      >
                        {s.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* 优先级筛选 */}
                <div className="flex items-center gap-2">
                  <span className="text-slate-400 font-medium">选题级:</span>
                  <div className="flex gap-1">
                    {[
                      { id: "all", label: "全部" },
                      { id: "1", label: "🥇 固定监控" },
                      { id: "2", label: "🥈 渠道热点" },
                    ].map((p) => (
                      <button
                        key={p.id}
                        onClick={() => { setSelectedPriority(p.id); setPage(1); }}
                        className={`px-2.5 py-1 rounded-full transition-all font-medium ${
                          selectedPriority === p.id
                            ? "bg-indigo-600 text-white shadow-sm"
                            : "bg-slate-50 text-slate-500 hover:bg-slate-100"
                        }`}
                      >
                        {p.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* 消费状态 */}
                <div className="flex items-center gap-2">
                  <span className="text-slate-400 font-medium">消费态:</span>
                  <div className="flex gap-1">
                    {[
                      { id: "all", label: "全部" },
                      { id: "unconsumed", label: "未被矩阵吃过" },
                      { id: "consumed", label: "已被消费" },
                    ].map((c) => (
                      <button
                        key={c.id}
                        onClick={() => { setSelectedConsumed(c.id); setPage(1); }}
                        className={`px-2.5 py-1 rounded-full transition-all font-medium ${
                          selectedConsumed === c.id
                            ? "bg-indigo-600 text-white shadow-sm"
                            : "bg-slate-50 text-slate-500 hover:bg-slate-100"
                        }`}
                      >
                        {c.label}
                      </button>
                    ))}
                  </div>
                </div>
              </div>

              {/* 常用标签 */}
              <div className="flex items-center gap-2 text-xs">
                <span className="text-slate-400 font-medium">热点标签:</span>
                <div className="flex flex-wrap gap-1.5">
                  <button
                    onClick={() => { setSelectedTag("all"); setPage(1); }}
                    className={`px-2 py-0.5 rounded transition-all flex items-center gap-1 ${
                      selectedTag === "all"
                        ? "bg-indigo-50 text-indigo-700 font-bold border border-indigo-200"
                        : "bg-slate-50 text-slate-500 hover:bg-slate-100"
                    }`}
                  >
                    全部标签
                  </button>
                  {popularTags.map((tag) => (
                    <button
                      key={tag}
                      onClick={() => { setSelectedTag(tag); setPage(1); }}
                      className={`px-2 py-0.5 rounded transition-all flex items-center gap-1 ${
                        selectedTag === tag
                          ? "bg-indigo-50 text-indigo-700 font-bold border border-indigo-200"
                          : "bg-slate-50 text-slate-500 hover:bg-slate-100"
                      }`}
                    >
                      <Tag className="h-3 w-3 text-slate-400" />
                      {tag}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          </Card>

          {/* 3. 话题数据流展示 */}
          {loading ? (
            <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
              {[1, 2, 3, 4, 5, 6].map((i) => (
                <Card key={i} className="h-48 animate-pulse border-none bg-white shadow-sm" />
              ))}
            </div>
          ) : topics.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-20 bg-white rounded-2xl shadow-sm">
              <Database className="h-12 w-12 text-slate-300 animate-bounce" />
              <h3 className="text-sm font-semibold text-slate-600 mt-4">话题池空空如也</h3>
              <p className="text-xs text-slate-400 mt-1">没有找到符合当前过滤条件的选题记录。</p>
            </div>
          ) : (
            <div className="space-y-6">
              <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
                {topics.map((topic) => {
                  const isFixed = topic.priority === 1;
                  const borderClass = topic.is_expired
                    ? "border-slate-100 opacity-65 grayscale-[30%]"
                    : isFixed
                    ? "border-amber-200 shadow-md shadow-amber-50 bg-gradient-to-br from-white via-white to-amber-50/10"
                    : "border-slate-100 shadow-sm";

                  return (
                    <Card
                      key={topic.id}
                      className={`flex flex-col overflow-hidden rounded-2xl border transition-all duration-300 hover:shadow-md hover:-translate-y-0.5 bg-white ${borderClass}`}
                    >
                      {/* 卡片头部 */}
                      <CardHeader className="p-4 pb-2 space-y-2 relative">
                        <div className="flex items-center justify-between">
                          {/* 优先级标识 */}
                          {topic.is_expired ? (
                            <Badge variant="secondary" className="bg-slate-100 text-slate-400 border-none text-[10px]">
                              已失效
                            </Badge>
                          ) : isFixed ? (
                            <Badge className="bg-amber-100 text-amber-800 border-none hover:bg-amber-100 text-[10px] flex items-center gap-1 font-bold animate-pulse">
                              🥇 固定监控
                            </Badge>
                          ) : (
                            <Badge className="bg-indigo-50 text-indigo-700 border-none hover:bg-indigo-50 text-[10px] flex items-center gap-1">
                              🥈 渠道热点
                            </Badge>
                          )}

                          {/* 寿命提示 */}
                          {!topic.is_expired && (
                            <span className="text-[10px] font-medium text-slate-400">
                              距失效: <span className="font-bold text-amber-600">{topic.remaining_hours}小时</span>
                            </span>
                          )}
                        </div>

                        {/* 标题 */}
                        <CardTitle className="text-sm font-bold text-slate-800 leading-snug line-clamp-2 min-h-[40px] hover:text-indigo-600 transition-colors">
                          {topic.title}
                        </CardTitle>
                      </CardHeader>

                      {/* 卡片正文 */}
                      <CardContent className="p-4 pt-0 flex-1 flex flex-col justify-between space-y-4">
                        <div className="space-y-3">
                          {/* 简介 */}
                          {topic.content && (
                            <p className="text-xs text-slate-500 line-clamp-3 leading-relaxed">
                              {topic.content}
                            </p>
                          )}

                          {/* 标签与指标 */}
                          <div className="flex flex-col gap-2">
                            {topic.tags_list.length > 0 && (
                              <div className="flex flex-wrap gap-1">
                                {topic.tags_list.map((tag) => (
                                  <Badge key={tag} variant="outline" className="text-[9px] px-1.5 py-0 border-slate-100 text-slate-400">
                                    #{tag}
                                  </Badge>
                                ))}
                              </div>
                            )}
                            
                            {/* 动态指标 */}
                            <div className="flex flex-wrap items-center gap-2">
                              {topic.hot && topic.hot !== "0" && !topic.is_expired && (
                                <Badge variant="secondary" className="bg-rose-50 text-rose-600 border-none text-[9px] px-1.5 py-0 flex items-center gap-0.5">
                                  <Flame className="h-2.5 w-2.5" />
                                  {topic.hot}
                                </Badge>
                              )}
                              {topic.priority === 1 && (topic.read_count! > 0 || topic.comment_count! > 0) && (
                                <>
                                  <Badge variant="secondary" className="bg-slate-50 text-slate-500 border-none text-[9px] px-1.5 py-0 flex items-center gap-0.5">
                                    <Eye className="h-2.5 w-2.5" />
                                    {topic.read_count}
                                  </Badge>
                                  <Badge variant="secondary" className="bg-slate-50 text-slate-500 border-none text-[9px] px-1.5 py-0 flex items-center gap-0.5">
                                    <MessageSquare className="h-2.5 w-2.5" />
                                    {topic.comment_count}
                                  </Badge>
                                </>
                              )}
                            </div>
                          </div>
                        </div>

                        {/* 底部详情栏 */}
                        <div className="space-y-3 pt-2">
                          <Separator className="bg-slate-50" />
                          
                          {/* 消费账户展示 */}
                          <div className="space-y-1.5">
                            <p className="text-[10px] text-slate-400 flex items-center gap-1">
                              <History className="h-3 w-3 text-slate-400" />
                              消费历史
                            </p>
                            {topic.consumed_accounts.length === 0 ? (
                              <p className="text-[10px] text-slate-400 italic">🎁 共享中 - 暂无任何矩阵号写过</p>
                            ) : (
                              <div className="flex flex-wrap gap-1">
                                {topic.consumed_accounts.map((c) => (
                                  <Badge key={c.account_id} className="bg-emerald-50 hover:bg-emerald-50 text-emerald-700 border-none text-[9px] px-2 py-0">
                                    <CheckCircle className="h-2 w-2 mr-1 text-emerald-600" />
                                    {c.account_id}
                                  </Badge>
                                ))}
                              </div>
                            )}
                          </div>

                          {/* 操作栏 */}
                          <div className="flex items-center justify-between pt-1">
                            <div className="flex items-center gap-1.5">
                              {topic.url && (
                                <a
                                  href={topic.url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="text-[10px] text-slate-400 hover:text-indigo-600 flex items-center gap-0.5"
                                >
                                  查看来源
                                  <ExternalLink className="h-3 w-3" />
                                </a>
                              )}
                              <span className="text-[9px] text-slate-300">|</span>
                              <button
                                onClick={() => handleDeleteTopic(topic.id)}
                                className="text-[10px] text-red-400 hover:text-red-600 flex items-center gap-0.5"
                              >
                                <Trash2 className="h-3 w-3" />
                                清理
                              </button>
                            </div>

                            {!topic.is_expired && (
                              <Button
                                onClick={() => handleGoCreate(topic)}
                                size="sm"
                                className="h-7 text-[10px] bg-slate-800 hover:bg-slate-900 text-white font-semibold flex items-center gap-1 rounded-lg"
                              >
                                选此创作
                                <ArrowRight className="h-3 w-3" />
                              </Button>
                            )}
                          </div>
                        </div>
                      </CardContent>
                    </Card>
                  );
                })}
              </div>

              {/* 分页控制器 */}
              {total > pageSize && (
                <div className="flex items-center justify-center gap-3 pt-4">
                  <Button
                    disabled={page === 1}
                    onClick={() => setPage((p) => p - 1)}
                    variant="outline"
                    size="sm"
                    className="h-8 border-slate-200"
                  >
                    上一页
                  </Button>
                  <span className="text-xs font-semibold text-slate-500">
                    第 {page} / {Math.ceil(total / pageSize)} 页 (共 {total} 条)
                  </span>
                  <Button
                    disabled={page >= Math.ceil(total / pageSize)}
                    onClick={() => setPage((p) => p + 1)}
                    variant="outline"
                    size="sm"
                    className="h-8 border-slate-200"
                  >
                    下一页
                  </Button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* ==================== 弹窗 A: 人工塞话题 ==================== */}
      <Dialog open={isAddOpen} onOpenChange={setIsAddOpen}>
        <DialogContent className="bg-white border-none shadow-xl max-w-md rounded-2xl">
          <DialogHeader>
            <DialogTitle className="text-base font-bold text-slate-800 flex items-center gap-1.5">
              <Plus className="h-4.5 w-4.5 text-indigo-600" />
              手动录入新热点
            </DialogTitle>
            <DialogDescription className="text-xs text-slate-400">
              您可以人工塞入您看中的特定选题，该选题将直接进入共享话题池，由矩阵号按标签匹配自动拾取创作。
            </DialogDescription>
          </DialogHeader>
          <form onSubmit={handleAddTopicSubmit} className="space-y-4 text-xs">
            <div className="space-y-1.5">
              <label className="font-bold text-slate-700">话题标题 (必填)</label>
              <Input
                placeholder="请输入极具吸引力的话题标题..."
                value={newTopic.title}
                onChange={(e) => setNewTopic({ ...newTopic, title: e.target.value })}
                className="h-9 border-slate-200 text-sm focus-visible:ring-indigo-500"
              />
            </div>
            <div className="space-y-1.5">
              <label className="font-bold text-slate-700">话题简介/摘要</label>
              <Textarea
                placeholder="输入该话题的核心事实大纲，大模型将以此为脉络展开写作..."
                value={newTopic.content}
                onChange={(e) => setNewTopic({ ...newTopic, content: e.target.value })}
                className="h-20 border-slate-200 text-xs focus-visible:ring-indigo-500"
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div className="space-y-1.5">
                <label className="font-bold text-slate-700">选题匹配标签 (逗号分隔)</label>
                <Input
                  placeholder="如: 科技, AI, 互联网"
                  value={newTopic.tags}
                  onChange={(e) => setNewTopic({ ...newTopic, tags: e.target.value })}
                  className="h-9 border-slate-200 text-xs focus-visible:ring-indigo-500"
                />
              </div>
              <div className="space-y-1.5">
                <label className="font-bold text-slate-700">优先级等级</label>
                <select
                  value={newTopic.priority}
                  onChange={(e) => setNewTopic({ ...newTopic, priority: Number(e.target.value) })}
                  className="w-full h-9 border border-slate-200 rounded-md px-3 bg-white text-xs text-slate-700 focus:outline-none focus:border-indigo-500"
                >
                  <option value={1}>🥇 高优 (固定大V级)</option>
                  <option value={2}>🥈 普通 (渠道榜单级)</option>
                </select>
              </div>
            </div>
            <div className="space-y-1.5">
              <label className="font-bold text-slate-700">外部参考链接 (可选)</label>
              <Input
                placeholder="https://..."
                value={newTopic.url}
                onChange={(e) => setNewTopic({ ...newTopic, url: e.target.value })}
                className="h-9 border-slate-200 text-xs focus-visible:ring-indigo-500"
              />
            </div>
            <DialogFooter className="pt-2">
              <Button type="button" variant="ghost" onClick={() => setIsAddOpen(false)} className="h-9 text-xs">
                取消
              </Button>
              <Button type="submit" className="bg-indigo-600 hover:bg-indigo-700 text-white h-9 px-6 font-semibold">
                确认入库
              </Button>
            </DialogFooter>
          </form>
        </DialogContent>
      </Dialog>

      {/* ==================== 弹窗 B: 监控大V配置 ==================== */}
      <Dialog open={isMonitorOpen} onOpenChange={setIsMonitorOpen}>
        <DialogContent className="bg-white border-none shadow-xl max-w-lg rounded-2xl">
          <DialogHeader>
            <DialogTitle className="text-base font-bold text-slate-800 flex items-center justify-between pr-8">
              <div className="flex items-center gap-1.5">
                <Settings className="h-4.5 w-4.5 text-indigo-600" />
                大V监控配置中心
              </div>
              <Button
                onClick={handleSyncMonitors}
                disabled={syncing}
                size="sm"
                className="h-7 text-[10px] bg-slate-800 hover:bg-slate-900 text-white flex items-center gap-1"
              >
                <RefreshCw className={`h-3 w-3 ${syncing ? "animate-spin" : ""}`} />
                {syncing ? "抓取同步中..." : "立即一键同步"}
              </Button>
            </DialogTitle>
            <DialogDescription className="text-xs text-slate-400">
              配置您要监控的竞争对手或大V头条号主页。点击“立即一键同步”会静默爬取对方最新发出的 3-5 篇文章，并作为 🥇最高优先级 塞入话题池。
            </DialogDescription>
          </DialogHeader>

          {/* 新增监控 */}
          <form onSubmit={handleAddMonitor} className="flex gap-2 items-end border-b border-slate-100 pb-4 text-xs">
            <div className="space-y-1 flex-1">
              <label className="font-bold text-slate-700">作者备注名称</label>
              <Input
                placeholder="如: 半佛仙人"
                value={newMonitor.name}
                onChange={(e) => setNewMonitor({ ...newMonitor, name: e.target.value })}
                className="h-8 border-slate-200 text-xs focus-visible:ring-indigo-500"
              />
            </div>
            <div className="space-y-1 flex-[2]">
              <label className="font-bold text-slate-700">大V头条主页链接</label>
              <Input
                placeholder="https://www.toutiao.com/c/user/token/..."
                value={newMonitor.url}
                onChange={(e) => setNewMonitor({ ...newMonitor, url: e.target.value })}
                className="h-8 border-slate-200 text-xs focus-visible:ring-indigo-500"
              />
            </div>
            <Button type="submit" disabled={addingMonitor} size="sm" className="bg-indigo-600 hover:bg-indigo-700 text-white h-8 font-semibold">
              {addingMonitor ? "添加中" : "监控"}
            </Button>
          </form>

          {/* 正在监控列表 */}
          <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
            <h4 className="text-xs font-bold text-slate-700 flex items-center gap-1">
              <TrendingUp className="h-3.5 w-3.5 text-slate-400" />
              当前正在监控列表 ({monitors.length})
            </h4>
            {monitors.length === 0 ? (
              <p className="text-[11px] text-slate-400 italic py-4 text-center">暂未配置任何监控对象，请在上方添加</p>
            ) : (
              <div className="space-y-2">
                {monitors.map((m) => (
                  <div key={m.id} className="flex items-center justify-between p-2 rounded-xl bg-slate-50 border border-slate-100 hover:bg-slate-100/50 transition-all text-xs">
                    <div className="min-w-0 flex-1 pr-4">
                      <div className="flex items-center gap-1.5">
                        <span className="font-bold text-slate-800">{m.name}</span>
                        <span className="text-[9px] text-slate-400 truncate">ID: {m.id}</span>
                      </div>
                      <p className="text-[9px] text-slate-400 mt-0.5">
                        上次抓取: {m.last_fetched_at ? m.last_fetched_at : "从未使用"}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      {m.url && (
                        <a href={m.url} target="_blank" rel="noreferrer" className="text-slate-400 hover:text-indigo-600">
                          <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                      )}
                      <button onClick={() => handleDeleteMonitor(m.id)} className="text-red-400 hover:text-red-600">
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </DialogContent>
      </Dialog>
      
      <Toaster position="top-right" />
    </div>
  );
}
