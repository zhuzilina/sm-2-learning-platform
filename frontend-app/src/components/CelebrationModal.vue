<script setup lang="ts">
import { onMounted, onBeforeUnmount } from 'vue'
import confetti from 'canvas-confetti'

const emit = defineEmits<{ dismiss: [] }>()

let confettiInterval: ReturnType<typeof setInterval> | null = null

onMounted(() => {
  // 连续播放彩带
  confetti({
    particleCount: 150,
    spread: 100,
    origin: { x: 0.5, y: 0.3 },
  })
  confetti({
    particleCount: 80,
    spread: 120,
    origin: { x: 0.2, y: 0.5 },
  })
  confetti({
    particleCount: 80,
    spread: 120,
    origin: { x: 0.8, y: 0.5 },
  })
  // 持续撒花
  confettiInterval = setInterval(() => {
    confetti({
      particleCount: 30,
      spread: 80,
      origin: { x: Math.random(), y: 0 },
    })
  }, 800)
})

onBeforeUnmount(() => {
  if (confettiInterval) clearInterval(confettiInterval)
})
</script>

<template>
  <div class="celebration-overlay" @click="emit('dismiss')">
    <div class="trophy-container" @click.stop>
      <div class="trophy">🏆</div>
      <div class="trophy-text">全部完成！</div>
      <div class="trophy-sub">所有待复习错题已处理</div>
      <button class="btn btn-primary trophy-btn" @click="emit('dismiss')">
        ✨ 领取奖励
      </button>
    </div>
  </div>
</template>

<style scoped>
.celebration-overlay {
  position: fixed;
  inset: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(0, 0, 0, 0.45);
  animation: fadeIn 0.3s ease;
  cursor: pointer;
}

.trophy-container {
  text-align: center;
  cursor: default;
  animation: bounceIn 0.6s cubic-bezier(0.68, -0.55, 0.27, 1.55);
}

.trophy {
  font-size: 120px;
  line-height: 1;
  filter: drop-shadow(0 4px 20px rgba(255, 215, 0, 0.6));
  animation: glow 2s ease-in-out infinite alternate;
}

.trophy-text {
  font-size: 32px;
  font-weight: 800;
  color: #fff;
  margin-top: 16px;
  text-shadow: 0 2px 12px rgba(0, 0, 0, 0.3);
}

.trophy-sub {
  font-size: 16px;
  color: rgba(255, 255, 255, 0.8);
  margin-top: 8px;
}

.trophy-btn {
  margin-top: 24px;
  padding: 12px 32px;
  font-size: 18px;
  border-radius: 12px;
  background: linear-gradient(135deg, #f59e0b, #f97316);
  border: none;
  color: #fff;
  font-weight: 700;
  box-shadow: 0 4px 20px rgba(245, 158, 11, 0.5);
  cursor: pointer;
  transition: transform 0.2s;
}

.trophy-btn:hover {
  transform: scale(1.05);
}

@keyframes fadeIn {
  from { opacity: 0; }
  to { opacity: 1; }
}

@keyframes bounceIn {
  0% { transform: scale(0.3); opacity: 0; }
  50% { transform: scale(1.1); }
  70% { transform: scale(0.95); }
  100% { transform: scale(1); opacity: 1; }
}

@keyframes glow {
  from { filter: drop-shadow(0 4px 20px rgba(255, 215, 0, 0.4)); }
  to { filter: drop-shadow(0 4px 40px rgba(255, 215, 0, 0.9)); }
}
</style>
