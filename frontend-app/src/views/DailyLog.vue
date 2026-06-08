<script setup lang="ts">
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import { getDailyTasks, getWeeklySummary } from '@/api/reviews'
import { reviewWrongQuestion, batchCreateWrongQuestions } from '@/api/wrongQuestions'
import type { WrongQuestion, WrongQuestionForm } from '@/api/wrongQuestions'
import { upsertDailyLog } from '@/api/dailyLogs'
import { getKnowledgePointProgress } from '@/api/knowledgePoints'
import type { ProgressData } from '@/api/knowledgePoints'
import { useToast } from '@/composables/useToast'
import ScoreProgress from '@/components/ScoreProgress.vue'
import TiptapEditor from '@/components/tiptap/TiptapEditor.vue'
import { parseEditorContent } from '@/components/tiptap/parseEditorContent'
import CelebrationModal from '@/components/CelebrationModal.vue'
import confetti from 'canvas-confetti'
import jsPDF from 'jspdf'
import html2canvas from 'html2canvas'

const { show } = useToast()

function todayStr(): string {
  const d = new Date()
  return d.toISOString().split('T')[0]
}

// ---- 复习阶段 ----
const dueQuestions = ref<WrongQuestion[]>([])
const loading = ref(false)
const processedIds = ref<Set<number>>(new Set())
const reviewingId = ref<number | null>(null)
const progress = ref<ProgressData | null>(null)

const showLogCard = computed(() => {
  return dueQuestions.value.length === 0 || processedIds.value.size >= dueQuestions.value.length
})

const pendingQuestions = computed(() => {
  return dueQuestions.value.filter(q => !processedIds.value.has(q.id))
})

const showCelebration = ref(false)

// 检测复习全部完成 → 触发庆祝
watch(showLogCard, (val) => {
  if (val && dueQuestions.value.length > 0 && !showCelebration.value) {
    showCelebration.value = true
  }
})

function dismissCelebration() {
  showCelebration.value = false
}

function burstConfetti(target?: Event) {
  if (target) {
    const el = (target as MouseEvent).currentTarget as HTMLElement
    if (!el) return
    const rect = el.getBoundingClientRect()
    confetti({
      particleCount: 60,
      spread: 80,
      origin: {
        x: (rect.left + rect.width / 2) / window.innerWidth,
        y: (rect.top + rect.height / 2) / window.innerHeight,
      },
    })
  } else {
    confetti({ particleCount: 80, spread: 100, origin: { x: 0.5, y: 0.5 } })
  }
}

async function loadData() {
  loading.value = true
  try {
    const [tasksRes, progressRes] = await Promise.all([
      getDailyTasks(),
      getKnowledgePointProgress(),
    ])
    dueQuestions.value = tasksRes.data?.due_questions || []
    progress.value = progressRes.data
    processedIds.value = new Set()
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    loading.value = false
  }
}

async function doReview(id: number, feedback: 'mastered' | 'hesitated' | 'failed') {
  reviewingId.value = id
  try {
    await reviewWrongQuestion(id, feedback)
    // 加入已处理集合 → computed 过滤 → 错题从列表消失
    processedIds.value = new Set([...processedIds.value, id])
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    reviewingId.value = null
  }
}

// ---- 打卡阶段 ----
const form = ref({
  focus_level: 3,
  fatigue_level: 3,
  daily_note: '',
})
const saving = ref(false)

async function saveLog(event: Event) {
  saving.value = true
  try {
    await upsertDailyLog({
      date: todayStr(),
      focus_level: form.value.focus_level,
      fatigue_level: form.value.fatigue_level,
      daily_note: form.value.daily_note,
      reviewed_count: processedIds.value.size,
      added_errors_count: 0,
    })
    burstConfetti(event)
    show('打卡成功 🎉', 'success')
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    saving.value = false
  }
}

// ---- 富文本错题录入 ----
const editorRef = ref<InstanceType<typeof TiptapEditor> | null>(null)

