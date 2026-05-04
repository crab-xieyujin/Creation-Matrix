"use client"

import * as React from "react"
import { useState, useEffect, type ReactNode } from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { ChevronDown } from "lucide-react"
import { cn } from "@/lib/utils"
import {
  SidebarGroup,
  SidebarGroupContent,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarMenuSub,
  SidebarMenuSubItem,
  SidebarMenuSubButton,
} from "@/components/ui/sidebar"

interface NavItem {
  title: string
  url: string
  icon?: ReactNode
  items?: {
    title: string
    url: string
  }[]
}

export function NavMain({
  items,
}: {
  items: NavItem[]
}) {
  const pathname = usePathname()
  const [openItems, setOpenItems] = useState<string[]>([])

  // 初始展开包含当前路径的项目
  useEffect(() => {
    const activeItem = items.find(item =>
      item.items?.some(sub => pathname.startsWith(sub.url))
    )
    if (activeItem && !openItems.includes(activeItem.title)) {
      setOpenItems(prev => [...prev, activeItem.title])
    }
  }, [pathname, items])

  const toggleItem = (title: string) => {
    setOpenItems(prev =>
      prev.includes(title)
        ? prev.filter(t => t !== title)
        : [...prev, title]
    )
  }

  return (
    <SidebarGroup>
      <SidebarGroupContent className="flex flex-col gap-2">
        <SidebarMenu>
          {items.map((item) => {
            const hasSubItems = item.items && item.items.length > 0
            const isOpen = openItems.includes(item.title)
            const isActive =
              pathname === item.url ||
              (item.url !== "/" && pathname.startsWith(`${item.url}/`)) ||
              (hasSubItems && item.items?.some(sub => pathname.startsWith(sub.url)))

            return (
              <SidebarMenuItem key={item.title}>
                <SidebarMenuButton
                  isActive={isActive}
                  tooltip={item.title}
                  onClick={hasSubItems ? () => toggleItem(item.title) : undefined}
                  className={cn(hasSubItems && "justify-between")}
                  render={
                    !hasSubItems ? (
                      <Link href={item.url}>
                        {item.icon}
                        <span>{item.title}</span>
                      </Link>
                    ) : (
                      <div className="flex items-center gap-2 w-full cursor-pointer">
                        {item.icon}
                        <span>{item.title}</span>
                        <ChevronDown className={cn(
                          "ml-auto size-4 transition-transform duration-200",
                          isOpen && "rotate-180"
                        )} />
                      </div>
                    )
                  }
                />

                {hasSubItems && isOpen && (
                  <SidebarMenuSub className="animate-in fade-in slide-in-from-top-1 duration-200">
                    {item.items?.map((subItem) => (
                      <SidebarMenuSubItem key={subItem.title}>
                        <SidebarMenuSubButton
                          isActive={pathname === subItem.url}
                          render={
                            <Link href={subItem.url}>
                              <span>{subItem.title}</span>
                            </Link>
                          }
                        />
                      </SidebarMenuSubItem>
                    ))}
                  </SidebarMenuSub>
                )}
              </SidebarMenuItem>
            )
          })}
        </SidebarMenu>
      </SidebarGroupContent>
    </SidebarGroup>
  )
}