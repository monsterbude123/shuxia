import re

path = r"\frontend\src\views\writing\ChapterWrite.vue"
with open(path, "r", encoding="utf-8") as f:
    content = f.read()

# Find and replace the entire right panel section
# From "<!-- RIGHT: Context + Writing Controls -->" to the matching closing tags before `</n-split>`

old_right_start = "<!-- RIGHT: Context + Writing Controls -->"
old_right_end = "            </div>\n          </template>\n        </n-split>\n      </template>\n    </n-split>\n  </div>\n</template>"

start_pos = content.find(old_right_start)
end_pos = content.find(old_right_end)

if start_pos < 0 or end_pos < 0:
    print("ERROR: Right panel markers not found")
    # Try alternate end
    end_pos = content.rfind("</template>\n\n<script")
    if end_pos < 0:
        print("FATAL: Cannot find end of template")
        exit(1)

print(f"Right panel: {start_pos} -> {end_pos}")

new_right_panel = """          <!-- RIGHT: Review + Context -->
          <template #2>
            <div class="right-panel">
              <div class="context-head">
                <n-text depth="2" style="font-size:13px;font-weight:500">写作辅助</n-text>
              </div>
              <n-tabs type="segment" animated class="context-tabs" size="small" default-value="write">
                <!-- Write Tab -->
                <n-tab-pane name="write" tab="写作">
                  <div class="context-pane">
                    <n-space vertical :size="12">
                      <n-grid cols="2" x-gap="8">
                        <n-gi>
                          <n-form-item label="章号" label-placement="top">
                            <n-input-number v-model:value="form.chapterNumber" :min="1" :max="9999" style="width:100%" />
                          </n-form-item>
                        </n-gi>
                        <n-gi>
                          <n-form-item label="标题" label-placement="top">
                            <n-input v-model:value="form.chapterTitle" placeholder="可选" />
                          </n-form-item>
                        </n-gi>
                      </n-grid>
                      <n-form-item label="出场角色" label-placement="top">
                        <n-dynamic-tags v-model:value="form.charactersInScene" />
                      </n-form-item>
                      <n-form-item label="场景描述" label-placement="top">
                        <n-input v-model:value="form.sceneDescription" type="textarea" placeholder="描述本章场景、关键事件..." :rows="2" />
                      </n-form-item>
                      <n-divider style="margin:4px 0" />
                      <n-button type="primary" block @click="triggerWrite" :loading="writing" :disabled="!form.chapterNumber" size="medium">
                        <template #icon><n-icon :size="14"><SparklesIcon /></n-icon></template>
                        触发 AI 写作
                      </n-button>
                      <n-text depth="3" style="font-size:11px;line-height:1.5">AI 将基于已设计的大纲、伏笔和角色关系自动生成章节内容。</n-text>
                    </n-space>
                  </div>
                </n-tab-pane>

                <!-- Review Tab -->
                <n-tab-pane name="review" tab="审定">
                  <div class="context-pane">
                    <div v-if="!activeChapter" class="context-empty">
                      <n-text depth="3" style="font-size:12px">选择章节查看审定结果</n-text>
                    </div>
                    <div v-else-if="!currentReviews.length" class="context-empty">
                      <n-text depth="3" style="font-size:12px">暂无审查记录</n-text>
                      <n-text depth="3" style="font-size:11px;margin-top:4px;display:block">完成章节写作后 AI 将自动审查</n-text>
                    </div>
                    <div v-else>
                      <div v-for="(rv, i) in currentReviews" :key="i" class="review-card">
                        <div class="review-card-head">
                          <n-text strong style="font-size:12px">第 {{ rv.revision_number||(i+1) }} 轮</n-text>
                          <n-tag size="tiny" :bordered="false" :type="rv.passed?'success':'warning'" round>{{ rv.passed?'通过':'需修改' }}</n-tag>
                        </div>
                        <div class="review-card-score">
                          <span class="rcs-label">总分</span>
                          <span class="rcs-value" :style="{ color: rv.overall_score >= 70 ? 'var(--shuxia-success)' : rv.overall_score >= 50 ? 'var(--shuxia-warning)' : 'var(--shuxia-error)' }">{{ rv.overall_score }}</span>
                        </div>
                        <p class="review-card-critique">{{ rv.critique||'无评语' }}</p>
                        <n-space v-if="rv.dimensions" :size="4" :wrap="true" style="margin-top:4px">
                          <n-tag v-for="(score, dim) in rv.dimensions" :key="dim" size="tiny" :bordered="false" :type="score>=70?'success':score>=50?'warning':'error'" round>
                            {{ dim }} {{ score }}
                          </n-tag>
                        </n-space>
                      </div>
                    </div>
                  </div>
                </n-tab-pane>

                <!-- Context Tab (合并宪法+文风+伏笔) -->
                <n-tab-pane name="context" tab="上下文">
                  <div class="context-pane">
                    <div v-if="contextLoading" style="padding:12px"><n-skeleton text :repeat="3" /></div>
                    <div v-else-if="!contextData" class="context-empty">
                      <n-text depth="3" style="font-size:12px">加载中...</n-text>
                    </div>
                    <div v-else>
                      <!-- 宪法 -->
                      <div v-if="contextData.taboos?.length" class="ctx-section">
                        <n-text depth="3" style="font-size:11px;font-weight:500;margin-bottom:4px;display:block">宪法禁忌</n-text>
                        <n-space :size="4" :wrap="true">
                          <n-tag v-for="t in contextData.taboos" :key="t" size="tiny" type="error" :bordered="false">{{ t }}</n-tag>
                        </n-space>
                      </div>

                      <!-- 文风 -->
                      <div v-if="Object.keys(contextData.style_convention||{}).length" class="ctx-section">
                        <n-text depth="3" style="font-size:11px;font-weight:500;margin-bottom:4px;display:block">文风约定</n-text>
                        <div v-for="(v, k) in contextData.style_convention" :key="k" class="style-row">
                          <n-text depth="3" style="font-size:10px">{{ k }}</n-text>
                          <n-text class="style-v">{{ v }}</n-text>
                        </div>
                      </div>

                      <!-- 伏笔 -->
                      <div v-if="contextData?.foreshadows?.length" class="ctx-section">
                        <n-text depth="3" style="font-size:11px;font-weight:500;margin-bottom:4px;display:block">伏笔 ({{ contextData.foreshadows.length }})</n-text>
                        <n-card v-for="(fs, i) in contextData.foreshadows" :key="i" size="small" class="fs-card">
                          <n-text depth="2" style="font-size:12px;line-height:1.5">{{ fs }}</n-text>
                        </n-card>
                      </div>

                      <n-text v-if="!contextData.taboos?.length && !Object.keys(contextData.style_convention||{}).length && !contextData?.foreshadows?.length" depth="3" style="font-size:12px">暂无上下文数据</n-text>
                    </div>
                  </div>
                </n-tab-pane>

                <!-- Characters Tab -->
                <n-tab-pane name="characters" tab="角色">
                  <div class="context-pane">
                    <div v-if="castLoading" style="padding:12px"><n-skeleton text :repeat="4" /></div>
                    <div v-else-if="!castRelations.length" class="context-empty">
                      <n-text depth="3" style="font-size:12px">暂无角色数据</n-text>
                    </div>
                    <div v-else>
                      <div v-for="ch in castRelations" :key="ch.id" class="cast-mini">
                        <div class="cast-mini-head">
                          <span class="cast-mini-name">{{ ch.character_name }}</span>
                          <n-tag size="tiny" :bordered="false" type="info">{{ safeParseRels(ch).length }} 关系</n-tag>
                        </div>
                        <div v-if="safeParseRels(ch).length" class="cast-mini-rels">
                          <span v-for="(rel, ri) in safeParseRels(ch)" :key="ri" class="cast-mini-rel">{{ rel.target }} → {{ rel.type }}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </n-tab-pane>
              </n-tabs>
            </div>
          </template>
        </n-split>
      </template>
    </n-split>
  </div>
</template>"""

