"use client"

import { useState, useEffect } from "react"
import { Camera, Mail, Phone, User, Shield, CheckCircle2, Loader2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import axios from "axios"
import { toast } from "sonner"

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://127.0.0.1:8081"

export default function ProfilePage() {
  const [loading, setLoading] = useState(false)
  const [fetching, setFetching] = useState(true)
  const [profile, setProfile] = useState({
    name: "",
    role: "",
    email: "",
    phone: "",
    avatar: ""
  })

  useEffect(() => {
    const fetchProfile = async () => {
      try {
        const res = await axios.get(`${API_BASE}/api/settings/profile`)
        setProfile(res.data)
      } catch (error) {
        console.error("Failed to fetch profile:", error)
        toast.error("加载个人资料失败")
      } finally {
        setFetching(false)
      }
    }
    fetchProfile()
  }, [])

  const handleSave = async () => {
    setLoading(true)
    try {
      await axios.post(`${API_BASE}/api/settings/profile`, profile)
      toast.success("资料更新成功")
    } catch (error) {
      console.error("Failed to save profile:", error)
      toast.error("保存失败，请检查后端服务")
    } finally {
      setLoading(false)
    }
  }

  if (fetching) {
    return (
      <div className="flex items-center justify-center h-64">
        <Loader2 className="size-8 animate-spin text-violet-600" />
      </div>
    )
  }

  return (
    <div className="max-w-3xl space-y-10 animate-in fade-in slide-in-from-right-4 duration-500">
      <section>
        <div className="flex items-center gap-2 mb-6">
          <div className="size-2 rounded-full bg-violet-600" />
          <h2 className="text-lg font-bold text-slate-900">基本信息</h2>
        </div>

        <div className="flex items-center gap-8 mb-8">
          <div className="relative group cursor-pointer">
            <Avatar className="size-24 border-4 border-slate-50 shadow-sm transition-all group-hover:opacity-70">
              <AvatarImage src={profile.avatar} />
              <AvatarFallback className="bg-slate-900 text-white text-2xl font-bold">
                {profile.name ? profile.name[0] : "指"}
              </AvatarFallback>
            </Avatar>
            <div className="absolute inset-0 flex items-center justify-center opacity-0 group-hover:opacity-100 transition-all">
              <Camera className="size-6 text-white" />
            </div>
          </div>
          <div className="space-y-2">
            <h3 className="text-sm font-bold text-slate-900">您的头像</h3>
            <p className="text-xs text-slate-500 leading-relaxed">
              支持 JPG, PNG 格式。建议尺寸为 256x256 像素。<br />
              头像时您在平台中的视觉标识。
            </p>
            <Button variant="outline" size="sm" className="h-8 rounded-lg text-xs font-bold">更换头像</Button>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-6">
          <div className="space-y-2">
            <Label className="text-xs font-bold text-slate-500 ml-1">用户姓名</Label>
            <div className="relative">
              <User className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-slate-400" />
              <Input
                value={profile.name}
                onChange={(e) => setProfile({ ...profile, name: e.target.value })}
                className="pl-10 h-11 rounded-xl border-slate-200 focus:border-violet-300"
              />
            </div>
          </div>
          <div className="space-y-2">
            <Label className="text-xs font-bold text-slate-500 ml-1">职位角色</Label>
            <Input
              value={profile.role}
              onChange={(e) => setProfile({ ...profile, role: e.target.value })}
              className="h-11 rounded-xl bg-slate-50 border-slate-200 text-slate-500"
            />
          </div>
        </div>
      </section>

      <section>
        <div className="flex items-center gap-2 mb-6">
          <div className="size-2 rounded-full bg-violet-600" />
          <h2 className="text-lg font-bold text-slate-900">联系方式</h2>
        </div>

        <div className="grid grid-cols-2 gap-6">
          <div className="space-y-2">
            <Label className="text-xs font-bold text-slate-500 ml-1">电子邮箱</Label>
            <div className="relative">
              <Mail className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-slate-400" />
              <Input
                value={profile.email}
                onChange={(e) => setProfile({ ...profile, email: e.target.value })}
                className="pl-10 h-11 rounded-xl border-slate-200 focus:border-violet-300"
              />
            </div>
          </div>
          <div className="space-y-2">
            <Label className="text-xs font-bold text-slate-500 ml-1">手机号码</Label>
            <div className="relative">
              <Phone className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-slate-400" />
              <Input
                value={profile.phone}
                onChange={(e) => setProfile({ ...profile, phone: e.target.value })}
                className="pl-10 h-11 rounded-xl border-slate-200 focus:border-violet-300"
              />
            </div>
          </div>
        </div>
      </section>

      <section>
        <div className="flex items-center gap-2 mb-6">
          <div className="size-2 rounded-full bg-violet-600" />
          <h2 className="text-lg font-bold text-slate-900">账号安全</h2>
        </div>

        <div className="p-4 rounded-2xl border border-slate-100 bg-slate-50/50 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="size-10 rounded-xl bg-emerald-100 text-emerald-600 flex items-center justify-center">
              <Shield className="size-5" />
            </div>
            <div>
              <div className="text-sm font-bold text-slate-900 flex items-center gap-2">
                双重身份验证 (2FA)
                <CheckCircle2 className="size-4 text-emerald-500 fill-emerald-500 text-white" />
              </div>
              <p className="text-xs text-slate-500 mt-0.5">您的账号已受到最高级别的安全保护</p>
            </div>
          </div>
          <Button variant="ghost" size="sm" className="text-xs font-bold text-violet-600">管理设置</Button>
        </div>
      </section>

      <div className="pt-6 border-t border-slate-100 flex justify-end gap-3">
        <Button variant="ghost" className="rounded-xl font-bold">重置修改</Button>
        <Button
          onClick={handleSave}
          disabled={loading}
          className="bg-violet-600 hover:bg-violet-700 text-white rounded-xl font-bold px-10 shadow-lg shadow-violet-200 transition-all active:scale-95 min-w-[140px]"
        >
          {loading ? (
            <>
              <Loader2 className="mr-2 h-4 w-4 animate-spin" />
              正在保存
            </>
          ) : "保存更改"}
        </Button>
      </div>
    </div>
  )
}