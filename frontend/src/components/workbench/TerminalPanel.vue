<template>
  <div ref="terminalContainer" class="terminal-container" />
</template>

<script setup lang="ts">
import { ref, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { Terminal } from '@xterm/xterm'
import { FitAddon } from '@xterm/addon-fit'
import '@xterm/xterm/css/xterm.css'

const props = defineProps<{
  /** 可选：连接后端 WebSocket 终端 */
  wsUrl?: string
}>()

const terminalContainer = ref<HTMLElement | null>(null)
let term: Terminal | null = null
let fitAddon: FitAddon | null = null
let currentLine = ''
let resizeObserver: ResizeObserver | null = null

// ── 本地命令处理（ponytail: 后续接后端 WebSocket 升级） ──
function handleCommand(cmd: string) {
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
    if (data === '\r') {
      // Enter — 执行当前行
      term?.write('\r\n')
      handleCommand(currentLine)
      currentLine = ''
    } else if (data === '\x7f') {
      // Backspace
      if (currentLine.length > 0) {
        currentLine = currentLine.slice(0, -1)
        term?.write('\b \b')
      }
    } else if (data === '\x03') {
      // Ctrl+C
      term?.write('^C')
      currentLine = ''
      writePrompt()
    } else if (data >= ' ') {
      currentLine += data
      term?.write(data)
    }
  })

  // 欢迎信息
  term.writeln('═══════════════════════════════════════')
  term.writeln('  书侠 ShuXia · 终端')
  term.writeln('  输入 "help" 查看可用命令')
  term.writeln('═══════════════════════════════════════')
  writePrompt()
})

watch(() => props.wsUrl, (url) => {
  if (url && term) {
    term.writeln(`\r\n[INFO] WebSocket 终端连接: ${url}`)
    // ponytail: WebSocket 升级时在此接入 | 触发条件: 后端终端 WebSocket 就绪
  }
})

onBeforeUnmount(() => {
  if (resizeObserver) {
    resizeObserver.disconnect()
    resizeObserver = null
  }
  term?.dispose()
  term = null
  fitAddon = null
})
</script>

<style scoped>
.terminal-container {
  width: 100%;
  height: 100%;
  overflow: hidden;
}
</style>
