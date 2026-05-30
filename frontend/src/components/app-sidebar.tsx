"use client"

import * as React from "react"
import {
  DatabaseIcon,
  FileCheckIcon,
  FlameIcon,
  LayoutDashboardIcon,
  MessageSquareIcon,
  PenToolIcon,
  Settings2Icon,
  ShieldCheckIcon,
} from "lucide-react"

import { NavMain } from "@/components/nav-main"
import { NavSecondary } from "@/components/nav-secondary"
import { NavUser } from "@/components/nav-user"
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
} from "@/components/ui/sidebar"

const data = {
  user: {
    name: "DearClaw Admin",
    email: "admin@dearclaw.ai",
    avatar: "",
  },
  navMain: [
    {
      title: "首页",
      url: "/",
      icon: <LayoutDashboardIcon />,
    },
    {
      title: "热点",
      url: "/hotspots",
      icon: <FlameIcon />,
    },
    {
      title: "话题池",
      url: "/topics",
      icon: <DatabaseIcon />,
    },
    {
      title: "创作",
      url: "/create/chat",
      icon: <MessageSquareIcon />,
    },
    {
      title: "写手",
      url: "/create/writers",
      icon: <PenToolIcon />,
    },
    {
      title: "审稿中心",
      url: "/review",
      icon: <FileCheckIcon />,
    },
    {
      title: "风控治理",
      url: "/compliance",
      icon: <ShieldCheckIcon />,
      items: [
        {
          title: "敏感词管理",
          url: "/compliance/sensitive-rules",
        },
        {
          title: "风控规则",
          url: "/compliance/risk-rules",
        },
        {
          title: "风险记录",
          url: "/compliance/risk-hits",
        },
        {
          title: "投诉反馈",
          url: "/compliance/feedback-management",
        },
        {
          title: "风险溯源",
          url: "/compliance/trace",
        },
      ],
    },
  ],
  navSecondary: [
    {
      title: "系统管理",
      url: "/settings",
      icon: <Settings2Icon />,
    },
  ],
}

export function AppSidebar({ ...props }: React.ComponentProps<typeof Sidebar>) {
  return (
    <Sidebar collapsible="icon" {...props} className="border-r-0 bg-transparent">
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton size="lg">
              <span className="flex aspect-square size-8 items-center justify-center rounded-lg bg-slate-900 text-white">
                <span className="size-4 rounded-full border-2 border-white" />
              </span>
              <span className="flex flex-col gap-0.5 leading-none">
                <span className="text-sm font-semibold">DearClaw</span>
                <span className="text-[10px] font-medium text-slate-500">AI Command Center</span>
              </span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>
      <SidebarContent>
        <NavMain items={data.navMain} />
        <NavSecondary items={data.navSecondary} className="mt-auto" />
      </SidebarContent>
      <SidebarFooter>
        <NavUser user={data.user} />
      </SidebarFooter>
    </Sidebar>
  )
}
