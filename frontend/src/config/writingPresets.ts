export interface WritingPreset {
  id: string
  label: string
  prompt: string
}

export const WRITING_PRESETS: WritingPreset[] = [
  {
    id: 'continue',
    label: '继续写下一段',
    prompt: '请继续写下一段，保持与前文一致的风格和语气。',
  },
  {
    id: 'check-fs',
    label: '检查伏笔',
    prompt: '请检查当前章节中是否有未回收或冲突的伏笔。',
  },
  {
    id: 'polish',
    label: '润色文笔',
    prompt: '请润色以下段落的文笔，使表达更流畅优美，但保留原意。',
  },
  {
    id: 'expand',
    label: '扩写场景',
    prompt: '请扩写当前场景，增加细节描写和氛围渲染。',
  },
  {
    id: 'dialogue',
    label: '生成对话',
    prompt: '请为以下场景生成自然的人物对话，体现角色性格。',
  },
]
