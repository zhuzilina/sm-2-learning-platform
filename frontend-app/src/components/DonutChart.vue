<script setup lang="ts">
import { computed } from 'vue'

interface SubjectScore {
  subject_name: string
  target_score: number
  earned_score: number
  progress_percentage: number
}

const props = defineProps<{
  subjects: SubjectScore[]
  total_target: number
  total_earned: number
  size?: number
}>()

const COLORS = [
  { solid: '#6366f1', light: '#e0e7ff' },
  { solid: '#f59e0b', light: '#fef3c7' },
  { solid: '#10b981', light: '#d1fae5' },
  { solid: '#f43f5e', light: '#ffe4e6' },
  { solid: '#8b5cf6', light: '#ede9fe' },
  { solid: '#06b6d4', light: '#cffafe' },
  { solid: '#f97316', light: '#fed7aa' },
  { solid: '#ec4899', light: '#fce7f3' },
]

const R = 68
const circumference = 2 * Math.PI * R
const strokeWidth = 22
const viewSize = 160

const overallPct = computed(() => {
  if (!props.total_target) return 0
  return (props.total_earned / props.total_target) * 100
})

interface Segment {
  name: string
  color: string
  lightColor: string
  bgDash: string
  fgDash: string
  offset: number
}

const segments = computed<Segment[]>(() => {
  if (!props.total_target) return []

  const valid = props.subjects.filter((s) => s.target_score > 0)
  let cumulativeAngle = 0
  const result: Segment[] = []

  for (let i = 0; i < valid.length; i++) {
    const s = valid[i]
    const ratio = s.target_score / props.total_target
    const angle = ratio * 360
    const progressAngle = (s.earned_score / props.total_target) * 360

    const bgDashLen = (angle / 360) * circumference
    const fgDashLen = (progressAngle / 360) * circumference
    const gap = circumference - bgDashLen
    const offset = -((cumulativeAngle / 360) * circumference)

    const c = COLORS[i % COLORS.length]

    result.push({
      name: s.subject_name,
      color: c.solid,
      lightColor: c.light,
      bgDash: `${bgDashLen} ${gap}`,
      fgDash: `${fgDashLen} ${circumference - fgDashLen}`,
      offset,
    })

    cumulativeAngle += angle
  }

  return result
})
</script>

<template>
  <div class="donut-chart">
    <svg
      :width="size || 160"
      :height="size || 160"
      :viewBox="`0 0 ${viewSize} ${viewSize}`"
      style="transform: rotate(-90deg)"
    >
      <!-- 背景层：各科目占总分的比例（浅色） -->
      <circle
        v-for="(seg, i) in segments"
        :key="'bg-' + i"
        :cx="viewSize / 2"
        :cy="viewSize / 2"
        :r="R"
        fill="none"
        :stroke="seg.lightColor"
        :stroke-width="strokeWidth"
        stroke-linecap="butt"
        :stroke-dasharray="seg.bgDash"
        :stroke-dashoffset="seg.offset"
      />

      <!-- 前景层：各科目的复习进度（实色） -->
      <circle
        v-for="(seg, i) in segments"
        :key="'fg-' + i"
        :cx="viewSize / 2"
        :cy="viewSize / 2"
        :r="R"
        fill="none"
        :stroke="seg.color"
        :stroke-width="strokeWidth"
        stroke-linecap="butt"
        :stroke-dasharray="seg.fgDash"
        :stroke-dashoffset="seg.offset"
        style="transition: stroke-dasharray 0.5s"
      />
    </svg>

    <!-- 中心文字 -->
    <div class="center-label">
      <span class="center-pct">{{ overallPct.toFixed(1) }}%</span>
      <span class="center-sub">总分进度</span>
    </div>
  </div>
</template>

<style scoped>
.donut-chart {
  position: relative;
  display: inline-flex;
  flex-direction: column;
  align-items: center;
}

.center-label {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  display: flex;
  flex-direction: column;
  align-items: center;
  pointer-events: none;
}

.center-pct {
  font-size: 18px;
  font-weight: 700;
  color: #333;
  line-height: 1.1;
}

.center-sub {
  font-size: 10px;
  color: #888;
  margin-top: 2px;
}
</style>
