"use client";

import React, { useEffect, useMemo, useState } from "react";
import axios from "axios";
import {
  ChevronDown,
  ChevronUp,
  Key,
  Play,
  Plus,
  RefreshCw,
  Settings2,
  TrendingUp,
  Zap,
} from "lucide-react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Separator } from "@/components/ui/separator";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { Table, TableBody, TableCell, TableRow } from "@/components/ui/table";
import { Toaster } from "@/components/ui/sonner";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  Tabs,
  TabsList,
  TabsTrigger,
} from "@/components/ui/tabs";
import { toast } from "sonner";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8081";

type Account = {
  name: string;
  enabled: boolean;
  mode?: string;
  config_override?: {
    toutiao_category?: string;
    topic_keywords?: string[];
  };
};

type HistoryItem = {
  id: string;
  title: string;
  timestamp: string;
  account: string;
};

type HotspotChannel = {
  id: string;
  name: string;
  enabled: boolean;
};

type HotspotItem = {
  title: string;
  url?: string;
};

type HotspotData = Record<string, HotspotItem[]>;

type RadarOccurrence = {
  channelId: string;
  channelName: string;
  rank: number;
  title: string;
  url?: string;
};

type RadarCluster = {
  id: string;
  title: string;
  normalizedTitle: string;
  occurrences: RadarOccurrence[];
  sourceCount: number;
  bestRank: number;
  score: number;
};

