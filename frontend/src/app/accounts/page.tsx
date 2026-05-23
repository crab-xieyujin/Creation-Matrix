"use client";

import React, { useEffect, useState } from "react";
import axios from "axios";
import {
  Key,
  Plus,
  RefreshCw,
  Settings2,
  Zap,
} from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { SidebarTrigger } from "@/components/ui/sidebar";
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

export default function AccountsPage() {
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [loading, setLoading] = useState(false);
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

  async function fetchAccounts() {
    setLoading(true);
    try {
      const res = await axios.get<Account[]>(`${API_BASE}/api/accounts`);
      setAccounts(res.data);
    } catch {
      toast.error("账号数据加载失败");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      void fetchAccounts();
    }, 0);
    return () => window.clearTimeout(timeout);
  }, []);

  const handleRun = async (accountName: string) => {
    setLoading(true);
    try {
      await axios.post(`${API_BASE}/api/run`, { account_name: accountName });
      toast.success(`账号 ${accountName} 已启动任务`);
    } catch {
      toast.error("任务启动失败");
    } finally {
      setLoading(false);
    }
  };

  const handleSaveAccount = async () => {
    setLoading(true);
    try {
      await axios.post(`${API_BASE}/api/accounts`, editingAccount);
      toast.success(isNewAccount ? "账号已添加" : "账号配置已更新");
      setIsDialogOpen(false);
      void fetchAccounts();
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
      toast.info("登录窗口已启动，请在后端控制台完成扫码登录");
    } catch {
      toast.error("启动登录失败");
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
            <h1 className="text-sm font-semibold text-slate-900">账号管理 (Account Matrix)</h1>
          </div>
          <Button onClick={fetchAccounts} variant="ghost" size="icon" className="h-8 w-8">
            <RefreshCw className={`h - 3.5 w - 3.5 ${loading ? "animate-spin" : ""}`} />
          </Button>
        </header>

        <div className="flex-1 overflow-auto p-4 lg:p-8">
          <div className="mx-auto max-w-5xl space-y-8">
            <div className="space-y-2">
              <h2 className="text-2xl font-bold tracking-tight text-slate-900">账号矩阵管理</h2>
              <p className="text-slate-500">管理头条账号、登录状态和自动化任务配置。</p>
            </div>

            <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {Array.from({ length: 6 }).map((_, i) => {
                const account = accounts[i];
                if (account) {
                  return (
                    <Card key={account.name} className="group flex flex-col border-slate-200 bg-white p-6 shadow-none transition-all hover:border-indigo-200 hover:shadow-md">
                      <div className="mb-4 flex items-start justify-between">
                        <div className="min-w-0">
                          <div className="flex items-center gap-2">
                            <h3 className="truncate text-lg font-bold text-slate-900">{account.name}</h3>
                            <button
                              onClick={() => openEditDialog(account)}
                              className="rounded-full p-1 hover:bg-slate-100"
                            >
                              <Settings2 className="h-4 w-4 text-slate-400 hover:text-indigo-600" />
                            </button>
                          </div>
                          <Badge variant="secondary" className="mt-2 border-none bg-indigo-50 px-2 py-0.5 text-xs font-medium text-indigo-600">
                            {account.config_override?.toutiao_category || "未设置"}
                          </Badge>
                        </div>
                        <div className="flex items-center gap-3">
                          <button
                            onClick={() => handleInitLogin(account.name)}
                            className="rounded-lg bg-slate-50 p-2 text-slate-400 hover:bg-indigo-50 hover:text-indigo-600"
                            title="扫码登录"
                          >
                            <Key className="h-4 w-4" />
                          </button>
                          <div className={`h-3 w-3 shrink-0 rounded-full ${account.enabled ? "bg-green-500 shadow-[0_0_10px_rgba(34,197,94,0.5)]" : "bg-slate-300"}`} />
                        </div>
                      </div>

                      <div className="mb-6 space-y-2">
                        <div className="flex justify-between text-xs">
                          <span className="text-slate-400">运行模式</span>
                          <span className="font-medium text-slate-700">{account.mode === "publish" ? "发布模式" : "草稿模式"}</span>
                        </div>
                        <div className="flex justify-between text-xs">
                          <span className="text-slate-400">关键词</span>
                          <span className="max-w-[150px] truncate font-medium text-slate-700">
                            {Array.isArray(account.config_override?.topic_keywords) ? account.config_override.topic_keywords.join(",") : "未配置"}
                          </span>
                        </div>
                      </div>

                      <div className="mt-auto">
                        <Button
                          onClick={() => handleRun(account.name)}
                          disabled={loading}
                          className="h-10 w-full bg-slate-900 text-sm font-medium text-white hover:bg-slate-800"
                        >
                          立即执行任务
                        </Button>
                      </div>
                    </Card>
                  );
                }
                return (
                  <Card
                    key={`empty-${i}`}
                    onClick={() => i === (accounts.length || 0) && openEditDialog(null)}
                    className={`flex flex-col items-center justify-center border-2 border-dashed border-slate-200 bg-slate-50/50 p-8 shadow-none transition-all ${i === (accounts.length || 0) ? "cursor-pointer hover:bg-indigo-50/50 hover:border-indigo-200" : "opacity-50"}`}
                  >
                    <div className={`rounded-full p-3 ${i === (accounts.length || 0) ? "bg-indigo-100 text-indigo-600" : "bg-slate-100 text-slate-300"} `}>
                      {i === (accounts.length || 0) ? <Plus className="h-6 w-6" /> : <Zap className="h-6 w-6" />}
                    </div>
                    <span className="mt-4 text-sm font-semibold text-slate-400">
                      {i === (accounts.length || 0) ? "添加新账号" : "预留席位"}
                    </span>
                  </Card>
                );
              })}
            </div>
          </div>
        </div>
      </div>

      <Dialog open={isDialogOpen} onOpenChange={setIsDialogOpen}>
        <DialogContent className="sm:max-w-[540px]">
          <DialogHeader>
            <DialogTitle>{isNewAccount ? "添加矩阵账号" : "账号配置详情"}</DialogTitle>
            <DialogDescription>
              在此调整该账号的自动化策略。配置主题关键词后，系统将强制执行过滤。            </DialogDescription>
          </DialogHeader>
          <div className="grid gap-6 py-4">
            <div className="grid gap-2">
              <Label htmlFor="name" className="text-sm font-bold">账号名称</Label>
              <Input
                id="name"
                disabled={!isNewAccount}
                value={editingAccount.name}
                onChange={(e) => setEditingAccount({ ...editingAccount, name: e.target.value })}
                placeholder="例如：科技号、AI视觉"
                className="h-10"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="category" className="text-sm font-bold">账号领域 (显示用)</Label>
              <Input
                id="category"
                value={editingAccount.config_override?.toutiao_category}
                onChange={(e) => setEditingAccount({
                  ...editingAccount,
                  config_override: { ...editingAccount.config_override, toutiao_category: e.target.value }
                })}
                placeholder="例如：科技, AI, 生活"
                className="h-10"
              />
            </div>
            <div className="grid gap-2">
              <Label htmlFor="keywords" className="text-sm font-bold text-indigo-600">主题关键词 (非该主题不执行)</Label>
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
                placeholder="关键词以英文逗号分隔，例如 AI, 热点, 科技"
                className="h-10 border-indigo-100 focus:border-indigo-300"
              />
              <p className="text-[11px] text-slate-500 italic">添加后将作为该账号的选题筛选条件。</p>
            </div>
            <div className="grid gap-2">
              <Label className="text-sm font-bold">运行模式</Label>
              <div className="grid grid-cols-2 gap-2">
                <Button
                  type="button"
                  variant={editingAccount.mode === "draft" ? "default" : "outline"}
                  onClick={() => setEditingAccount({ ...editingAccount, mode: "draft" })}
                  className="h-auto flex-col items-start p-3"
                >
                  <span className="font-bold">草稿模式</span>
                  <span className="text-[10px] opacity-70">仅生成草稿，需要人工确认</span>
                </Button>
                <Button
                  type="button"
                  variant={editingAccount.mode === "publish" ? "default" : "outline"}
                  onClick={() => setEditingAccount({ ...editingAccount, mode: "publish" })}
                  className="h-auto flex-col items-start p-3"
                >
                  <span className="font-bold">发布模式</span>
                  <span className="text-[10px] opacity-70">自动生成并提交内容</span>
                </Button>
              </div>
            </div>
            <div className="flex items-center gap-4">
              <Label className="flex items-center gap-3 cursor-pointer">
                <input
                  type="checkbox"
                  checked={editingAccount.enabled}
                  onChange={(e) => setEditingAccount({ ...editingAccount, enabled: e.target.checked })}
                  className="h-5 w-5 rounded-md border-slate-300 text-indigo-600 focus:ring-indigo-600"
                />
                <span className="text-sm font-medium text-slate-700">启用该账号的自动化配置</span>
              </Label>
            </div>
          </div>
          <DialogFooter className="flex-col sm:flex-col gap-3 pt-4 border-t">
            <Button onClick={handleSaveAccount} disabled={loading} className="h-11 w-full bg-indigo-600 font-bold text-white hover:bg-indigo-700">
              {loading ? "提交中..." : "保存配置"}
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
                      void fetchAccounts();
                    } catch {
                      toast.error("删除失败");
                    } finally {
                      setLoading(false);
                    }
                  }
                }}
                className="h-10 w-full text-rose-500 hover:bg-rose-50 hover:text-rose-600"
              >
                移除账号
              </Button>
            )}
          </DialogFooter>
        </DialogContent>
      </Dialog>

      <Toaster position="top-right" />
    </div>
  );
}
