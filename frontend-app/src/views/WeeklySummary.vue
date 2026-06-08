<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getWeeklySummary } from '@/api/reviews'
import type { WeeklySummaryResponse } from '@/api/reviews'
import { useToast } from '@/composables/useToast'

const { show } = useToast()

const data = ref<WeeklySummaryResponse | null>(null)
const loading = ref(false)
const showLlmData = ref(false)

async function loadData() {
  loading.value = true
  try {
    const res = await getWeeklySummary()
    data.value = res.data
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<template>
  <div>
    <div class="page-header">
      <h2 class="page-title">📊 周度学习总结</h2>
      <button class="btn" @click="loadData">🔄 刷新</button>
    </div>

    <div v-if="loading" class="loading">加载中...</div>
    <template v-else-if="data">
      <!-- 周期 & 进度条 -->
      <div class="card">
        <div
          style="
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 12px;
          "
        >
          <div class="card-title" style="margin-bottom: 0">
            📅 {{ data.summary.period.start }} ~ {{ data.summary.period.end }}
          </div>
          <div style="font-size: 14px; font-weight: 600; color: var(--primary)">
            总进度 {{ data.summary.metrics.progress_percentage }}%
          </div>
        </div>
        <div class="progress-bar" style="margin-bottom: 8px">
          <div
            class="progress-fill"
            :style="{
              width: data.summary.metrics.progress_percentage + '%',
            }"
          ></div>
        </div>
      </div>

      <!-- 统计卡片 -->
      <div class="stats-grid">
        <div class="stat-card">
          <div class="stat-value">{{ data.summary.metrics.reviewed_count }}</div>
          <div class="stat-label">本周复习</div>
        </div>
        <div class="stat-card">
          <div class="stat-value" style="color: var(--success)">
            {{ data.summary.metrics.new_knowledge_points }}
          </div>
          <div class="stat-label">新攻克知识点</div>
        </div>
        <div class="stat-card">
          <div class="stat-value" style="color: var(--warning)">
            {{ data.summary.metrics.completed_knowledge_points }}
          </div>
          <div class="stat-label">总完成</div>
        </div>
        <div class="stat-card">
          <div class="stat-value" style="color: var(--text)">
            {{ data.summary.metrics.total_knowledge_points }}
          </div>
          <div class="stat-label">总知识点</div>
        </div>
      </div>

      <!-- 错误书籍排行 -->
      <div class="card">
        <div class="card-title">📚 错误书籍排行</div>
        <div v-if="!data.summary.error_books.length" class="empty-state">
          暂无数据
        </div>
        <div v-else>
          <div
            v-for="(book, i) in data.summary.error_books"
            :key="book.book"
            class="book-rank-item"
          >
            <span class="rank-num">{{ i + 1 }}</span>
            <span class="book-name">{{ book.book }}</span>
            <span class="book-count-badge">{{ book.error_count }} 次</span>
          </div>
        </div>
      </div>

      <!-- 高频知识点 -->
      <div class="card">
        <div class="card-title">🔥 高频知识点（Top 10）</div>
        <div v-if="!data.summary.hot_kps.length" class="empty-state">
          暂无数据
        </div>
        <div v-else>
          <span
            v-for="kp in data.summary.hot_kps"
            :key="kp.name"
            class="tag tag-danger"
            style="margin: 4px; font-size: 13px"
          >
            {{ kp.name }}（{{ kp.count }}）
          </span>
        </div>
      </div>

      <!-- 共现网络 -->
      <div class="card">
        <div class="card-title">🔗 知识点共现网络（Top 10）</div>
        <div
          v-if="!data.summary.top_co_occur.length"
          class="empty-state"
        >
          暂无共现数据（需同一题关联多个知识点）
        </div>
        <div v-else>
          <div
            v-for="pair in data.summary.top_co_occur"
            :key="pair.kp_a + pair.kp_b"
            class="co-occur-item"
          >
            <span class="tag tag-primary">{{ pair.kp_a }}</span>
            <span style="color: var(--text-muted)">⇄</span>
            <span class="tag tag-primary">{{ pair.kp_b }}</span>
            <span class="co-occur-count">{{ pair.count }} 次</span>
          </div>
        </div>
      </div>

      <!-- 每日日志 -->
      <div class="card">
        <div class="card-title">📅 每日学习日志</div>
        <div v-if="!data.summary.daily_logs.length" class="empty-state">
          暂无日志
        </div>
        <table v-else class="data-table">
          <thead>
            <tr>
              <th>日期</th>
              <th>专注</th>
              <th>疲劳</th>
              <th>新增错题</th>
              <th>复习题</th>
              <th>笔记</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="log in data.summary.daily_logs" :key="log.date">
              <td>{{ log.date }}</td>
              <td>{{ log.focus_level }}/5</td>
              <td>{{ log.fatigue_level }}/5</td>
              <td>{{ log.added_errors_count }}</td>
              <td>{{ log.reviewed_count }}</td>
              <td
                style="
                  max-width: 200px;
                  overflow: hidden;
                  text-overflow: ellipsis;
                  white-space: nowrap;
                "
              >
                {{ log.daily_note || '-' }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- LLM 分析数据包 -->
      <div class="card">
      <div
        class="card-title"
        style="
          cursor: pointer;
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 0;
        "
        @click="showLlmData = !showLlmData"
      >
        <span>🤖 LLM 分析数据包</span>
        <span style="font-size: 13px; color: var(--text-secondary)">
          {{ showLlmData ? '收起 ▲' : '展开 ▼' }}
        </span>
      </div>
      <div v-if="showLlmData" style="margin-top: 12px">
        <!-- 指标摘要 -->
        <div class="stats-grid" style="margin-bottom: 12px">
          <div class="stat-card" style="padding: 12px">
            <div class="stat-value" style="font-size: 20px">
              {{ data.llm_prompt_data.metrics.新增错题数 }}
            </div>
            <div class="stat-label">新增错题数</div>
          </div>
          <div class="stat-card" style="padding: 12px">
            <div class="stat-value" style="font-size: 20px">
              {{ data.llm_prompt_data.metrics.复习题数 }}
            </div>
            <div class="stat-label">复习题数</div>
          </div>
          <div class="stat-card" style="padding: 12px">
            <div class="stat-value" style="font-size: 20px">
              {{ data.llm_prompt_data.metrics.攻克知识点 }}
            </div>
            <div class="stat-label">攻克知识点</div>
          </div>
        </div>

        <!-- 原始 JSON -->
        <pre
          style="
            background: #1e293b;
            color: #e2e8f0;
            padding: 16px;
            border-radius: 8px;
            overflow-x: auto;
            font-size: 13px;
            line-height: 1.5;
          "
        >{{ JSON.stringify(data.llm_prompt_data, null, 2) }}</pre>
      </div>
    </div>
    </template>
  </div>
</template>

<style scoped>
.book-rank-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 8px 0;
  border-bottom: 1px solid var(--border);
}
.book-rank-item:last-child {
  border-bottom: none;
}
.rank-num {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--primary);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 600;
  flex-shrink: 0;
}
.book-name {
  flex: 1;
  font-size: 14px;
}
.book-count-badge {
  font-size: 12px;
  color: var(--text-secondary);
  background: var(--bg);
  padding: 2px 8px;
  border-radius: 4px;
}
.co-occur-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 0;
}
.co-occur-count {
  font-size: 12px;
  color: var(--text-secondary);
  margin-left: auto;
}
</style>
