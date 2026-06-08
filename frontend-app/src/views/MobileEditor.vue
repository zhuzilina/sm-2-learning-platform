<script setup lang="ts">
import { ref } from 'vue'
import { batchCreateWrongQuestions } from '@/api/wrongQuestions'
import { useToast } from '@/composables/useToast'
import TiptapEditor from '@/components/tiptap/TiptapEditor.vue'
import { parseEditorContent } from '@/components/tiptap/parseEditorContent'
import confetti from 'canvas-confetti'

const { show } = useToast()
const editorRef = ref<InstanceType<typeof TiptapEditor> | null>(null)
const saving = ref(false)

const quickBtns = [
  { symbol: '@', label: '知识点', color: '#6366f1' },
  { symbol: '#', label: '技巧', color: '#f59e0b' },
  { symbol: '*', label: '错误类型', color: '#ef4444' },
  { symbol: '+', label: '书名', color: '#3b82f6' },
]

function insert(symbol: string) {
  editorRef.value?.focus()
  editorRef.value?.insertText(symbol)
}

async function saveQuestions(event: Event) {
  if (!editorRef.value) return
  const json = editorRef.value.getJSON()
  if (!json?.content?.length) {
    show('请在编辑器中输入错题内容', 'warning')
    return
  }
  const questions = parseEditorContent(json)
  if (!questions.length) {
    show('未识别到有效的错题条目', 'warning')
    return
  }
  saving.value = true
  try {
    const res = await batchCreateWrongQuestions(questions)
    editorRef.value.clearContent()
    editorRef.value.focus()
    const el = (event as MouseEvent).currentTarget as HTMLElement
    if (el) {
      const rect = el.getBoundingClientRect()
      confetti({
        particleCount: 60, spread: 80,
        origin: {
          x: (rect.left + rect.width / 2) / window.innerWidth,
          y: (rect.top + rect.height / 2) / window.innerHeight,
        },
      })
    }
    show(`成功创建 ${res.data?.created ?? 0} 条错题 🎉`, 'success')
  } catch (e: any) {
    show(e.message || '保存错题失败', 'error')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="me-page">
    <!-- 快捷输入栏 -->
    <div class="me-toolbar">
      <button
        v-for="btn in quickBtns"
        :key="btn.symbol"
        class="me-quick-btn"
        :style="{ color: btn.color, borderColor: btn.color }"
        @click="insert(btn.symbol)"
      >
        {{ btn.symbol }}
        <span class="me-quick-label">{{ btn.label }}</span>
      </button>
    </div>

    <!-- 编辑器 -->
    <TiptapEditor ref="editorRef" flat />

    <!-- 保存按钮 -->
    <div class="me-footer">
      <button
        class="me-save-btn"
        :disabled="saving"
        @click="saveQuestions($event)"
      >
        {{ saving ? '保存中...' : '💾 保存错题' }}
      </button>
    </div>
  </div>
</template>

<style scoped>
.me-page {
  padding: 0;
}

/* ── 快捷输入栏 ── */
.me-toolbar {
  display: flex;
  gap: 6px;
  padding: 10px 12px;
  border-bottom: 1px solid #e5e7eb;
  background: #fff;
}

.me-quick-btn {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 6px 12px;
  border: 1px solid;
  border-radius: 0;
  background: #fff;
  font-size: 15px;
  font-weight: 700;
  cursor: pointer;
  transition: background 0.15s;
}

.me-quick-btn:active {
  background: #f3f4f6;
}

.me-quick-label {
  font-size: 11px;
  font-weight: 400;
}

/* ── 保存按钮 ── */
.me-footer {
  padding: 10px 12px;
}

.me-save-btn {
  width: 100%;
  padding: 14px;
  border: none;
  border-radius: 0;
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
  color: #fff;
  font-size: 16px;
  font-weight: 700;
  cursor: pointer;
  transition: opacity 0.2s;
}

.me-save-btn:disabled {
  opacity: 0.6;
}

.me-save-btn:not(:disabled):active {
  opacity: 0.8;
}
</style>