const normalizeTopicTitle = (title: string) =>
  title
    .toLowerCase()
    .replace(/[【】[\]（）()《》“”"'‘’：:；;。!！，,？?。\-\s]/g, "")
    .replace(/[0-9１２３４５６７８９０]/g, "")
    .replace(/今日|最新|回应|现场|热搜|热点|当前|榜单|突发|官方|曝光|热议/g, "");

const toChars = (value: string) => new Set(value.split(""));

const toBigrams = (value: string) => {
  if (value.length < 2) {
    return new Set([value]);
  }

  const grams = new Set<string>();
  for (let i = 0; i < value.length - 1; i += 1) {
    grams.add(value.slice(i, i + 2));
  }
  return grams;
};

const longestCommonSubstringLength = (a: string, b: string) => {
  if (!a || !b) {
    return 0;
  }

  const dp = Array.from({ length: a.length + 1 }, () => Array<number>(b.length + 1).fill(0));
  let maxLength = 0;

  for (let i = 1; i <= a.length; i += 1) {
    for (let j = 1; j <= b.length; j += 1) {
      if (a[i - 1] === b[j - 1]) {
        dp[i][j] = dp[i - 1][j - 1] + 1;
        maxLength = Math.max(maxLength, dp[i][j]);
      }
    }
  }

  return maxLength;
};

const topicSimilarity = (a: string, b: string) => {
  if (!a || !b) {
    return 0;
  }

  if (a === b) {
    return 1;
  }

  if ((a.includes(b) || b.includes(a)) && Math.min(a.length, b.length) >= 5) {
    return 0.94;
  }

  const gramsA = toBigrams(a);
  const gramsB = toBigrams(b);
  const charsA = toChars(a);
  const charsB = toChars(b);
  let bigramOverlap = 0;
  let charOverlap = 0;

  gramsA.forEach((gram) => {
    if (gramsB.has(gram)) {
      bigramOverlap += 1;
    }
  });

  charsA.forEach((char) => {
    if (charsB.has(char)) {
      charOverlap += 1;
    }
  });

  const bigramScore = (2 * bigramOverlap) / (gramsA.size + gramsB.size);
  const charScore = (2 * charOverlap) / (charsA.size + charsB.size);
  const substringScore = longestCommonSubstringLength(a, b) / Math.min(a.length, b.length);

  return Math.max(bigramScore, charScore * 0.96, substringScore);
};

const pickClusterTitle = (occurrences: RadarOccurrence[]) =>
  [...occurrences]
    .sort((a, b) => a.title.length - b.title.length || a.rank - b.rank)[0]
    ?.title ?? "";

const aggregateHotspots = (channels: HotspotChannel[], hotspotData: HotspotData) => {
  const enabledChannels = channels.filter((channel) => channel.enabled);
  const clusters: RadarCluster[] = [];

  enabledChannels.forEach((channel) => {
    const items = hotspotData[channel.id] ?? [];
    items.forEach((item, index) => {
      const normalizedTitle = normalizeTopicTitle(item.title);
      if (!normalizedTitle) {
        return;
      }

      const occurrence: RadarOccurrence = {
        channelId: channel.id,
        channelName: channel.name,
        rank: index + 1,
        title: item.title,
        url: item.url,
      };

      let matchedClusterIndex = -1;
      let bestScore = 0;

      clusters.forEach((cluster, clusterIndex) => {
        const score = topicSimilarity(cluster.normalizedTitle, normalizedTitle);
        if (score > bestScore) {
          bestScore = score;
          matchedClusterIndex = clusterIndex;
        }
      });

      if (matchedClusterIndex >= 0 && bestScore >= 0.58) {
        const clusterToUpdate = clusters[matchedClusterIndex];
        const alreadyExists = clusterToUpdate.occurrences.some(
          (entry) => entry.channelId === occurrence.channelId
        );
        if (!alreadyExists) {
          clusterToUpdate.occurrences.push(occurrence);
          clusterToUpdate.occurrences.sort((a, b) => a.rank - b.rank);
          clusterToUpdate.title = pickClusterTitle(clusterToUpdate.occurrences);
          clusterToUpdate.sourceCount = new Set(clusterToUpdate.occurrences.map((entry) => entry.channelId)).size;
          clusterToUpdate.bestRank = Math.min(...clusterToUpdate.occurrences.map((entry) => entry.rank));
          clusterToUpdate.score = clusterToUpdate.occurrences.reduce((sum, entry) => sum + (101 - entry.rank), 0);
        }
        return;
      }

      clusters.push({
        id: `${channel.id}-${index}`,
        title: item.title,
        normalizedTitle,
        occurrences: [occurrence],
        sourceCount: 1,
        bestRank: index + 1,
        score: 100 - index,
      });
    });
  });

  return clusters
    .sort((a, b) => {
      if (b.sourceCount !== a.sourceCount) {
        return b.sourceCount - a.sourceCount;
      }
      if (a.bestRank !== b.bestRank) {
        return a.bestRank - b.bestRank;
      }
      return b.score - a.score;
    })
    .slice(0, 20);
};

const getRankColorClass = (rank: number) => {
  if (rank === 1) {
    return "bg-rose-500 text-white";
  }
  if (rank === 2) {
    return "bg-orange-400 text-white";
  }
  if (rank === 3) {
    return "bg-amber-400 text-white";
  }
  return "bg-transparent text-slate-700";
};

type TaskStatus = {
  account_name: string;
  step: string;
  status: string;
  message: string;
  updated_at: string;
};

type LoopStatus = {
  running: boolean;
  phase: "idle" | "publishing" | "waiting" | "stopped" | "stopping";
  round: number;
  round_started_at?: string;
  next_round_at?: string;
  current_account?: string | null;
  accounts_status?: Record<string, "pending" | "running" | "success" | "failed">;
};

function useCountdown(targetIso: string | null | undefined): string {
  const [display, setDisplay] = React.useState("");
  React.useEffect(() => {
    if (!targetIso) { setDisplay(""); return; }
    const tick = () => {
      const diff = Math.max(0, new Date(targetIso).getTime() - Date.now());
      const h = Math.floor(diff / 3600000);
      const m = Math.floor((diff % 3600000) / 60000);
      const s = Math.floor((diff % 60000) / 1000);
      if (h > 0) setDisplay(`${h}h ${m}m ${s}s`);
      else if (m > 0) setDisplay(`${m}m ${s}s`);
      else setDisplay(`${s}s`);
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [targetIso]);
  return display;
}

export default function Dashboard() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [hotspotChannels, setHotspotChannels] = useState<HotspotChannel[]>([]);
  const [hotspotData, setHotspotData] = useState<HotspotData>({});
  const [loading, setLoading] = useState(false);
  const [hotspotsLoading, setHotspotsLoading] = useState(false);
  const [expandedRadarId, setExpandedRadarId] = useState<string | null>(null);
  const [hasInitializedRadar, setHasInitializedRadar] = useState(false);
  
  // 运行中的任务状态
  const [runningTasks, setRunningTasks] = useState<Record<string, TaskStatus>>({});

  // 历史记录 Tab 过滤
  const [activeTab, setActiveTab] = useState("all");

  // 连续轮询状态
  const [loopStatus, setLoopStatus] = useState<LoopStatus>({ running: false, phase: "idle", round: 0 });
  const loopPollingRef = React.useRef<ReturnType<typeof setInterval> | null>(null);
  const countdown = useCountdown(loopStatus.phase === "waiting" ? loopStatus.next_round_at : null);

  // 账号编辑状态
  const [isDialogOpen, setIsDialogOpen] = useState(false);
  const [editingAccount, setEditingAccount] = useState<Account>({
    name: "",
    enabled: true,
    mode: "draft",
    config_override: {
      toutiao_category: "科技",
      topic_keywords: [],
    },
  });
  const [isNewAccount, setIsNewAccount] = useState(false);

  const radarTopics = useMemo(() => aggregateHotspots(hotspotChannels, hotspotData), [hotspotChannels, hotspotData]);

  const filteredHistory = useMemo(() => {
    if (activeTab === "all") return history;
    return history.filter(item => item.account === activeTab);
  }, [history, activeTab]);

  async function fetchData() {
    setLoading(true);
    setHotspotsLoading(true);
    try {
      // 1. 先并发加载核心面板数据（账号和历史记录，从本地JSON加载，速度在数毫秒到十毫秒级）
      const [accRes, histRes, hotspotChannelRes] = await Promise.all([
        axios.get<Account[]>(`${API_BASE}/api/accounts`),
        axios.get<HistoryItem[]>(`${API_BASE}/api/history`),
        axios.get<HotspotChannel[]>(`${API_BASE}/api/hotspots/channels`),
      ]);
      setAccounts(accRes.data);
      setHistory(histRes.data);
      setHotspotChannels(hotspotChannelRes.data);
      
      // 核心数据加载完毕，立即取消全局 Loading，让账号面板和写手栏立即可用！
      setLoading(false);

      // 2. 异步在后台获取“全网热点”数据，不再阻塞整个页面的核心功能
      try {
        const hotspotDataRes = await axios.get<HotspotData>(`${API_BASE}/api/hotspots/data`);
        setHotspotData(hotspotDataRes.data);
        const nextRadarTopics = aggregateHotspots(hotspotChannelRes.data, hotspotDataRes.data);
        if (!hasInitializedRadar && nextRadarTopics.length > 0) {
          setExpandedRadarId(nextRadarTopics[0].id);
          setHasInitializedRadar(true);
        } else if (expandedRadarId && !nextRadarTopics.some((item) => item.id === expandedRadarId)) {
          setExpandedRadarId(null);
        }
      } catch (err) {
        console.error("热点数据加载失败", err);
        toast.error("热点数据加载失败，部分渠道抓取可能超时");
      } finally {
        setHotspotsLoading(false);
      }

    } catch (err) {
      toast.error("核心数据加载失败，请检查后端 API 是否已启动");
      setLoading(false);
      setHotspotsLoading(false);
    }
  }

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchData();
    }, 0);

    return () => window.clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // 轮询 loop 状态（每 3 秒）
  const fetchLoopStatus = React.useCallback(async () => {
    try {
      const res = await axios.get<LoopStatus>(`${API_BASE}/api/run-loop/status`);
      setLoopStatus(res.data);
    } catch { /* silent */ }
  }, []);

  React.useEffect(() => {
    void fetchLoopStatus();
  }, [fetchLoopStatus]);

  React.useEffect(() => {
    if (loopStatus.running) {
      loopPollingRef.current = setInterval(() => void fetchLoopStatus(), 3000);
    } else {
      if (loopPollingRef.current) {
        clearInterval(loopPollingRef.current);
        loopPollingRef.current = null;
      }
    }
    return () => {
      if (loopPollingRef.current) clearInterval(loopPollingRef.current);
    };
  }, [loopStatus.running, fetchLoopStatus]);

  const handleStartLoop = async () => {
    try {
      await axios.post(`${API_BASE}/api/scheduler/start_loop`, null, { params: { interval: 1.0 } });
      toast.success("轮询已启动，将依次执行所有账号，间隔 1 小时");
      setTimeout(() => void fetchLoopStatus(), 1000);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "启动失败");
    }
  };

  const handleStopLoop = async () => {
    try {
      await axios.post(`${API_BASE}/api/run-loop/stop`);
      if (loopStatus.phase === "stopping") {
        toast.success("已强制清理轮询状态");
      } else {
        toast.info("停止信号已发送，当前账号执行完毕后停止");
      }
      setTimeout(() => void fetchLoopStatus(), 1000);
    } catch (err: any) {
      toast.error(err.response?.data?.detail || "停止失败");
    }
  };

  const handleRun = async (accountName: string | null = null, index: number = 0) => {
    setLoading(true);
    try {
      const res = await axios.post<{ account_name: string }>(`${API_BASE}/api/run`, { account_name: accountName, index });
      const targetName = res.data.account_name;
      
      toast.success(`账号 ${targetName} 任务已发起`);
      
      // 开始追踪
      startTrackingTask(targetName);
    } catch (error: any) {
      const msg = error.response?.data?.detail || "任务启动失败";
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  const startTrackingTask = (accountName: string) => {
    // 初始状态
    setRunningTasks(prev => ({
      ...prev,
      [accountName]: {
        account_name: accountName,
        step: "启动中",
        status: "running",
        message: "正在连接后端...",
        updated_at: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })
      }
    }));

    const poll = async () => {
      try {
        const res = await axios.get<TaskStatus>(`${API_BASE}/api/tasks/status/${accountName}`);
        const status = res.data;
        
        setRunningTasks(prev => ({
          ...prev,
          [accountName]: { ...status, account_name: accountName }
        }));

        if (status.status === "success" || status.status === "failed") {
          // 15秒后自动清理
          setTimeout(() => {
            setRunningTasks(prev => {
              const next = { ...prev };
              delete next[accountName];
              return next;
            });
            // 任务成功后自动刷新历史记录
            if (status.status === "success") {
              fetchData();
            }
          }, 15000);
          return; // 停止轮询
        }

        // 继续轮询
        setTimeout(poll, 2000);
      } catch (err) {
        console.error("Polling failed", err);
        setTimeout(poll, 5000); // 出错则减缓频率
      }
    };

    void poll();
  };

  const handleSaveAccount = async () => {
    setLoading(true);
    try {
      await axios.post(`${API_BASE}/api/accounts`, editingAccount);
      toast.success(isNewAccount ? "账号已添加" : "账号配置已更新");
      setIsDialogOpen(false);
      void fetchData();
    } catch (error: any) {
      const msg = error.response?.data?.detail || "保存失败";
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  };

  const handleInitLogin = async (name: string) => {
    try {
      await axios.post(`${API_BASE}/api/init-login/${name}`);
      toast.info("登录窗口已启动，请在后台控制台完成登录");
    } catch (error: any) {
      const msg = error.response?.data?.detail || "启动登录失败";
      toast.error(msg);
    }
  };

  const openEditDialog = (account: Account | null = null) => {
    if (account) {
      setEditingAccount({
        ...account,
        config_override: {
          toutiao_category: "科技",
          topic_keywords: [],
          ...account.config_override,
        },
      });
      setIsNewAccount(false);
    } else {
      setEditingAccount({
        name: "",
        enabled: true,
        mode: "draft",
        config_override: {
          toutiao_category: "科技",
          topic_keywords: [],
        },
      });
      setIsNewAccount(true);
    }
    setIsDialogOpen(true);
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-50/50 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-xl border border-l-0 border-slate-200 bg-white shadow-sm">
        <header className="flex h-14 shrink-0 items-center gap-2 border-b px-4">
          <div className="flex flex-1 items-center gap-2">
            <SidebarTrigger className="-ml-1" />
            <Separator orientation="vertical" className="mx-2 h-4" />
            <h1 className="text-sm font-semibold text-slate-900">Dashboard</h1>
          </div>
          <div className="flex items-center gap-3">
            <Button onClick={fetchData} variant="ghost" size="icon" className="h-8 w-8">
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            </Button>
          </div>
        </header>

        <div className="flex-1 space-y-6 overflow-auto p-4 lg:p-6">
          <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
            <div className="space-y-6 xl:col-span-8">
              {/* 账号矩阵卡片布局 */}
              <div className="space-y-4">
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-base font-semibold text-slate-900">账号矩阵 (Accounts)</h2>
                    <p className="text-xs text-slate-500">管理异质化定位的头条媒体账号 (最多 6 个)</p>
                  </div>
                  {/* 轮询控制 */}
                  {loopStatus.running ? (
                    <div className="flex items-center gap-3">
                      {/* 状态pill */}
                      {loopStatus.phase === "waiting" ? (
                        <div className="flex items-center gap-1.5 rounded-full bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-700 border border-amber-200">
                          <span className="h-1.5 w-1.5 rounded-full bg-amber-400 animate-pulse" />
                          下轮 {countdown}
                        </div>
                      ) : (
                        <div className="flex items-center gap-1.5 rounded-full bg-indigo-50 px-3 py-1.5 text-xs font-medium text-indigo-700 border border-indigo-200">
                          <span className="h-1.5 w-1.5 rounded-full bg-indigo-500 animate-pulse" />
                          第 {loopStatus.round} 轮 · {loopStatus.current_account ?? "准备中"}
                        </div>
                      )}
                      <Button
                        onClick={handleStopLoop}
                        variant="outline"
                        className="h-8 border-rose-200 bg-rose-50 text-xs text-rose-600 hover:bg-rose-600 hover:text-white hover:border-rose-600 transition-all"
                      >
                        <span className="mr-1.5 h-2 w-2 rounded-sm bg-rose-500 inline-block" />
                        {loopStatus.phase === "stopping" ? "强制清理状态" : "停止轮询"}
                      </Button>
                    </div>
                  ) : (
                    <Button onClick={handleStartLoop} className="h-8 bg-indigo-600 text-xs hover:bg-indigo-700">
                      <Play className="mr-2 h-3 w-3" /> 开启轮询
                    </Button>
                  )}
                </div>

                {/* 轮次账号状态条（运行时展示） */}
                {loopStatus.running && loopStatus.accounts_status && (
                  <div className="flex flex-wrap gap-2 rounded-xl border border-indigo-100 bg-indigo-50/40 px-4 py-3">
                    {Object.entries(loopStatus.accounts_status).map(([name, st]) => {
                      const colors: Record<string, string> = {
                        pending: "bg-slate-100 text-slate-400 border-slate-200",
                        running: "bg-indigo-100 text-indigo-700 border-indigo-300 animate-pulse",
                        success: "bg-green-100 text-green-700 border-green-300",
                        failed:  "bg-rose-100 text-rose-600 border-rose-300",
                      };
                      const icons: Record<string, string> = {
                        pending: "○", running: "⟳", success: "✓", failed: "✗",
                      };
                      return (
                        <span key={name} className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-[11px] font-medium transition-all ${colors[st] ?? colors.pending}`}>
                          <span>{icons[st] ?? "○"}</span>
                          {name}
                        </span>
                      );
                    })}
                  </div>
                )}

                <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">
                  {Array.from({ length: 6 }).map((_, i) => {
                    const account = accounts[i];
                    if (account) {
                      return (
                        <Card 
                          key={account.name} 
                          className="group flex flex-col justify-between border-slate-200 bg-gradient-to-b from-white to-slate-50/30 p-4 shadow-none transition-all duration-300 ease-out hover:-translate-y-1 hover:border-indigo-300 hover:shadow-md hover:shadow-indigo-500/5"
                        >
                          <div className="mb-3 flex items-start justify-between gap-1.5">
                            <div className="min-w-0 flex-1">
                              <div className="flex items-center gap-1.5">
                                <h3 className="truncate text-sm font-bold text-slate-800 transition-colors group-hover:text-indigo-950">{account.name}</h3>
                                <button
                                  onClick={() => openEditDialog(account)}
                                  className="opacity-0 transition-opacity duration-200 group-hover:opacity-100 cursor-pointer"
                                  title="编辑账号"
                                >
                                  <Settings2 className="h-3 w-3 text-slate-400 hover:text-indigo-600" />
                                </button>
                              </div>
                              <Badge variant="secondary" className="mt-1 border-none bg-slate-100/80 px-1.5 py-0 text-[10px] font-normal text-slate-500 group-hover:bg-indigo-50 group-hover:text-indigo-600 transition-colors duration-300">
                                {account.config_override?.toutiao_category || "General"}
                              </Badge>
                            </div>
                            <div className="flex items-center gap-1.5 shrink-0">
                              <button
                                onClick={() => handleInitLogin(account.name)}
                                className="rounded bg-slate-50 p-1 text-slate-400 hover:bg-indigo-50 hover:text-indigo-600 transition-colors cursor-pointer"
                                title="登录/维护状态"
                              >
                                <Key className="h-3 w-3" />
                              </button>
                              <div className={`h-2 w-2 shrink-0 rounded-full transition-all duration-300 ${account.enabled ? "bg-green-500 shadow-[0_0_8px_rgba(34,197,94,0.6)]" : "bg-slate-300"}`} />
                            </div>
                          </div>

                          <div className="mt-auto pt-2">
                            <Button
                              onClick={() => handleRun(account.name)}
                              disabled={loading}
                              variant="outline"
                              size="sm"
                              className="h-8 w-full border-indigo-100 bg-indigo-50/20 text-[11px] font-semibold text-indigo-600 hover:bg-indigo-600 hover:text-white hover:border-indigo-600 hover:shadow-sm transition-all duration-200 cursor-pointer"
                            >
                              Run Account
                            </Button>
                          </div>
                        </Card>
                      );
                    }
                    const isAddable = i === (accounts.length || 0);
                    return (
                      <Card
                        key={`empty-${i}`}
                        onClick={() => isAddable && openEditDialog(null)}
                        className={`group flex flex-col items-center justify-center border-dashed p-4 shadow-none transition-all duration-300 ${
                          isAddable
                            ? "border-slate-200 bg-slate-50/30 cursor-pointer hover:bg-indigo-50/30 hover:border-indigo-300 hover:shadow-sm"
                            : "border-slate-100 bg-slate-50/10 opacity-40 cursor-not-allowed"
                        }`}
                      >
                        <div className={`rounded-full p-2 transition-all duration-300 ${
                          isAddable
                            ? "bg-indigo-50 text-indigo-600 group-hover:scale-110 group-hover:rotate-90 group-hover:bg-indigo-100"
                            : "bg-slate-50 text-slate-300"
                        } `}>
                          {isAddable ? <Plus className="h-3.5 w-3.5 transition-transform duration-300" /> : <Zap className="h-3.5 w-3.5" />}
                        </div>
                        <span className={`mt-2 text-[10px] font-medium transition-colors duration-300 ${
                          isAddable ? "text-slate-400 group-hover:text-indigo-600" : "text-slate-300"
                        }`}>
                          {isAddable ? "添加新账号" : "待分配槽位"}
                        </span>
                      </Card>
                    );
                  })}
                </div>
              </div>

              {/* 创作记录 */}
              <Card className="gap-0 border-slate-200 py-0 shadow-none">
                <CardHeader className="border-b px-6 py-4 flex-row items-center justify-between space-y-0">
                  <CardTitle className="text-base font-semibold">创作记录 (History)</CardTitle>
                  <Tabs value={activeTab} onValueChange={setActiveTab} className="w-auto">
                    <TabsList className="bg-slate-100/50 h-8">
                      <TabsTrigger value="all" className="text-[10px] h-7 px-3">全部</TabsTrigger>
                      {accounts.map(acc => (
                        <TabsTrigger key={acc.name} value={acc.name} className="text-[10px] h-7 px-3">
                          {acc.name}
                        </TabsTrigger>
                      ))}
                    </TabsList>
                  </Tabs>
                </CardHeader>
                <CardContent className="p-0">
                  <ScrollArea className="h-[500px]">
                    <Table>
                      <TableBody>
                        {filteredHistory.map((item) => (
                          <TableRow key={item.id} className="border-slate-50 hover:bg-slate-50/50">
                            <TableCell className="w-[100px] pl-6 text-[10px] text-slate-400 font-mono">{item.timestamp}</TableCell>
                            <TableCell className="max-w-[400px] truncate text-sm font-medium">{item.title}</TableCell>
                            <TableCell className="pr-6 text-right">
                              <Badge variant="outline" className="border-slate-200 text-[10px] font-normal text-slate-400">
                                {item.account}
                              </Badge>
                            </TableCell>
                          </TableRow>
                        ))}
                      </TableBody>
                    </Table>
                  </ScrollArea>
                </CardContent>
              </Card>
            </div>

            {/* 右侧热点栏 */}
            <div className="xl:col-span-4">
              <Card className="flex h-full flex-col gap-0 border-slate-200 py-0 shadow-none">
                <CardHeader className="border-b bg-indigo-50/20 px-6 py-4">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-base font-semibold text-indigo-900">全网热点</CardTitle>
                    <div className="flex items-center gap-2">
                      {hotspotsLoading && (
                        <RefreshCw className="h-3.5 w-3.5 animate-spin text-indigo-600" />
                      )}
                      <TrendingUp className="h-4 w-4 text-indigo-600" />
                    </div>
                  </div>
                </CardHeader>
                <CardContent className="flex-1 overflow-hidden p-0">
                  <ScrollArea className="h-[650px]">
                    <div className="space-y-1 p-4">
                      {radarTopics.map((topic, idx) => {
                        const isExpanded = expandedRadarId === topic.id;
                        return (
                          <div key={topic.id} className="overflow-hidden rounded-xl border border-transparent bg-white">
                            <button
                              type="button"
                              onClick={() => setExpandedRadarId(isExpanded ? null : topic.id)}
                              className="flex w-full items-center gap-3 rounded-xl px-2 py-3 text-left transition-colors hover:bg-slate-50"
                            >
                              <span
                                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-sm font-bold ${getRankColorClass(
                                  idx + 1
                                )
                                  } `}
                              >
                                {idx + 1}
                              </span>
                              <div className="min-w-0 flex-1">
                                <div className="truncate text-[15px] font-medium text-slate-900">{topic.title}</div>
                              </div>
                              <div className="shrink-0 text-slate-400">
                                {isExpanded ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
                              </div>
                            </button>

                            {isExpanded ? (
                              <div className="mx-2 mb-2 rounded-lg bg-slate-50 px-4 py-3">
                                {topic.occurrences.map((occurrence) => (
                                  <div key={`${occurrence.channelId} -${occurrence.rank} `} className="border-b border-slate-200 py-3 last:border-b-0">
                                    <div className="truncate text-[15px] font-medium text-slate-900">{occurrence.title}</div>
                                    <div className="mt-1 flex items-center gap-3 text-sm text-slate-500">
                                      <span>{occurrence.channelName}</span>
                                      <span>当前第 {occurrence.rank} 位</span>
                                    </div>
                                  </div>
                                ))}
                              </div>
                            ) : null}
                          </div>
                        );
                      })}
                    </div>
                  </ScrollArea>
                </CardContent>
              </Card>
            </div>
          </div>
        </div>
      </div>

      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="sm:max-w-[540px]">
          <DialogHeader>
            <DialogTitle>{isNewAccount ? "添加账号" : "编辑账号"}</DialogTitle>
            <DialogDescription>
              配置账号的主题偏好、运行模式及关键词过滤。
            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-6 py-4">
            <div className="grid gap-2">
              <Label htmlFor="name">账号名称</Label>
              <Input
                id="name"
                disabled={!isNewAccount}
                value={editingAccount.name}
                onChange={(e) => setEditingAccount({ ...editingAccount, name: e.target.value })}
                placeholder="例如：科技号、AI 视角"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="category">账号领域 (显示用)</Label>
              <Input
                id="category"
                value={editingAccount.config_override?.toutiao_category}
                onChange={(e) => setEditingAccount({
                  ...editingAccount,
                  config_override: { ...editingAccount.config_override, toutiao_category: e.target.value }
                })}
                placeholder="例如：科技, AI, 生活"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="keywords">账号定位 / 话题描述 (AI 语义匹配)</Label>
              <Input
                id="keywords"
                value={Array.isArray(editingAccount.config_override?.topic_keywords) ? editingAccount.config_override.topic_keywords.join(",") : ""}
                onChange={(e) => setEditingAccount({
                  ...editingAccount,
                  config_override: {
                    ...editingAccount.config_override,
                    topic_keywords: e.target.value.split(",").map(s => s.trim()).filter(Boolean)
                  }
                })}
                placeholder="例如：人工智能, 科技创新, 数码评测"
              />
              <p className="text-[11px] text-slate-500">支持语义匹配。可填话题方向，AI 会自动识别相关热点（如 AI 模型会自动关联到 AI 话题）。</p>
            </div>
            <div className="grid gap-2">
              <Label className="text-sm font-bold flex items-center gap-2 mb-1">
                运行模式
                <Badge variant="outline" className="text-[10px] font-normal text-slate-400">核心配置</Badge>
              </Label>
              <div className="grid grid-cols-2 gap-2">
                <Button
                  type="button"
                  variant={editingAccount.mode === "draft" ? "default" : "outline"}
                  className={`h-12 flex-col items-center justify-center gap-0.5 px-2 ${editingAccount.mode === "draft" ? "bg-indigo-600 hover:bg-indigo-700" : "border-slate-200"} `}
                  onClick={() => setEditingAccount({ ...editingAccount, mode: "draft" })}
                >
                  <span className="text-sm font-bold">仅存草稿</span>
                  <span className={`text-[10px] font-normal ${editingAccount.mode === "draft" ? "text-indigo-100" : "text-slate-500"}`}>人工审核模式</span>
                </Button>
                <Button
                  type="button"
                  variant={editingAccount.mode === "publish" ? "default" : "outline"}
                  className={`h-12 flex-col items-center justify-center gap-0.5 px-2 ${editingAccount.mode === "publish" ? "bg-indigo-600 hover:bg-indigo-700" : "border-slate-200"} `}
                  onClick={() => setEditingAccount({ ...editingAccount, mode: "publish" })}
                >
                  <span className="text-sm font-bold">自动发布</span>
                  <span className={`text-[10px] font-normal ${editingAccount.mode === "publish" ? "text-indigo-100" : "text-slate-500"}`}>全自动流水线</span>
                </Button>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <Label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={editingAccount.enabled}
                  onChange={(e) => setEditingAccount({ ...editingAccount, enabled: e.target.checked })}
                  className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-600"
                />
                启用该账号              </Label>
            </div>
          </div>
          <DialogFooter className="flex-col sm:flex-col gap-3">
            <Button onClick={handleSaveAccount} disabled={loading} className="w-full bg-indigo-600 hover:bg-indigo-700">
              {loading ? "保存中..." : "保存配置"}
            </Button>
            {!isNewAccount && (
              <Button
                variant="ghost"
                onClick={async () => {
                  if (confirm(`确定要删除账号 ${editingAccount.name} 吗？`)) {
                    setLoading(true);
                    try {
                      await axios.delete(`${API_BASE}/api/accounts/${editingAccount.name}`);
                      toast.success("账号已删除");
                      setIsDialogOpen(false);
                      void fetchData();
                    } catch {
                      toast.error("删除失败");
                    } finally {
                      setLoading(false);
                    }
                  }
                }}
                className="w-full text-rose-500 hover:bg-rose-50 hover:text-rose-600"
              >
                删除账号
              </Button>
            )}
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Toaster position="top-right" />

      {/* 实时任务进度面板 */}
      {Object.keys(runningTasks).length > 0 && (
        <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-3 max-w-sm w-full animate-in fade-in slide-in-from-right-4 duration-300">
          {Object.values(runningTasks).map((task) => (
            <Card key={task.account_name} className="overflow-hidden border-indigo-100 bg-white/95 shadow-xl backdrop-blur-md">
              <CardHeader className="bg-slate-50/50 px-4 py-2.5">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className={`h-1.5 w-1.5 rounded-full ${task.status === "failed" ? "bg-rose-500" : task.status === "success" ? "bg-green-500" : "bg-indigo-500 animate-pulse"}`} />
                    <span className="text-xs font-bold text-slate-700">{task.account_name}</span>
                  </div>
                  <span className="text-[10px] text-slate-400">{task.updated_at}</span>
                </div>
              </CardHeader>
              <CardContent className="px-4 py-3">
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-sm font-semibold text-indigo-600">{task.step}</span>
                  {task.status === "running" && (
                    <RefreshCw className="h-3 w-3 animate-spin text-indigo-400" />
                  )}
                </div>
                <p className="text-xs text-slate-500 leading-relaxed line-clamp-2">
                  {task.message}
                </p>
                {task.status === "success" && (
                  <div className="mt-2 flex items-center gap-1.5 text-[10px] text-green-600 font-medium">
                    <div className="rounded-full bg-green-100 p-0.5"><Plus className="h-2.5 w-2.5 rotate-45" /></div>
                    执行已圆满完成
                  </div>
                )}
                {task.status === "failed" && (
                  <div className="mt-2 text-[10px] text-rose-500 font-medium">
                    ⚠️ 遇到错误，请检查日志
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
