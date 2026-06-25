/** 全局 Toast 统一封装 — 替代各视图分散的 useMessage() */
import { useMessage } from 'naive-ui'

let _message: ReturnType<typeof useMessage> | null = null

function getMessage() {
  if (!_message) _message = useMessage()
  return _message
}

export function useToast() {
  const msg = getMessage()
  return {
    success(content: string, opts?: { duration?: number }) {
      msg.success(content, { duration: opts?.duration ?? 2500 })
    },
    error(content: string, opts?: { duration?: number }) {
      msg.error(content, { duration: opts?.duration ?? 4000 })
    },
    warning(content: string, opts?: { duration?: number }) {
      msg.warning(content, { duration: opts?.duration ?? 3000 })
    },
    info(content: string, opts?: { duration?: number }) {
      msg.info(content, { duration: opts?.duration ?? 2500 })
    },
  }
}