content = content[:start_pos] + new_right_panel + content[end_pos:]

# Now also remove the old review collapse from the editor area (we moved it to the right panel)
# But keep it as a fallback for quick glance
# Actually let's keep both - the collapse in editor for quick overview, and detailed in right panel

# Add missing CSS for new review cards
old_css_end = """.cast-mini-rel { font-size: 10px; color: var(--shuxia-text-muted); }
</style>"""
new_css = """.cast-mini-rel { font-size: 10px; color: var(--shuxia-text-muted); }

/* Review cards in right panel */
.review-card {
  padding: 10px 12px; background: var(--shuxia-bg-surface);
  border: 1px solid var(--shuxia-border); border-radius: var(--shuxia-radius-md);
  margin-bottom: 8px;
}
.review-card-head {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 4px;
}
.review-card-score {
  display: flex; align-items: center; gap: 6px; margin-bottom: 4px;
}
.rcs-label { font-size: 10px; color: var(--shuxia-text-muted); }
.rcs-value { font-size: 18px; font-weight: 700; font-family: var(--shuxia-font-mono); }
.review-card-critique {
  font-size: 11px; margin: 4px 0; white-space: pre-wrap;
  line-height: 1.6; color: var(--shuxia-text-secondary);
}

/* Context sections */
.ctx-section { margin-bottom: 14px; }
.ctx-section:last-child { margin-bottom: 0; }
</style>"""
content = content.replace(old_css_end, new_css)

with open(path, "w", encoding="utf-8") as f:
    f.write(content)
print("Right panel redesigned")
