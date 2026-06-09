<script setup lang="ts">
import { ref, watch } from 'vue'

const props = defineProps<{
  items: { id: number; name: string; subject_id?: number; _isCreate?: boolean }[]
  command: (item: { id: number; label: string; subjectId?: number }) => void
}>()

const selectedIndex = ref(0)

watch(() => props.items, () => {
  selectedIndex.value = 0
})

function selectItem(index: number) {
  const item = props.items[index]
  if (item) {
    props.command({ id: item.id, label: item.name, subjectId: item.subject_id })
  }
}

function onKeyDown(p: { event: KeyboardEvent }): boolean {
  const { event } = p
  if (event.key === 'ArrowUp') {
    selectedIndex.value = (selectedIndex.value + props.items.length - 1) % props.items.length
    return true
  }
  if (event.key === 'ArrowDown') {
    selectedIndex.value = (selectedIndex.value + 1) % props.items.length
    return true
  }
  if (event.key === 'Tab') {
    selectItem(selectedIndex.value)
    return true
  }
  return false
}

defineExpose({ onKeyDown })
</script>

<template>
  <div class="mention-list">
    <div
      v-for="(item, i) in items"
      :key="item.id"
      :class="['mention-item', { active: i === selectedIndex, 'mention-create': item._isCreate }]"
      @click="selectItem(i)"
      @mouseenter="selectedIndex = i"
    >
      <template v-if="item._isCreate">➕ 创建 "{{ item.name }}"</template>
      <template v-else>{{ item.name }}</template>
    </div>
    <div v-if="!items.length" class="mention-empty">无匹配结果</div>
  </div>
</template>

<style scoped>
.mention-list {
  background: #fff;
  border: 1px solid #e5e7eb;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
  min-width: 160px;
  max-height: 200px;
  overflow-y: auto;
  padding: 4px;
}

.mention-item {
  padding: 8px 12px;
  cursor: pointer;
  border-radius: 4px;
  font-size: 14px;
  color: #374151;
  transition: background 0.15s;
}

.mention-item.active {
  background: #6366f1;
  color: #fff;
}

.mention-create {
  color: #6366f1;
  font-style: italic;
  border-top: 1px dashed #e5e7eb;
  margin-top: 4px;
}

.mention-empty {
  padding: 8px 12px;
  font-size: 13px;
  color: #9ca3af;
  text-align: center;
}
</style>
