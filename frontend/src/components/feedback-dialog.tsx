"use client"

import * as React from "react"
import { PlusIcon, XIcon, Loader2Icon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog"
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select"
import { Textarea } from "@/components/ui/textarea"
import { Label } from "@/components/ui/label"
import { cn } from "@/lib/utils"

interface FeedbackDialogProps {
  open: boolean
  onOpenChange: (open: boolean) => void
}

export function FeedbackDialog({ open, onOpenChange }: FeedbackDialogProps) {
  console.log("FeedbackDialog open state:", open)
  const [type, setType] = React.useState<string>("")
  const [content, setContent] = React.useState("")
  const [images, setImages] = React.useState<string[]>([])
  const [isSubmitting, setIsSubmitting] = React.useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!type) {
      toast.error("请选择反馈类型")
      return
    }
    if (!content.trim()) {
      toast.error("请输入反馈内容")
      return
    }

    setIsSubmitting(true)
    // 模拟提交
    await new Promise((resolve) => setTimeout(resolve, 1500))
    setIsSubmitting(false)

    toast.success("反馈已提交，我们将尽快处理")
    onOpenChange(false)
    resetForm()
  }

  const resetForm = () => {
    setType("")
    setContent("")
    setImages([])
  }

  const handleImageUpload = () => {
    if (images.length >= 5) {
      toast.warning("最多上传 5 张图片")
      return
    }
    // 妯℃嫙鍥剧墖涓婁紶
    const mockImage = `https://picsum.photos/seed/${Math.random()}/200/200`
    setImages([...images, mockImage])
  }

  const removeImage = (index: number) => {
    setImages(images.filter((_, i) => i !== index))
  }

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-[480px]">
        <DialogHeader>
          <DialogTitle className="text-lg font-semibold">投诉反馈</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="space-y-6 py-4">
          <div className="space-y-2">
            <Label className="flex items-center gap-1 text-sm font-semibold text-slate-700">
              反馈类型 <span className="text-destructive">*</span>
            </Label>
            <Select value={type} onValueChange={setType} modal={false}>
              <SelectTrigger className="h-10 w-full border-slate-200">
                <SelectValue placeholder="请选择反馈类型" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="bug">功能异常</SelectItem>
                <SelectItem value="suggestion">产品建议</SelectItem>
                <SelectItem value="complaint">投诉</SelectItem>
                <SelectItem value="other">其他</SelectItem>
              </SelectContent>
            </Select>
          </div>

          <div className="space-y-2">
            <Label className="flex items-center gap-1 text-sm font-semibold text-slate-700">
              反馈内容 <span className="text-destructive">*</span>
            </Label>
            <div className="relative">
              <Textarea
                placeholder="请详细描述您的问题或建议，我们将尽快处理..."
                className="min-h-[140px] resize-none border-slate-200 pr-4 pb-8"
                value={content}
                onChange={(e) => setContent(e.target.value.slice(0, 1000))}
                maxLength={1000}
              />
              <div className="absolute right-3 bottom-2 text-xs text-slate-400">
                {content.length}/1000
              </div>
            </div>
          </div>

          <div className="space-y-2">
            <Label className="text-sm font-semibold text-slate-700">
              上传图片 <span className="text-xs font-normal text-slate-400">(选填，最多 5 张，每张不超过 5MB)</span>
            </Label>
            <div className="flex flex-wrap gap-3">
              {images.map((img, index) => (
                <div key={index} className="group relative size-20 rounded-lg border border-slate-200 bg-slate-50">
                  <img src={img} alt="upload" className="size-full rounded-lg object-cover" />
                  <button
                    type="button"
                    onClick={() => removeImage(index)}
                    className="absolute -top-2 -right-2 flex size-5 items-center justify-center rounded-full bg-slate-500 text-white shadow-sm opacity-0 transition-opacity group-hover:opacity-100"
                  >
                    <XIcon className="size-3" />
                  </button>
                </div>
              ))}
              {images.length < 5 && (
                <button
                  type="button"
                  onClick={handleImageUpload}
                  className="flex size-20 flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-slate-300 bg-slate-50 transition-colors hover:border-slate-400 hover:bg-slate-100"
                >
                  <PlusIcon className="size-6 text-slate-400" />
                  <span className="text-xs text-slate-400">点击上传</span>
                </button>
              )}
            </div>
          </div>

          <DialogFooter className="mt-4 gap-3">
            <Button
              type="button"
              variant="outline"
              onClick={() => onOpenChange(false)}
              className="h-10 flex-1 border-slate-200 text-slate-600 sm:flex-none"
            >
              取消
            </Button>
            <Button
              type="submit"
              disabled={isSubmitting}
              className="h-10 flex-1 rounded-xl px-8 font-bold transition-all sm:min-w-[100px] sm:flex-none"
            >
              {isSubmitting ? (
                <>
                  <Loader2Icon className="mr-2 size-4 animate-spin" />
                  提交中...
                </>
              ) : (
                "提交"
              )}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}