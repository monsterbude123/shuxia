<template>
  <div class="terminal-wrapper">
    <div v-if="showOnlineBanner" class="terminal-online-banner">终端在线</div>
    <div v-if="offlineMode" class="terminal-offline-banner is-offline">终端离线，仅本地命令模式</div>
    <div ref="terminalContainer" class="terminal-container" />
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import '@xterm/xterm/css/xterm.css'

const props = defineProps<{
  /** WebSocket 终端连接地址 */
  wsUrl?: string
}>()

const DEFAULT_WS_URL = 'ws://localhost:8765/api/v1/terminal/ws'

const terminalContainer = ref<HTMLElement | null>(null)
const ws = ref<WebSocket | null>(null)
const wsConnected = ref(false)
const offlineMode = ref(false)
const showOnlineBanner = ref(false)

let term: Terminal | null = null
let fitAddon: FitAddon | null = null
let currentLine = ''
let resizeObserver: ResizeObserver | null = null
let probeTimer: ReturnType<typeof setTimeout> | null = null
let reconnectTimer: ReturnType<typeof setTimeout> | null = null
let onlineBannerTimer: ReturnType<typeof setTimeout> | null = null

// ── WebSocket 连接 ──
function connectWS() {
  const url = props.wsUrl || DEFAULT_WS_URL

  try {
    ws.value = new WebSocket(url)
  } catch {
    // 浏览器不支持或 URL 无效 → 直接降级
    offlineMode.value = true
    return
  }

  // 3s 探活定时器
  probeTimer = setTimeout(() => {
    if (!wsConnected.value) {
      offlineMode.value = true
    }
  }, 3000)

  ws.value.onopen = () => {
    wsConnected.value = true
    offlineMode.value = false
    showOnlineBanner.value = true
    if (probeTimer) { clearTimeout(probeTimer); probeTimer = null }

    // 绿色提示条 2s 后自动消失
    if (onlineBannerTimer) clearTimeout(onlineBannerTimer)
    onlineBannerTimer = setTimeout(() => {
      showOnlineBanner.value = false
    }, 2000)
  }

  ws.value.onmessage = (event: MessageEvent) => {
    term?.write(event.data)
  }

  ws.value.onerror = () => {
    wsConnected.value = false
    offlineMode.value = true
    if (probeTimer) { clearTimeout(probeTimer); probeTimer = null }
  }

  ws.value.onclose = () => {
    wsConnected.value = false
    offlineMode.value = true
    // 5s 后重连
    if (reconnectTimer) clearTimeout(reconnectTimer)
    reconnectTimer = setTimeout(connectWS, 5000)
  }
}

// ── 本地命令处理（WS 断开时 fallback） ──
function handleLocalCommand(cmd: string) {
  const trimmed = cmd.trim()
  if (!trimmed) {
    writePrompt()
    return
  }

  switch (trimmed) {
    case 'clear':
      term?.clear()
      break
    case 'help':
      term?.writeln('\r\n可用的本地命令:')
      term?.writeln('  help    - 显示此帮助')
      term?.writeln('  clear   - 清屏')
      term?.writeln('  date    - 显示当前时间')
      term?.writeln('  whoami  - 你是谁')
      term?.writeln('  version - 书侠版本')
      break
    case 'date':
      term?.writeln('\r\n' + new Date().toLocaleString())
      break
    case 'whoami':
      term?.writeln('\r\n书侠 ShuXia · AI 驱动的亚文化小说创作引擎')
      break
    case 'version':
      term?.writeln('\r\nShuXia v0.4.0')
      break
    default:
      term?.writeln(`\r\n未知命令: ${trimmed}\r\n输入 "help" 查看可用命令。`)
      break
  }
  writePrompt()
}

function writePrompt() {
  term?.write('\r\n$ ')
}

onMounted(() => {
  if (!terminalContainer.value) return

  term = new Terminal({
    cursorBlink: true,
    fontSize: 13,
    fontFamily: 'var(--shuxia-font-mono, "Cascadia Code", Consolas, monospace)',
    theme: {
      background: 'var(--shuxia-bg-code, #1a1a2e)',
      foreground: 'var(--shuxia-text-primary, #e0e0e0)',
      cursor: 'var(--shuxia-accent, #818cf8)',
    },
    allowProposedApi: true,
  })

  fitAddon = new FitAddon()
  term.loadAddon(fitAddon)
  term.open(terminalContainer.value)

  // 自动适应容器尺寸
  nextTick(() => {
    fitAddon?.fit()
  })
  resizeObserver = new ResizeObserver(() => {
    fitAddon?.fit()
  })
  resizeObserver.observe(terminalContainer.value)

  // 监听键盘输入
  term.onData((data) => {
    if (wsConnected.value && ws.value && ws.value.readyState === WebSocket.OPEN) {
      // WS 模式：透传所有按键到后端 shell
      ws.value.send(data)
    } else {
      // 本地模式：逐行累积 + 本地命令处理
      if (data === '\r') {
        term?.write('\r\n')
        handleLocalCommand(currentLine)
        currentLine = ''
      } else if (data === '\x7f') {
        if (currentLine.length > 0) {
          currentLine = currentLine.slice(0, -1)
          term?.write('\b \b')
        }
      } else if (data === '\x03') {
        term?.write('^C')
        currentLine = ''
        writePrompt()
      } else if (data >= ' ') {
        currentLine += data
        term?.write(data)
      }
    }
  })

  // 欢迎信息
  term.writeln('═══════════════════════════════════════')
  term.writeln('  书侠 ShuXia · 终端')
  term.writeln('  输入 "help" 查看可用命令')
  term.writeln('═══════════════════════════════════════')
  writePrompt()

  // 建立 WebSocket 连接
  connectWS()
})

watch(() => props.wsUrl, () => {
  // wsUrl 变化时断开旧连接，重新连接
  if (ws.value) {
    ws.value.close()
    ws.value = null
  }
  wsConnected.value = false
  offlineMode.value = false
  connectWS()
})

onBeforeUnmount(() => {
  if (probeTimer) clearTimeout(probeTimer)
  if (reconnectTimer) clearTimeout(reconnectTimer)
  if (onlineBannerTimer) clearTimeout(onlineBannerTimer)
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
  ws.value?.close()
  ws.value = null
  term?.dispose()
  term = null
  fitAddon = null
})
</script>

<style scoped>
.terminal-wrapper {
  position: relative;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}

.terminal-online-banner,
.terminal-offline-banner {
  flex-shrink: 0;
  padding: 2px 12px;
  font-size: 11px;
  font-family: var(--shuxia-font-mono);
  text-align: center;
  transition: opacity var(--shuxia-transition-fast);
}

.terminal-online-banner {
  background: #1a3a1a;
  color: #4ade80;
  border-bottom: 1px solid #2d5a2d;
}

.terminal-offline-banner.is-offline {
  background: #3a3a1a;
  color: #facc15;
  border-bottom: 1px solid #5a5a2d;
}

.terminal-container {
  flex: 1;
  overflow: hidden;
}
</style>
