<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { getSkills } from '@/api/skills'
import type { Skill } from '@/api/skills'

const props = defineProps<{
  modelValue: number[]
}>()

const emit = defineEmits<{
  'update:modelValue': [value: number[]]
}>()

const skillList = ref<Skill[]>([])
const searchText = ref('')
const open = ref(false)

const filteredList = computed(() => {
  if (!searchText.value) return skillList.value
  const q = searchText.value.toLowerCase()
  return skillList.value.filter((s) => s.name.toLowerCase().includes(q))
})

const selectedNames = computed(() => {
  return skillList.value
    .filter((s) => props.modelValue.includes(s.id))
    .map((s) => s.name)
})

function toggleSkill(skillId: number) {
  const current = [...props.modelValue]
  const idx = current.indexOf(skillId)
  if (idx >= 0) {
    current.splice(idx, 1)
  } else {
    current.push(skillId)
  }
  emit('update:modelValue', current)
}

function removeSkill(skillId: number) {
  toggleSkill(skillId)
}

function toggleOpen() {
  open.value = !open.value
}

function onDocumentClick(e: MouseEvent) {
  const target = e.target as HTMLElement
  if (open.value && !target.closest('.skill-select')) {
    open.value = false
  }
}

onMounted(async () => {
  try {
    const res = await getSkills()
    skillList.value = res.data || []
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
  <div class="skill-select">
    <div class="skill-select-trigger" @click="toggleOpen">
      <div v-if="selectedNames.length" class="skill-tags">
        <span
          v-for="name in selectedNames"
          :key="name"
          class="tag" style="background: #fffbeb; color: #f59e0b"
        >
          {{ name }}
          <span class="tag-remove" @click.stop="removeSkill(skillList.find(s => s.name === name)?.id ?? 0)">&times;</span>
        </span>
      </div>
      <span v-else class="placeholder">选择技巧...</span>
      <span class="arrow">{{ open ? '▲' : '▼' }}</span>
    </div>
    <div v-if="open" class="skill-select-dropdown">
      <input
        v-model="searchText"
        class="form-control skill-search"
        placeholder="搜索技巧..."
        @click.stop
      />
      <div class="skill-select-list">
        <label
          v-for="s in filteredList"
          :key="s.id"
          class="checkbox-item"
        >
          <input
            type="checkbox"
            :checked="modelValue.includes(s.id)"
            @change="toggleSkill(s.id)"
          />
          <span>{{ s.name }}</span>
        </label>
        <div v-if="!filteredList.length" class="empty-state">
          无匹配技巧
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.skill-select {
  position: relative;
}

.skill-select-trigger {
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

.skill-select-trigger:hover {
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

.skill-tags {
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

.skill-select-dropdown {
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

.skill-search {
  border: none;
  border-bottom: 1px solid var(--border);
  border-radius: 8px 8px 0 0;
  padding: 10px 12px;
}

.skill-select-list {
  overflow-y: auto;
  max-height: 220px;
  padding: 4px;
}
</style>
