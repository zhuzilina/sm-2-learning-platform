<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getSkills, createSkill, updateSkill, deleteSkill } from '@/api/skills'
import type { Skill } from '@/api/skills'
import { useToast } from '@/composables/useToast'

const { show } = useToast()

const skills = ref<Skill[]>([])
const loading = ref(false)

// 新增
const showAdd = ref(false)
const newName = ref('')

// 编辑
const editingId = ref<number | null>(null)
const editName = ref('')

async function loadData() {
  loading.value = true
  try {
    const res = await getSkills()
    skills.value = res.data || []
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    loading.value = false
  }
}

// ---- CRUD ----

async function addSkill() {
  if (!newName.value.trim()) return
  try {
    await createSkill(newName.value.trim())
    show('技巧创建成功', 'success')
    newName.value = ''
    showAdd.value = false
    await loadData()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

function startEdit(s: Skill) {
  editingId.value = s.id
  editName.value = s.name
}

async function saveEdit() {
  if (editingId.value === null || !editName.value.trim()) return
  try {
    await updateSkill(editingId.value, editName.value.trim())
    show('技巧更新成功', 'success')
    editingId.value = null
    await loadData()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

function cancelEdit() {
  editingId.value = null
}

async function confirmDelete(id: number) {
  if (!confirm('确定要删除该技巧？关联的中间表记录将自动清理。')) return
  try {
    await deleteSkill(id)
    show('技巧已删除', 'success')
    await loadData()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

onMounted(() => {
  loadData()
})
</script>

<template>
  <div>
    <div class="page-header">
      <h2 class="page-title">🔧 技巧管理</h2>
      <button class="btn btn-primary" @click="showAdd = true">+ 新增技巧</button>
    </div>

    <!-- 新增行 -->
    <div v-if="showAdd" class="card" style="margin-bottom: 16px">
      <div style="display: flex; gap: 8px; align-items: center">
        <input
          v-model="newName"
          class="form-control"
          placeholder="输入技巧..."
          style="flex: 1"
          @keyup.enter="addSkill"
        />
        <button class="btn btn-primary" @click="addSkill">确认</button>
        <button class="btn" @click="showAdd = false">取消</button>
      </div>
    </div>

    <!-- 列表 -->
    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="!skills.length" class="card">
      <div class="empty-state">
        <div class="empty-icon">📭</div>
        <div>暂无技巧，请先新增</div>
      </div>
    </div>

    <div v-for="s in skills" :key="s.id" class="card" style="padding: 12px 16px; margin-bottom: 8px">
      <div style="display: flex; justify-content: space-between; align-items: center">
        <!-- 编辑模式 -->
        <template v-if="editingId === s.id">
          <input
            v-model="editName"
            class="form-control"
            style="flex: 1; margin-right: 8px"
            @keyup.enter="saveEdit"
          />
          <div style="display: flex; gap: 4px; flex-shrink: 0">
            <button class="btn btn-sm btn-primary" @click="saveEdit">保存</button>
            <button class="btn btn-sm" @click="cancelEdit">取消</button>
          </div>
        </template>
        <!-- 显示模式 -->
        <template v-else>
          <span style="font-size: 15px; font-weight: 500">{{ s.name }}</span>
          <div style="display: flex; gap: 4px; flex-shrink: 0">
            <button class="btn btn-sm btn-ghost" @click="startEdit(s)">编辑</button>
            <button class="btn btn-sm btn-ghost" style="color: var(--danger)" @click="confirmDelete(s.id)">删除</button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>
