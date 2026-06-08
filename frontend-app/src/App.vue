<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useToast } from '@/composables/useToast'
import { useMobile } from '@/composables/useMobile'

const route = useRoute()
const router = useRouter()
const { toasts } = useToast()
const { isMobile } = useMobile()

const showMenu = ref(false)

// 移动端强制替换路由
watch(isMobile, (mobile) => {
  if (!mobile) return
  if (route.path === '/daily-log') router.replace('/board')
  if (route.path === '/weekly-summary') router.replace('/mobile-editor')
}, { immediate: true })

watch(() => route.path, (path) => {
  if (!isMobile.value) return
  if (path === '/daily-log') router.replace('/board')
  if (path === '/weekly-summary') router.replace('/mobile-editor')
})

// 检测当前路由匹配
const isDailyLog = computed(() => route.path === '/daily-log' || route.path === '/')
const isWeeklySummary = computed(() => route.path === '/weekly-summary')
const isBoardView = computed(() => route.path === '/board')
const isMobileEditor = computed(() => route.path === '/mobile-editor')

const bgClass = computed(() => {
  if (isDailyLog.value || isBoardView.value) return 'bg-daily'
  if (isWeeklySummary.value) return 'bg-weekly'
  return 'bg-default'
})

function switchView(path: string) {
  router.push(path)
}

function closeMenu() {
  showMenu.value = false
}

// ── 励志标语 ──
const STORAGE_KEY_MOTTO = 'sm2_motto'
const motto = ref(localStorage.getItem(STORAGE_KEY_MOTTO) || '自律给我自由')
const editingMotto = ref(false)
const editMottoText = ref('')

function startEditMotto() {
  editMottoText.value = motto.value
  editingMotto.value = true
}

function saveMotto() {
  const text = editMottoText.value.trim()
  if (text) {
    motto.value = text
    localStorage.setItem(STORAGE_KEY_MOTTO, text)
  }
  editingMotto.value = false
}

function cancelEditMotto() {
  editingMotto.value = false
}

const menuItems = [
  { path: '/subjects', label: '科目/模块', icon: '📂' },
  { path: '/knowledge-points', label: '知识点', icon: '📚' },
  { path: '/wrong-questions', label: '错题管理', icon: '❌' },
  { path: '/skills', label: '技巧', icon: '🔧' },
  { path: '/books', label: '书名管理', icon: '📖' },
  { path: '/error-types', label: '错误类型', icon: '🏷️' },
]
</script>

<template>
  <div class="app-layout">
    <!-- ===== 顶部栏：胶囊 + 菜单按钮 ===== -->
    <div class="top-bar">
      <!-- 桌面端胶囊 -->
      <div v-if="!isMobile" class="capsule-switch">
        <button
          :class="['capsule-btn', { active: isBoardView }]"
          @click="switchView('/board')"
        >
          📋 看板
        </button>
        <button
          :class="['capsule-btn', { active: isDailyLog }]"
          @click="switchView('/daily-log')"
        >
          📝 打卡
        </button>
        <button
          :class="['capsule-btn', { active: isWeeklySummary }]"
          @click="switchView('/weekly-summary')"
        >
          📊 周度
        </button>
      </div>

      <!-- 移动端胶囊 -->
      <div v-else class="capsule-switch">
        <button
          :class="['capsule-btn', { active: isBoardView }]"
          @click="switchView('/board')"
        >
          📋
        </button>
        <button
          :class="['capsule-btn', { active: isMobileEditor }]"
          @click="switchView('/mobile-editor')"
        >
          ✏️
        </button>
      </div>

      <!-- 励志标语 -->
      <div class="motto-wrap">
        <template v-if="editingMotto">
          <input
            v-model="editMottoText"
            class="motto-input"
            maxlength="50"
            @keyup.enter="saveMotto"
            @keyup.escape="cancelEditMotto"
            @blur="saveMotto"
          />
        </template>
        <template v-else>
          <span class="motto-text" @click="startEditMotto" title="点击编辑标语">✨ {{ motto }}</span>
        </template>
      </div>

      <div class="menu-section">
        <button class="menu-trigger" @click="showMenu = !showMenu">
          <span style="font-size: 18px; line-height: 1">☰</span>
          <span v-if="!isMobile">功能菜单</span>
        </button>

        <div v-if="showMenu" class="menu-backdrop" @click="closeMenu"></div>

        <Transition name="fade">
          <div v-if="showMenu" class="menu-dropdown">
            <router-link
              v-for="item in menuItems"
              :key="item.path"
              :to="item.path"
              class="menu-item"
              @click="closeMenu"
            >
              <span class="menu-icon">{{ item.icon }}</span>
              <span>{{ item.label }}</span>
            </router-link>
          </div>
        </Transition>
      </div>
    </div>

    <!-- ===== 主内容区 ===== -->
    <main :class="['main-content', bgClass]">
      <router-view />
    </main>

    <!-- ===== 左下角品牌标识（悬浮） ===== -->
    <div class="brand-float">
      <span class="brand-name">SM-2</span>
      <span class="brand-sub">学习平台</span>
    </div>

    <!-- ===== 全局 Toast ===== -->
    <div class="toast-container">
      <div
        v-for="toast in toasts"
        :key="toast.id"
        :class="['toast', `toast-${toast.type}`]"
      >
        {{ toast.message }}
      </div>
    </div>
  </div>
