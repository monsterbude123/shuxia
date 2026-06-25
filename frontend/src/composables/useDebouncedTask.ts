

export function useDebouncedTask<T extends (...args: any[]) => Promise<any>>(
  fn: T,
  delayMs: number | (() => number),
  opts?: { onError?: (e: unknown) => void },
) {
  let timer: ReturnType<typeof setTimeout> | null = null
  let pending = false

  function schedule(...args: Parameters<T>) {
    if (pending) return
    const ms = typeof delayMs === "function" ? delayMs() : delayMs
    if (timer) clearTimeout(timer)
    timer = setTimeout(async () => {
      pending = true
      try { await fn(...args) } catch (e) { opts?.onError?.(e) }
      finally { pending = false }
    }, ms)
  }

  function cancel() {
    if (timer) { clearTimeout(timer); timer = null }
    pending = false
  }

  return { schedule, cancel }
}
