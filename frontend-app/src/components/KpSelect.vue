<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { getKnowledgePoints } from '@/api/knowledgePoints'
import type { KnowledgePoint } from '@/api/knowledgePoints'

const props = defineProps<{
  modelValue: number[]
}>()

const emit = defineEmits<{
  'update:modelValue': [value: number[]]
}>()

const kpList = ref<KnowledgePoint[]>([])
const searchText = ref('')
const open = ref(false)

const filteredList = computed(() => {
  if (!searchText.value) return kpList.value
  const q = searchText.value.toLowerCase()
  return kpList.value.filter(
    (kp) =>
      kp.name.toLowerCase().includes(q) ||
      (kp.subject_name || '').toLowerCase().includes(q) ||
      (kp.module_name || '').toLowerCase().includes(q),
  )
})

const selectedNames = computed(() => {
  return kpList.value
    .filter((kp) => props.modelValue.includes(kp.id))
    .map((kp) => kp.name)
})

function toggleKp(kpId: number) {
  const current = [...props.modelValue]
  const idx = current.indexOf(kpId)
  if (idx >= 0) {
    current.splice(idx, 1)
  } else {
    current.push(kpId)
  }
  emit('update:modelValue', current)
}

function removeKp(kpId: number) {
  toggleKp(kpId)
}

function toggleOpen() {
  open.value = !open.value
}

function onDocumentClick(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (open.value && !target.closest('.kp-select')) {
    open.value = false
  }
}

onMounted(async () => {
  try {
    const res = await getKnowledgePoints()
    kpList.value = res.data || []
  } catch {
    // silently fail — dropdown will just be empty
  }
  document.addEventListener('click', onDocumentClick)
})

onUnmounted(() => {
  document.removeEventListener('click', onDocumentClick)
})
</script>

<template>
  <div class="kp-select">
    <div class="kp-select-trigger" @click="toggleOpen">
      <div v-if="selectedNames.length" class="kp-tags">
        <span
          v-for="name in selectedNames"
          :key="name"
          class="tag tag-primary"
        >
          {{ name }}
          <span class="tag-remove" @click.stop="removeKp(kpList.find(k => k.name === name)?.id ?? 0)">&times;</span>
        </span>
      </div>
      <span v-else class="placeholder">选择关联知识点...</span>
      <span class="arrow">{{ open ? '▲' : '▼' }}</span>
    </div>
    <div v-if="open" class="kp-select-dropdown">
      <input
        v-model="searchText"
        class="form-control kp-search"
        placeholder="搜索知识点..."
        @click.stop
      />
      <div class="kp-select-list">
        <label
          v-for="kp in filteredList"
          :key="kp.id"
          class="checkbox-item"
        >
          <input
            type="checkbox"
            :checked="modelValue.includes(kp.id)"
            @change="toggleKp(kp.id)"
          />
          <span>{{ kp.name }}</span>
          <span class="kp-meta">{{ kp.subject_name || '-' }} / {{ kp.module_name || '-' }}</span>
        </label>
        <div v-if="!filteredList.length" class="empty-state">
          无匹配知识点
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.kp-select {
  position: relative;
}

.kp-select-trigger {
  display: flex;
  align-items: center;
  gap: 8px;
  min-height: 38px;
  padding: 4px 8px;
  border: 1px solid var(--border);
  border-radius: 6px;
  cursor: pointer;
  background: #fff;
  flex-wrap: wrap;
}

.kp-select-trigger:hover {
  border-color: var(--primary);
}

.placeholder {
  color: #94a3b8;
  font-size: 14px;
  flex: 1;
}

.arrow {
  font-size: 10px;
  color: var(--text-secondary);
}

.kp-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  flex: 1;
}

.tag-remove {
  margin-left: 4px;
  cursor: pointer;
  font-size: 14px;
  opacity: 0.6;
}

.tag-remove:hover {
  opacity: 1;
}

.kp-select-dropdown {
  position: absolute;
  top: calc(100% + 4px);
  left: 0;
  right: 0;
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  z-index: 100;
  max-height: 300px;
  display: flex;
  flex-direction: column;
}

.kp-search {
  border: none;
  border-bottom: 1px solid var(--border);
  border-radius: 8px 8px 0 0;
  padding: 10px 12px;
}

.kp-select-list {
  overflow-y: auto;
  max-height: 220px;
  padding: 4px;
}

.kp-meta {
  font-size: 11px;
  color: var(--text-secondary);
  margin-left: auto;
}
</style>