</template>

<style scoped>
.app-layout {
  min-height: 100vh;
  position: relative;
}

/* ---- 顶部栏 ---- */
.top-bar {
  position: sticky;
  top: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 10px 20px;
  background: rgba(255, 255, 255, 0.78);
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border-bottom: 1px solid rgba(0, 0, 0, 0.05);
}

/* ---- 胶囊 ---- */
.capsule-switch {
  display: flex;
  background: rgba(0, 0, 0, 0.06);
  border-radius: 20px;
  padding: 3px;
}

.capsule-btn {
  border: none;
  background: transparent;
  color: #888;
  padding: 6px 18px;
  border-radius: 18px;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.25s;
  white-space: nowrap;
  font-weight: 500;
}

.capsule-btn.active {
  background: #6366f1;
  color: #fff;
  font-weight: 600;
  box-shadow: 0 2px 8px rgba(99, 102, 241, 0.35);
}

.capsule-btn:hover:not(.active) {
  color: #555;
}

/* ---- 励志标语 ---- */
.motto-wrap {
  flex: 1;
  text-align: center;
  padding: 0 16px;
  min-width: 0;
}

.motto-text {
  font-size: 14px;
  color: #6366f1;
  cursor: pointer;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  transition: opacity 0.2s;
  font-weight: 500;
}

.motto-text:hover {
  opacity: 0.7;
}

.motto-input {
  width: 220px;
  padding: 6px 12px;
  border: 1px solid #6366f1;
  border-radius: 6px;
  font-size: 14px;
  text-align: center;
  outline: none;
  color: #6366f1;
  font-weight: 500;
  background: #f0f4ff;
}

/* ---- 菜单按钮 ---- */
.menu-section {
  position: relative;
}

.menu-trigger {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  border: 1px solid #e0e0e0;
  border-radius: 8px;
  background: #fff;
  color: #555;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s;
  white-space: nowrap;
}

.menu-trigger:hover {
  border-color: #6366f1;
  color: #6366f1;
}

.menu-backdrop {
  position: fixed;
  inset: 0;
  z-index: 9;
}

.menu-dropdown {
  position: absolute;
  right: 0;
  top: calc(100% + 6px);
  width: 180px;
  background: #fff;
  border-radius: 10px;
  box-shadow: 0 8px 30px rgba(0, 0, 0, 0.15);
  z-index: 10;
  overflow: hidden;
}

.menu-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 14px;
  color: #333;
  text-decoration: none;
  font-size: 14px;
  transition: background 0.15s;
}

.menu-item:hover {
  background: #f0f4ff;
  color: #6366f1;
}

.menu-item + .menu-item {
  border-top: 1px solid #f0f0f0;
}

.menu-icon {
  font-size: 17px;
  width: 22px;
  text-align: center;
}

/* ---- 主内容 ---- */
.main-content {
  padding: 28px;
  min-height: calc(100vh - 56px);
  transition: background 0.35s ease;
}

/* 移动端紧凑间距 */
@media (max-width: 768px) {
  .top-bar {
    padding: 8px 10px;
  }

  .main-content {
    padding: 12px 0;
  }

  .capsule-btn {
    padding: 5px 12px;
    font-size: 12px;
  }

  .menu-trigger {
    padding: 6px 10px;
  }

  .motto-text {
    font-size: 11px;
  }

  .motto-wrap {
    padding: 0 6px;
    min-width: 0;
    flex-shrink: 1;
    overflow: hidden;
  }

  .motto-text {
    font-size: 11px;
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .motto-input {
    width: 120px;
    font-size: 11px;
    padding: 4px 8px;
  }
}

/* 每日打卡：浅灰蓝 */
.bg-daily {
  background: #eef2ff;
}

/* 周度总结：浅草绿 */
.bg-weekly {
  background: #edfaf0;
}

/* 其他管理页面：中性浅灰 */
.bg-default {
  background: #f5f5f9;
}

/* ---- 左下角品牌 ---- */
.brand-float {
  position: fixed;
  bottom: 18px;
  left: 22px;
  display: flex;
  align-items: baseline;
  gap: 6px;
  opacity: 0.25;
  pointer-events: none;
  z-index: 0;
  user-select: none;
}

.brand-name {
  font-size: 18px;
  font-weight: 700;
  letter-spacing: 2px;
  color: #1a1a2e;
}

.brand-sub {
  font-size: 11px;
  color: #666;
}

/* ---- Toast ---- */
.toast-container {
  position: fixed;
  top: 16px;
  right: 16px;
  z-index: 999;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

/* ---- 下拉动画 ---- */
.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.15s ease, transform 0.15s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(-6px);
}
</style>