async function saveRichWrongQuestions(event: Event) {
  if (!editorRef.value) return
  const json = editorRef.value.getJSON()
  if (!json?.content?.length) {
    show('请在编辑器中输入错题内容', 'warning')
    return
  }
  const questions = parseEditorContent(json)
  if (!questions.length) {
    show('未识别到有效的错题条目，请确保使用 +书名 标记标题，并在缩进行中录入错题', 'warning')
    return
  }
  try {
    const res = await batchCreateWrongQuestions(questions)
    editorRef.value.clearContent()
    editorRef.value.focus()
    burstConfetti(event)
    show(`成功创建 ${res.data?.created ?? 0} 条错题 🎉`, 'success')
  } catch (e: any) {
    show(e.message || '保存错题失败', 'error')
  }
}

async function downloadPdf() {
  try {
    const [tasksRes, progressRes, weeklyRes] = await Promise.all([
      getDailyTasks(),
      getKnowledgePointProgress(),
      getWeeklySummary(),
    ])

    const tasks = tasksRes.data!
    const progress = progressRes.data!
    const weeklyReviewed = weeklyRes.data!.summary.metrics.reviewed_count
    const todayReviewed = processedIds.value.size
    const pendingCount = tasks.due_questions.length - todayReviewed
    const dateStr = todayStr()

    // ---- 构建 HTML 内容（走浏览器渲染，不乱码） ----
    const scoreTarget = progress.score_progress?.total_target || 0
    const scoreEarned = progress.score_progress?.total_earned || 0
    const scorePct = scoreTarget > 0 ? (scoreEarned / scoreTarget * 100) : 0

    const footerScore = scoreTarget > 0
      ? `🎯 ${scoreEarned.toFixed(2)} / ${scoreTarget.toFixed(2)} 分（${scorePct.toFixed(2)}%）`
      : ''

    // 表格1：复习清单
    let table1Rows = ''
    if (tasks.due_questions.length) {
      tasks.due_questions.forEach((q, i) => {
        const bg = i % 2 === 0 ? '#ffffff' : '#f5f5f9'
        table1Rows += `<tr style="background:${bg}">
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px">${q.book_name || '-'}</td>
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px;text-align:center">${q.page_number}</td>
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px">${q.question_no}</td>
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px">${(q.kp_names || []).join('、') || '-'}</td>
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px">${(q.et_names || []).join('、') || '-'}</td>
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px;text-align:center">EF=${q.ef.toFixed(1)} I=${q.interval}</td>
        </tr>`
      })
    } else {
      table1Rows = '<tr><td colspan="6" style="padding:20px;text-align:center;color:#999;font-size:14px">🎉 今日无待复习错题，继续保持！</td></tr>'
    }

    // 表格2：待攻克知识点
    let table2Rows = ''
    if (tasks.today_knowledge_points.length) {
      tasks.today_knowledge_points.forEach((kp, i) => {
        const bg = i % 2 === 0 ? '#ffffff' : '#f5f5f9'
        table2Rows += `<tr style="background:${bg}">
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px">${kp.subject_name || '-'}</td>
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px">${kp.module_name || '-'}</td>
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px">${kp.name}</td>
          <td style="padding:6px 8px;border:1px solid #ddd;font-size:12px;text-align:center">${kp.weight}</td>
        </tr>`
      })
    } else {
      table2Rows = '<tr><td colspan="4" style="padding:20px;text-align:center;color:#999;font-size:14px">🎉 所有知识点已完成！</td></tr>'
    }

    const html = `<div style="width:740px;padding:24px 30px 20px;font-family:'Microsoft YaHei','PingFang SC','Noto Sans SC',sans-serif;color:#333;background:#fff;line-height:1.5">
      <h1 style="text-align:center;font-size:20px;margin:0 0 1px;font-weight:700">SM-2 学习平台 — 今日复习清单</h1>
      <p style="text-align:center;font-size:12px;color:#888;margin:0 0 12px">日期：${dateStr}</p>

      <h3 style="font-size:14px;font-weight:600;margin:0 0 4px">【今日复习清单】</h3>
      <table style="width:100%;border-collapse:collapse;margin-bottom:14px">
        <thead>
          <tr style="background:#6366f1;color:#fff">
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:left;font-weight:600">书名</th>
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:center;font-weight:600;width:44px">页码</th>
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:left;font-weight:600">题号</th>
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:left;font-weight:600">知识点</th>
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:left;font-weight:600">错误类型</th>
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:center;font-weight:600;width:64px">SM-2</th>
          </tr>
        </thead>
        <tbody>${table1Rows}</tbody>
      </table>

      <h3 style="font-size:14px;font-weight:600;margin:0 0 4px">【待攻克知识点】</h3>
      <table style="width:100%;border-collapse:collapse;margin-bottom:14px">
        <thead>
          <tr style="background:#6366f1;color:#fff">
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:left;font-weight:600">科目</th>
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:left;font-weight:600">模块</th>
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:left;font-weight:600">名称</th>
            <th style="padding:6px 8px;border:1px solid #6366f1;font-size:11px;text-align:center;font-weight:600;width:48px">权重</th>
          </tr>
        </thead>
        <tbody>${table2Rows}</tbody>
      </table>

      <div style="border-top:1px solid #e5e7eb;padding:8px 0 0;display:flex;justify-content:space-between;align-items:center;font-size:12px">
        ${footerScore ? `<span style="color:#92400e;font-weight:600">${footerScore}</span>` : '<span></span>'}
        <span style="color:#16a34a;font-weight:700">✅ 完成今日复习，进度 +${pendingCount}</span>
      </div>
    </div>`

    // ---- 渲染 HTML → Canvas → PDF ----
    const container = document.createElement('div')
    container.innerHTML = html
    container.style.position = 'absolute'
    container.style.left = '-9999px'
    container.style.top = '0'
    document.body.appendChild(container)

    const canvas = await html2canvas(container, {
      scale: 2,
      useCORS: true,
      logging: false,
    })
    document.body.removeChild(container)

    const imgData = canvas.toDataURL('image/png')
    const doc = new jsPDF('p', 'mm', 'a4')
    const pageWidth = doc.internal.pageSize.getWidth()
    const pageHeight = doc.internal.pageSize.getHeight()
    const imgWidth = pageWidth
    const imgHeight = (canvas.height * imgWidth) / canvas.width

    let heightLeft = imgHeight
    let position = 0

    doc.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight)
    heightLeft -= pageHeight

    while (heightLeft > 0) {
      position -= pageHeight
      doc.addPage()
      doc.addImage(imgData, 'PNG', 0, position, imgWidth, imgHeight)
      heightLeft -= pageHeight
    }

    doc.save(`今日复习清单_${dateStr}.pdf`)
    show('PDF 已生成', 'success')
  } catch (e: any) {
    show(e.message || '生成 PDF 失败', 'error')
  }
}

