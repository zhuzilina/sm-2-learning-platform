<script setup lang="ts">
import type { ProgressData } from '@/api/knowledgePoints'

const props = defineProps<{
  progress: ProgressData | null
}>()

const pct = () => props.progress?.score_progress?.overall_progress ?? 0
</script>

<template>
  <!-- 极简进度分割线：一条细进度条，作为页面上的视觉分割 -->
  <div v-if="props.progress?.score_progress?.total_target" class="score-divider">
    <div class="score-divider-track">
      <div class="score-divider-fill" :style="{ width: pct() + '%' }"></div>
    </div>
  </div>
</template>

<style scoped>
.score-divider {
  padding: 0;
  line-height: 0;
  border-bottom: 1px solid #e2e8f0;
}

.score-divider-track {
  border-radius: 0;
}

.score-divider-track {
  height: 3px;
  background: #e5e7eb;
  border-radius: 0;
  overflow: hidden;
}

.score-divider-fill {
  height: 100%;
  background: linear-gradient(90deg, #6366f1, #8b5cf6);
  border-radius: 0;
  transition: width 0.5s ease;
}
</style>
