/** 实时规则检查 composable — 前端侧术语红线 + 角色红线 + 感官通道 */
import { ref, watch, type Ref } from "vue"

// ── 术语红线规则（从 Python term_scanner.py 移植）──
interface TermRule {
  key: string
  canonical: string
  variants: string[]
}

const TERM_RULES: TermRule[] = [
  { key: "系统", canonical: "天道/神识体系", variants: ["系统们","系统的","系统了","系统化","操作系统","文件系统"] },
  { key: "数据", canonical: "神识观测/灵场记录", variants: ["数据们","数据的","数据了","数据库","数据集"] },
  { key: "代码", canonical: "法则纹路", variants: ["代码们","代码的","代码了"] },
  { key: "蓝屏", canonical: "识海震荡", variants: ["蓝屏了","蓝屏的"] },
  { key: "算力", canonical: "神识/念力", variants: ["算力们","算力的","算力了"] },
  { key: "带宽", canonical: "周天运行效率", variants: ["带宽的","带宽了","高带宽","低带宽"] },
  { key: "监控", canonical: "神识追踪/灵场追踪", variants: ["监控了","监控的","监控们","被监控"] },
  { key: "扫描", canonical: "神识扫描", variants: ["扫描了","扫描的","扫描中","逐帧扫描","逐帧"] },
  { key: "数据库", canonical: "名册/档案", variants: ["数据库的","数据库里","数据库们"] },
  { key: "算法", canonical: "宗门推演/执事判断", variants: ["算法们","算法的","算法了","算法化"] },
  { key: "流程", canonical: "宗门规矩", variants: ["流程化","流程的","流程了","流程们"] },
  { key: "SOP", canonical: "宗门规矩", variants: ["SOP的","SOP了"] },
  { key: "系统判定", canonical: "执事判断", variants: ["系统判定了","系统判定的"] },
  { key: "算法判定", canonical: "执事判断", variants: ["算法判定了","算法判定的"] },
  { key: "杀毒软件", canonical: "偏执的完美主义者/猎人", variants: ["杀毒软件般","杀毒软件一样"] },
  { key: "高效杀毒软件", canonical: "偏执的完美主义者", variants: [] },
  { key: "极致的职业化", canonical: "偏执的完美主义者/猎人", variants: [] },
  { key: "污染面评估", canonical: "狩猎逻辑", variants: ["污染面评估的","污染面评估了"] },
  { key: "非人格化清除", canonical: "猎人的兴趣", variants: [] },
  { key: "标记库", canonical: "名册/档案", variants: ["标记库里","标记库的"] },
  { key: "调取监控", canonical: "神识追踪/灵场追踪", variants: ["调取了监控","调取过监控"] },
  { key: "调监控", canonical: "神识追踪", variants: ["调了监控","调过监控"] },
  { key: "逐帧筛查", canonical: "神识追踪", variants: [] },
  { key: "一帧一帧", canonical: "神识追踪", variants: [] },
  { key: "恐惧驱动", canonical: "愤怒羞耻+恐惧", variants: ["恐惧驱动的","恐惧驱动着"] },
  { key: "例行扫描", canonical: "执事审查", variants: [] },
  { key: "自动巡检", canonical: "执事审查", variants: [] },
  { key: "算法扫描", canonical: "执事审查", variants: [] },
  { key: "关键词扫描", canonical: "个人审阅+直觉", variants: [] },
  { key: "系统自动标记", canonical: "执事判断", variants: [] },
]

export interface TermViolation {
  alias: string
  canonical: string
  line: number
  context: string
  matchWord: string
}

export interface SensoryCoverage {
  visual: number     // 视觉关键词命中次数
  auditory: number   // 听觉
  tactile: number    // 触觉
  olfactory: number  // 嗅觉
}

export interface RealtimeRuleResult {
  violations: TermViolation[]
  sensory: SensoryCoverage
  totalViolations: number
}

