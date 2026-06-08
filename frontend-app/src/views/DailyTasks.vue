<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getDailyTasks } from '@/api/reviews'
import { reviewWrongQuestion } from '@/api/wrongQuestions'
import type { DailyTasksData } from '@/api/reviews'
import { useToast } from '@/composables/useToast'

const { show } = useToast()

const tasks = ref<DailyTasksData | null>(null)
const loading = ref(false)
const reviewingId = ref<number | null>(null)

async function loadData() {
  loading.value = true
  try {
    const res = await getDailyTasks()
    tasks.value = res.data
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    loading.value = false
  }
}

async function doReview(
  id: number,
  feedback: 'mastered' | 'hesitated' | 'failed',
) {
  reviewingId.value = id
  try {
    await reviewWrongQuestion(id, feedback)
    show('复习反馈已记录', 'success')
    await loadData()
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    reviewingId.value = null
  }
}

onMounted(loadData)
</script>

<template>
  <div>
    <div class="page-header">
      <h2 class="page-title">📋 今日作战清单</h2>
      <button class="btn" @click="loadData">🔄 刷新</button>
    </div>

    <div v-if="loading" class="loading">加载中...</div>
    <template v-else-if="tasks">
      <!-- 统计卡片 -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-value">{{ tasks.due_review_count }}</div>
          <div class="stat-label">待复习错题</div>
        </div>
        <div class="stat-card">
          <div class="stat-value" style="color: var(--warning)">
            {{ tasks.hot_kps.length }}
          </div>
          <div class="stat-label">高频盲区</div>
        </div>
        <div class="stat-card">
          <div class="stat-value" style="color: var(--success)">
            {{ tasks.today_knowledge_points.length }}
          </div>
          <div class="stat-label">今日建议攻克</div>
        </div>
      </div>

      <!-- 高频盲区 -->
      <div v-if="tasks.hot_kps.length" class="card">
        <div class="card-title">🔥 高频盲区</div>
        <div>
          <span
            v-for="kp in tasks.hot_kps"
            :key="kp.name"
            class="tag tag-danger"
            style="margin: 4px; font-size: 13px"
          >
            {{ kp.name }}（{{ kp.count }}题）
          </span>
        </div>
      </div>

      <!-- 待复习错题 -->
      <div class="card">
        <div class="card-title">📌 待复习错题</div>
        <div
          v-if="!tasks.due_questions.length"
          class="empty-state"
          style="padding: 24px"
        >
          <div class="empty-icon" style="font-size: 48px">🎉</div>
          <div>今日无待复习错题，继续保持！</div>
        </div>
        <div v-else>
          <div
            v-for="wq in tasks.due_questions"
            :key="wq.id"
            class="review-item"
          >
            <div class="review-info">
              <strong>{{ wq.book_name }}</strong> P{{ wq.page_number }} ·
              {{ wq.question_no }}
              <div style="margin-top: 4px">
                <span
                  v-for="name in wq.kp_names"
                  :key="name"
                  class="tag tag-primary"
                  >{{ name }}</span
                >
                <span
                  v-if="!wq.kp_names.length"
                  style="color: var(--text-muted); font-size: 12px"
                  >未关联知识点</span
                >
              </div>
              <div style="margin-top: 2px">
                <span
                  v-for="name in wq.et_names"
                  :key="name"
                  class="tag tag-warning"
                  >{{ name }}</span
                >
                <span
                  v-if="!wq.et_names.length"
                  style="color: var(--text-muted); font-size: 12px"
                  >未关联错误类型</span
                >
              </div>
            </div>
            <div class="review-actions">
              <span
                style="
                  font-size: 12px;
                  color: var(--text-secondary);
                  margin-right: 8px;
                "
              >
                EF={{ wq.ef.toFixed(2) }}
              </span>
              <button
                class="btn btn-sm btn-success"
                :disabled="reviewingId === wq.id"
                @click="doReview(wq.id, 'mastered')"
              >
                掌握
              </button>
              <button
                class="btn btn-sm btn-warning"
                :disabled="reviewingId === wq.id"
                @click="doReview(wq.id, 'hesitated')"
              >
                犹豫
              </button>
              <button
                class="btn btn-sm btn-danger"
                :disabled="reviewingId === wq.id"
                @click="doReview(wq.id, 'failed')"
              >
                失败
              </button>
            </div>
          </div>
        </div>
      </div>

      <!-- 今日建议攻克知识点 -->
      <div class="card">
        <div class="card-title">🎯 建议今日攻克的知识点</div>
        <div
          v-if="!tasks.today_knowledge_points.length"
          class="empty-state"
          style="padding: 24px"
        >
          🎉 所有知识点已完成！
        </div>
        <table v-else class="data-table">
          <thead>
            <tr>
              <th>科目</th>
              <th>模块</th>
              <th>名称</th>
              <th>权重</th>
            </tr>
          </thead>
          <tbody>
            <tr
              v-for="kp in tasks.today_knowledge_points"
              :key="kp.id"
            >
              <td>{{ kp.subject_name || '-' }}</td>
              <td>{{ kp.module_name || '-' }}</td>
              <td>{{ kp.name }}</td>
              <td>{{ kp.weight }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>
  </div>
</template>

<style scoped>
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
}
</style>
