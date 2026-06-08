<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { getErrorTypes } from '@/api/errorTypes'
import type { ErrorType } from '@/api/errorTypes'

const props = defineProps<{
  modelValue: number[]
}>()

const emit = defineEmits<{
  'update:modelValue': [value: number[]]
}>()

const etList = ref<ErrorType[]>([])
const searchText = ref('')
const open = ref(false)

const filteredList = computed(() => {
  if (!searchText.value) return etList.value
  const q = searchText.value.toLowerCase()
  return etList.value.filter((et) => et.name.toLowerCase().includes(q))
})

const selectedNames = computed(() => {
  return etList.value
    .filter((et) => props.modelValue.includes(et.id))
    .map((et) => et.name)
})

function toggleEt(etId: number) {
  const current = [...props.modelValue]
  const idx = current.indexOf(etId)
  if (idx >= 0) {
    current.splice(idx, 1)
  } else {
    current.push(etId)
  }
  emit('update:modelValue', current)
}

function removeEt(etId: number) {
  toggleEt(etId)
}

function toggleOpen() {
  open.value = !open.value
}

function onDocumentClick(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (open.value && !target.closest('.et-select')) {
    open.value = false
  }
}

onMounted(async () => {
  try {
    const res = await getErrorTypes()
    etList.value = res.data || []
  } catch {
    // silently fail
  }
  document.addEventListener('click', onDocumentClick)
})

onUnmounted(() => {
  document.removeEventListener('click', onDocumentClick)
})
</script>

<template>
  <div class="et-select">
    <div class="et-select-trigger" @click="toggleOpen">
      <div v-if="selectedNames.length" class="et-tags">
        <span
          v-for="name in selectedNames"
          :key="name"
          class="tag tag-warning"
        >
          {{ name }}
          <span class="tag-remove" @click.stop="removeEt(etList.find(e => e.name === name)?.id ?? 0)">&times;</span>
        </span>
      </div>
      <span v-else class="placeholder">选择错误类型...</span>
      <span class="arrow">{{ open ? '▲' : '▼' }}</span>
    </div>
    <div v-if="open" class="et-select-dropdown">
      <input
        v-model="searchText"
        class="form-control et-search"
        placeholder="搜索错误类型..."
        @click.stop
      />
      <div class="et-select-list">
        <label
          v-for="et in filteredList"
          :key="et.id"
          class="checkbox-item"
        >
          <input
            type="checkbox"
            :checked="modelValue.includes(et.id)"
            @change="toggleEt(et.id)"
          />
          <span>{{ et.name }}</span>
        </label>
        <div v-if="!filteredList.length" class="empty-state">
          无匹配错误类型
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.et-select {
  position: relative;
}

.et-select-trigger {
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

.et-select-trigger:hover {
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

.et-tags {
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

.et-select-dropdown {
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

.et-search {
  border: none;
  border-bottom: 1px solid var(--border);
  border-radius: 8px 8px 0 0;
  padding: 10px 12px;
}

.et-select-list {
  overflow-y: auto;
  max-height: 220px;
  padding: 4px;
}
</style>