// ── 感官通道关键词 ──
const SENSORY_PATTERNS: [keyof SensoryCoverage, RegExp][] = [
  ["visual",     /看到|看见|望|视|光|色|暗|亮|影|映|闪烁|浮现|显现|目光|注视|凝望/g],
  ["auditory",   /听到|听见|声|响|音|嗡|鸣|吼|啸|叫|喊|说|道|低沉|尖锐|嘈杂|安静/g],
  ["tactile",    /触|碰|冷|热|烫|凉|温|痛|麻|痒|震|压|刺|沉重|轻盈|粗糙|光滑/g],
  ["olfactory",  /闻|嗅|香|臭|腥|焦|清|刺鼻|气味|味道/g],
]

// ── 构建匹配正则（按长度降序，最长优先匹配）──
let _termPatterns: [RegExp, TermRule][] | null = null
function getTermPatterns(): [RegExp, TermRule][] {
  if (_termPatterns) return _termPatterns
  _termPatterns = []
  for (const rule of TERM_RULES) {
    const tokens = [rule.key, ...rule.variants]
    tokens.sort((a, b) => b.length - a.length)
    const escaped = tokens.map(t => t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"))
    const pattern = new RegExp(escaped.join("|"), "g")
    _termPatterns.push([pattern, rule])
  }
  return _termPatterns
}

// ── 剥离引号/代码块内容后再扫描 ──
function stripQuoted(text: string): string {
  return text
    .replace(/```[\s\S]*?```/g, "")
    .replace(/`[^`]+`/g, "")
    .replace(/"[^"]*"/g, "")
    .replace(/'[^']*'/g, "")
    .replace(/「[^」]*」/g, "")
    .replace(/『[^』]*』/g, "")
    .replace(/"[^"]*"/g, "")
}

function scanTerms(content: string, contextChars = 30): TermViolation[] {
  const scanContent = stripQuoted(content)
  const patterns = getTermPatterns()
  const violations: TermViolation[] = []
  const lines = scanContent.split("\n")

  for (let lineIdx = 0; lineIdx < lines.length; lineIdx++) {
    const line = lines[lineIdx]
    for (const [pattern, rule] of patterns) {
      pattern.lastIndex = 0
      let match: RegExpExecArray | null
      while ((match = pattern.exec(line)) !== null) {
        const matchedWord = match[0]
        const start = Math.max(0, match.index - contextChars)
        const end = Math.min(line.length, match.index + matchedWord.length + contextChars)
        violations.push({
          alias: rule.key,
          canonical: rule.canonical,
          line: lineIdx + 1,
          context: line.slice(start, end).trim().slice(0, 120),
          matchWord: matchedWord,
        })
      }
    }
  }
  return violations
}

function scanSensory(content: string): SensoryCoverage {
  const result: SensoryCoverage = { visual: 0, auditory: 0, tactile: 0, olfactory: 0 }
  for (const [channel, pattern] of SENSORY_PATTERNS) {
    const matches = content.match(pattern)
    result[channel] = matches ? matches.length : 0
  }
  return result
}

// ── Composable ──
export function useRealtimeRules(text: Ref<string>, debounceMs = 2000) {
  const violations = ref<TermViolation[]>([])
  const sensory = ref<SensoryCoverage>({ visual: 0, auditory: 0, tactile: 0, olfactory: 0 })
  const totalViolations = ref(0)

  let timer: ReturnType<typeof setTimeout> | null = null

  function run() {
    const content = text.value
    if (!content) {
      violations.value = []
      sensory.value = { visual: 0, auditory: 0, tactile: 0, olfactory: 0 }
      totalViolations.value = 0
      return
    }
    violations.value = scanTerms(content)
    sensory.value = scanSensory(content)
    totalViolations.value = violations.value.length
  }

  watch(text, () => {
    if (timer) clearTimeout(timer)
    timer = setTimeout(run, debounceMs)
  }, { immediate: true })

  return { violations, sensory, totalViolations }
}
