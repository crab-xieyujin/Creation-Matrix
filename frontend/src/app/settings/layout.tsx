"use client"

import Link from "next/link"
import { usePathname } from "next/navigation"
import { User, Cpu, FileText, ChevronRight, Settings2 } from "lucide-react"
import { cn } from "@/lib/utils"
import { SidebarTrigger } from "@/components/ui/sidebar"
import { Separator } from "@/components/ui/separator"
import { ComplianceHeader } from "@/components/compliance-shell"

const SETTINGS_MENU = [
  {
    title: "基本信息",
    href: "/settings/profile",
    icon: <User className="size-4" />,
  },
  {
    title: "账号管理",
    href: "/settings/accounts",
    icon: <Settings2 className="size-4" />,
  },
  {
    title: "模型管理",
    href: "/settings/models",
    icon: <Cpu className="size-4" />,
  },
  {
    title: "调用日志",
    href: "/settings/logs",
    icon: <FileText className="size-4" />,
  }
]

export default function SettingsLayout({
  children,
}: {
  children: React.ReactNode
}) {
  const pathname = usePathname()
  const activeMenu = SETTINGS_MENU.find(item => pathname === item.href) || SETTINGS_MENU[0]

  return (
    <div className="flex h-screen flex-col bg-slate-50/60 p-2 lg:p-4 overflow-hidden">
      {/* 核心标准框架：带圆角、边框和阴影的“大方框” */}
      <div className="flex flex-1 flex-col overflow-hidden rounded-[20px] border border-slate-200 bg-white shadow-sm">

        {/* 标准 Header 嵌入方框顶部 - 移除冗余描述 */}
        <ComplianceHeader
          title={`系统管理 / ${activeMenu.title}`}
        />

        <div className="flex flex-1 overflow-hidden">
          {/* 左侧二级菜单 - 采用标准分割线布局 */}
          <aside className="w-64 border-r border-slate-100 flex flex-col p-4 gap-1 shrink-0 bg-slate-50/30">
            <div className="px-3 py-2 text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2">管理目录</div>
            {SETTINGS_MENU.map((item) => {
              const isActive = pathname === item.href
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "group flex items-center gap-3 px-3 py-2.5 rounded-xl transition-all font-bold text-sm",
                    isActive
                      ? "bg-white text-violet-600 shadow-sm border border-slate-100"
                      : "text-slate-500 hover:text-slate-900 hover:bg-white/50"
                  )}
                >
                  <div className={cn(
                    "size-8 rounded-lg flex items-center justify-center transition-all",
                    isActive ? "bg-violet-600 text-white" : "bg-slate-100 text-slate-400 group-hover:text-slate-600"
                  )}>
                    {item.icon}
                  </div>
                  {item.title}
                  {isActive && <ChevronRight className="ml-auto size-4 text-violet-400" />}
                </Link>
              )
            })}
          </aside>

          {/* 右侧业务内容区 */}
          <main className="flex-1 overflow-y-auto bg-white p-8 lg:p-10">
            <div className="w-full">
              {children}
            </div>
          </main>
        </div>
      </div>
    </div>
  )
}