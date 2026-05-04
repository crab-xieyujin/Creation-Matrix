"use client";

import React, { useEffect, useState } from "react";
import axios from "axios";
import {
  ChevronRight,
  ExternalLink,
  RefreshCw,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Toaster, toast } from "sonner";
import { Separator } from "@/components/ui/separator";
import { SidebarTrigger } from "@/components/ui/sidebar";

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8081";

interface HotspotItem {
  title: string;
  hot_score?: string;
  url?: string;
  platform?: string;
  likes?: number;
  comments?: number;
  shares?: number;
  read_count?: string;
  metrics?: Array<{
    label: string;
    value: number | string;
  }>;
}

interface HotspotChannel {
  id: string;
  name: string;
  enabled: boolean;
}

export default function HotspotsPage() {
  const [channels, setChannels] = useState<HotspotChannel[]>([]);
  const [hotspotData, setHotspotData] = useState<Record<string, HotspotItem[]>>({});
  const [loading, setLoading] = useState(true);

  async function fetchInitialData() {
    try {
      const [channelsRes, dataRes] = await Promise.all([
        axios.get<HotspotChannel[]>(`${API_BASE}/api/hotspots/channels`),
        axios.get<Record<string, HotspotItem[]>>(`${API_BASE}/api/hotspots/data`),
      ]);
      setChannels(channelsRes.data.filter((channel) => channel.enabled));
      setHotspotData(dataRes.data);
    } catch {
      toast.error("热点数据加载失败");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void fetchInitialData();
    }, 0);

    return () => window.clearTimeout(timer);
  }, []);

  const formatMetricValue = (value?: number | string) => {
    if (value === undefined || value === null || value === "") {
      return "--";
    }

    if (typeof value === "number") {
      return value > 0 ? value.toLocaleString("zh-CN") : "--";
    }

    const numeric = Number(value);
    if (Number.isFinite(numeric) && numeric > 0) {
      return numeric.toLocaleString("zh-CN");
    }

    return value;
  };

  const buildMetrics = (item: HotspotItem) => {
    if (item.metrics && item.metrics.length > 0) {
      return item.metrics
        .filter((metric) => metric.value !== undefined && metric.value !== null && metric.value !== "")
        .map((metric) => ({
          label: metric.label,
          value: formatMetricValue(metric.value),
        }));
    }

    const fallbackMetrics = [
      { label: "评论", value: item.comments },
      { label: "点赞", value: item.likes },
      { label: "转发", value: item.shares },
      { label: "阅读", value: item.read_count },
      { label: "热度", value: item.hot_score },
    ];

    return fallbackMetrics
      .filter((metric) => metric.value !== undefined && metric.value !== null && metric.value !== "" && metric.value !== 0)
      .map((metric) => ({
        label: metric.label,
        value: formatMetricValue(metric.value),
      }));
  };

  const handleRefresh = () => {
    setLoading(true);
    void fetchInitialData();
  };

  return (
    <div className="flex min-h-screen flex-col bg-slate-50/50 p-2 lg:p-4">
      <div className="flex flex-1 flex-col overflow-hidden rounded-xl bg-[#F8F9FA]">
        <header className="flex h-14 shrink-0 items-center gap-2 border-b bg-white px-4">
          <div className="flex flex-1 items-center gap-2">
            <SidebarTrigger className="-ml-1" />
            <Separator orientation="vertical" className="mx-2 h-4" />
            <h1 className="text-sm font-bold tracking-tight text-slate-800">热点矩阵</h1>
          </div>
          <div className="flex items-center gap-2">
            <Button onClick={handleRefresh} variant="ghost" size="sm" className="h-8 gap-2 text-slate-500">
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              <span className="text-xs">刷新数据</span>
            </Button>
          </div>
        </header>

        <div className="flex-1 overflow-hidden p-2 lg:p-3">
          {loading && Object.keys(hotspotData).length === 0 ? (
            <div className="grid h-full grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
              {[1, 2, 3].map((i) => (
                <Card key={i} className="h-full animate-pulse border-none bg-white shadow-sm" />
              ))}
            </div>
          ) : (
            <div className="grid h-full grid-cols-1 gap-6 overflow-hidden md:grid-cols-2 lg:grid-cols-3">
              {channels.map((channel) => (
                <Card key={channel.id} className="flex flex-col overflow-hidden rounded-2xl border-none bg-white shadow-sm">
                  <CardHeader className="flex flex-row items-center justify-between border-b border-slate-50 px-5 py-3">
                    <div className="flex items-center gap-2">
                      <div className="h-4 w-1.5 rounded-full bg-indigo-600" />
                      <CardTitle className="text-[15px] font-bold text-slate-800">{channel.name}</CardTitle>
                    </div>
                    <Button variant="ghost" size="sm" className="h-auto p-0 text-[11px] text-slate-400 hover:text-indigo-600">
                      榜单
                      <ChevronRight className="ml-0.5 h-3 w-3" />
                    </Button>
                  </CardHeader>
                  <CardContent className="flex-1 overflow-hidden p-0">
                    <ScrollArea className="h-[calc(100vh-220px)]">
                      <div className="p-1">
                        {hotspotData[channel.id]?.map((item, idx) => (
                          <div
                            key={idx}
                            className="group relative flex gap-3 border-b border-slate-50 px-4 py-3 transition-all last:border-0 hover:bg-slate-50/80"
                          >
                            <div className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center">
                              <span
                                className={`text-xs font-bold ${
                                  idx === 0
                                    ? "text-red-500"
                                    : idx === 1
                                      ? "text-orange-500"
                                      : idx === 2
                                        ? "text-amber-500"
                                        : "text-slate-300"
                                }`}
                              >
                                {idx + 1}
                              </span>
                            </div>

                            <div className="min-w-0 flex-1 pr-10">
                              <h4 className="line-clamp-2 text-[13px] font-medium leading-snug text-slate-700 transition-colors group-hover:text-indigo-600">
                                {item.title}
                              </h4>
                              <div className="mt-1.5 grid grid-cols-2 gap-x-3 gap-y-1.5 text-[10px] text-slate-400">
                                {buildMetrics(item).length > 0 ? (
                                  buildMetrics(item).map((metric) => (
                                    <div key={metric.label} className="flex min-w-0 items-center gap-1.5">
                                      <span className="shrink-0 text-slate-400">{metric.label}</span>
                                      <span className="truncate font-medium text-slate-500">{metric.value}</span>
                                    </div>
                                  ))
                                ) : (
                                  <div className="col-span-2 text-[10px] text-slate-400">暂无公开指标</div>
                                )}
                              </div>
                            </div>

                            {item.url ? (
                              <a
                                href={item.url}
                                target="_blank"
                                rel="noreferrer"
                                className="absolute right-3 top-1/2 -translate-y-1/2 transform text-slate-400 opacity-0 transition-all group-hover:translate-x-[-4px] group-hover:opacity-100 hover:text-indigo-600"
                                aria-label={`打开 ${item.title}`}
                              >
                                <ExternalLink className="h-4 w-4" />
                              </a>
                            ) : null}
                          </div>
                        ))}
                      </div>
                    </ScrollArea>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}
        </div>
      </div>
      <Toaster position="top-right" />
    </div>
  );
}