onMounted(loadData)
</script>

<template>
  <div class="daily-flat">
    <div class="flat-header">
      <h2 class="page-title">📝 每日打卡</h2>
      <div style="display: flex; gap: 8px">
        <button class="btn" @click="downloadPdf">📥 下载今日任务</button>
        <button class="btn" @click="loadData">🔄 刷新</button>
      </div>
    </div>

    <!-- 加载中 -->
    <div v-if="loading" class="loading">加载中...</div>

    <div v-else>
      <!-- 分数进度分割线 -->
      <ScoreProgress :progress="progress" />

      <!-- Phase 1: 复习清单 -->
      <template v-if="dueQuestions.length && !showLogCard">
      <div class="flat-section">
        <div class="section-title">
          📋 今日复习清单
          <span class="section-subtitle">
            已处理 {{ processedIds.size }} / {{ dueQuestions.length }}
          </span>
        </div>

        <div
          v-for="wq in pendingQuestions"
          :key="wq.id"
          class="review-item"
        >
          <div class="review-info">
            <strong>{{ wq.book_name || '无书名' }}</strong>
            P{{ wq.page_number }} · {{ wq.question_no }}
            <div style="margin-top: 4px">
              <span
                v-for="name in wq.kp_names"
                :key="name"
                class="tag tag-primary"
                >{{ name }}</span
              >
              <span
                v-for="name in wq.et_names"
                :key="name"
                class="tag tag-warning"
                >{{ name }}</span
              >
              <span
                v-for="name in wq.skill_names"
                :key="name"
                class="tag" style="background: #fffbeb; color: #f59e0b; font-size: 11px"
                >{{ name }}</span
              >
            </div>
          </div>
          <div class="review-actions">
            <button
              class="btn btn-sm btn-success"
              :disabled="reviewingId === wq.id"
              @click="doReview(wq.id, 'mastered')"
            >✅ 今日掌握</button>
            <button
              class="btn btn-sm btn-warning"
              :disabled="reviewingId === wq.id"
              @click="doReview(wq.id, 'hesitated')"
            >🤔 今日模糊</button>
            <button
              class="btn btn-sm btn-danger"
              :disabled="reviewingId === wq.id"
              @click="doReview(wq.id, 'failed')"
            >❌ 今日做错</button>
          </div>
        </div>

        <!-- 进度条 -->
        <div class="progress-bar" style="margin-top: 16px">
          <div
            class="progress-fill"
            :style="{ width: (processedIds.size / dueQuestions.length * 100) + '%' }"
          ></div>
        </div>
      </div>
    </template>

    <!-- Phase 2: 错题录入 + 打卡 -->
    <CelebrationModal v-else-if="showCelebration" @dismiss="dismissCelebration" />
    <template v-else>
      <div class="editor-section">
        <div class="section-title" style="font-size: 17px;">📝 录入错题</div>
        <TiptapEditor ref="editorRef" />
        <div style="display: flex; gap: 8px; margin-top: 10px; justify-content: flex-end;">
          <button class="btn btn-primary" style="padding: 10px 24px; font-size: 15px;" @click="saveRichWrongQuestions($event)">
            💾 保存错题
          </button>
        </div>
      </div>

      <!-- 打卡区 -->
      <div class="flat-section">
        <div class="section-title">📝 今日打卡</div>

        <div class="form-row">
          <div class="form-group">
            <label>专注度：{{ form.focus_level }}</label>
            <div class="rating-select">
              <button
                v-for="i in 5"
                :key="i"
                :class="['rating-btn', { active: form.focus_level === i }]"
                @click="form.focus_level = i"
              >
                {{ i }}
              </button>
            </div>
          </div>
          <div class="form-group">
            <label>疲劳度：{{ form.fatigue_level }}</label>
            <div class="rating-select">
              <button
                v-for="i in 5"
                :key="i"
                :class="['rating-btn', { active: form.fatigue_level === i }]"
                @click="form.fatigue_level = i"
              >
                {{ i }}
              </button>
            </div>
          </div>
        </div>

        <div class="form-group">
          <label>感想</label>
          <textarea
            v-model="form.daily_note"
            class="form-control"
            placeholder="记录今天的学习感想..."
            rows="4"
          ></textarea>
        </div>

        <div style="display: flex; gap: 8px; margin-top: 12px; justify-content: flex-end;">
          <button
            class="btn btn-primary"
            :disabled="saving"
            @click="saveLog($event)"
          >
            {{ saving ? '保存中...' : '提交打卡' }}
          </button>
        </div>
      </div>
    </template>
    </div>
  </div>
</template>

<style scoped>
/* ===== 扁平化布局 ===== */
.daily-flat {
  background: #fff;
  border: 1px solid var(--border);
}

.flat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 20px 24px;
  border-bottom: 1px solid var(--border);
}

.flat-section {
  padding: 20px 24px;
  border-bottom: 1px solid var(--border);
}

.flat-section:last-child {
  border-bottom: none;
}

.editor-section {
  padding: 12px 24px 16px;
  border-bottom: 1px solid var(--border);
}

.section-title {
  font-size: 15px;
  font-weight: 600;
  margin-bottom: 12px;
  color: var(--text);
}

.section-subtitle {
  font-size: 13px;
  font-weight: 400;
  color: var(--text-secondary);
  margin-left: 8px;
}

/* ===== 复习条目 ===== */
.review-item {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding: 12px 0;
  border-bottom: 1px solid var(--border);
}
.review-item:last-child {
  border-bottom: none;
}
.review-info {
  flex: 1;
  min-width: 0;
}
.review-actions {
  display: flex;
  align-items: center;
  flex-shrink: 0;
  gap: 4px;
  margin-left: 12px;
}
</style>
