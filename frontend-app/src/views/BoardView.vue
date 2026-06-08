<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { getDailyTasks } from '@/api/reviews'
import { reviewWrongQuestion } from '@/api/wrongQuestions'
import type { WrongQuestion } from '@/api/wrongQuestions'
import { useToast } from '@/composables/useToast'
import CelebrationModal from '@/components/CelebrationModal.vue'
import confetti from 'canvas-confetti'

const { show } = useToast()

const questions = ref<WrongQuestion[]>([])
const loading = ref(false)
const reviewingId = ref<number | null>(null)
const done = ref(false)

// 滑动状态：记录每个 item 当前的 translateX
const swipeOffsets = ref<Record<number, number>>({})
const SWIPE_THRESHOLD = 60 // 滑动多少 px 后展开按钮
const swipeStartX = ref(0)
const activeSwipeId = ref<number | null>(null)

// 处理记录 ✓/✗ 的 ID 集合
const processedIds = ref<Set<number>>(new Set())
const allDone = computed(() => {
  return questions.value.length > 0 && processedIds.value.size >= questions.value.length
})

async function loadData() {
  loading.value = true
  done.value = false
  processedIds.value = new Set()
  swipeOffsets.value = {}
  try {
    const res = await getDailyTasks()
    questions.value = res.data?.due_questions || []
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
    processedIds.value = new Set([...processedIds.value, id])
    // 如果是最后一个，触发庆祝
    if (processedIds.value.size >= questions.value.length) {
      setTimeout(() => {
        done.value = true
        confetti({
          particleCount: 200,
          spread: 120,
          origin: { x: 0.5, y: 0.3 },
        })
      }, 300)
    }
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    reviewingId.value = null
  }
}

// ── 滑动处理 ──
function onTouchStart(e: TouchEvent, qId: number) {
  activeSwipeId.value = qId
  swipeStartX.value = e.touches[0].clientX
}

function onTouchMove(e: TouchEvent, qId: number) {
  if (activeSwipeId.value !== qId) return
  const dx = swipeStartX.value - e.touches[0].clientX
  // 只允许右滑（content 左移），最大 240px
  if (dx > 0) {
    swipeOffsets.value[qId] = Math.min(dx, 240)
  } else {
    swipeOffsets.value[qId] = 0
  }
}

function onTouchEnd(qId: number) {
  activeSwipeId.value = null
  const offset = swipeOffsets.value[qId] || 0
  if (offset >= SWIPE_THRESHOLD) {
    // 保持展开
    swipeOffsets.value[qId] = 240
  } else {
    // 回弹
    swipeOffsets.value[qId] = 0
  }
}

function resetSwipe(qId: number) {
  swipeOffsets.value[qId] = 0
}

onMounted(loadData)
</script>

<template>
  <div class="board-page">
    <div class="board-header">
      <h2 class="board-title">📋 今日复习看板</h2>
      <button class="btn" @click="loadData">🔄</button>
    </div>

    <div v-if="loading" class="loading">加载中...</div>

    <!-- 庆祝：全部完成后永久停留在奖杯页 -->
    <div v-else-if="done" class="trophy-final">
      <CelebrationModal />
    </div>

    <template v-else>
      <!-- 进度指示 -->
      <div class="progress-strip" v-if="questions.length">
        <div
          class="progress-fill"
          :style="{ width: (processedIds.size / questions.length * 100) + '%' }"
        ></div>
        <span class="progress-label">{{ processedIds.size }}/{{ questions.length }}</span>
      </div>

      <!-- 空状态 -->
      <div v-if="!questions.length" class="empty-state">
        <div class="empty-icon">🎉</div>
        <div>今日无待复习错题</div>
      </div>

      <!-- 错题列表 -->
      <div class="question-list">
        <div
          v-for="q in questions"
          :key="q.id"
          class="swipe-wrap"
          :class="{ done: processedIds.has(q.id) }"
        >
          <div
            class="swipe-content"
            :style="{ transform: `translateX(${-(swipeOffsets[q.id] || 0)}px)` }"
            @touchstart="onTouchStart($event, q.id)"
            @touchmove="onTouchMove($event, q.id)"
            @touchend="onTouchEnd(q.id)"
          >
            <div class="q-card">
              <div class="q-main">
                <strong>{{ q.book_name || '无书名' }}</strong>
                <span class="q-ref">P{{ q.page_number }} · {{ q.question_no }}</span>
              </div>
              <div class="q-tags">
                <span v-for="n in q.kp_names" :key="n" class="tag tag-primary">{{ n }}</span>
                <span v-for="n in q.skill_names" :key="n" class="tag" style="background:#fffbeb;color:#f59e0b">{{ n }}</span>
                <span v-for="n in q.et_names" :key="n" class="tag tag-warning">{{ n }}</span>
              </div>
            </div>
          </div>

          <!-- 右滑露出的操作按钮 -->
          <div class="swipe-actions">
            <button
              class="action-btn action-mastered"
              :disabled="reviewingId === q.id"
              @click="doReview(q.id, 'mastered'); resetSwipe(q.id)"
            >✅<br /><small>掌握</small></button>
            <button
              class="action-btn action-hesitated"
              :disabled="reviewingId === q.id"
              @click="doReview(q.id, 'hesitated'); resetSwipe(q.id)"
            >🤔<br /><small>模糊</small></button>
            <button
              class="action-btn action-failed"
              :disabled="reviewingId === q.id"
              @click="doReview(q.id, 'failed'); resetSwipe(q.id)"
            >❌<br /><small>做错</small></button>
          </div>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.board-page {
  max-width: 480px;
  margin: 0 auto;
  padding: 0 0 24px;
}

.board-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 16px 12px;
}

.board-title {
  font-size: 20px;
  font-weight: 700;
}

/* ── 进度条 ── */
.progress-strip {
  position: relative;
  height: 4px;
  background: #e5e7eb;
  margin: 0 16px 16px;
  border-radius: 2px;
  overflow: visible;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #6366f1, #8b5cf6);
  border-radius: 2px;
  transition: width 0.3s;
}

.progress-label {
  position: absolute;
  right: 0;
  top: -18px;
  font-size: 12px;
  color: #6366f1;
  font-weight: 600;
}

/* ── 滑动容器 ── */
.swipe-wrap {
  position: relative;
  overflow: hidden;
  margin: 0 16px 8px;
  border-radius: 10px;
  background: #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.06);
  touch-action: pan-y;
}

.swipe-wrap.done {
  opacity: 0.4;
  pointer-events: none;
}

.swipe-content {
  position: relative;
  z-index: 2;
  background: #fff;
  transition: transform 0.2s ease;
  will-change: transform;
}

.swipe-actions {
  position: absolute;
  right: 0;
  top: 0;
  bottom: 0;
  display: flex;
  align-items: stretch;
  z-index: 1;
}

.action-btn {
  border: none;
  padding: 0 14px;
  font-size: 13px;
  font-weight: 600;
  color: #fff;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  transition: opacity 0.15s;
  min-width: 64px;
}

.action-btn:disabled {
  opacity: 0.5;
}

.action-btn small {
  font-size: 11px;
  font-weight: 400;
}

.action-mastered { background: #22c55e; }
.action-hesitated { background: #f59e0b; }
.action-failed { background: #ef4444; }

/* ── 错题卡片 ── */
.q-card {
  padding: 14px 16px;
}

.q-main {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 6px;
  font-size: 15px;
}

.q-ref {
  font-size: 13px;
  color: #6b7280;
}

.q-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
}

/* ── 最终奖杯 ── */
.trophy-final {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 60vh;
}
</style>
