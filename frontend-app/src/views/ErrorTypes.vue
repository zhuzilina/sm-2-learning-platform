<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getErrorTypes, createErrorType, updateErrorType, deleteErrorType } from '@/api/errorTypes'
import type { ErrorType } from '@/api/errorTypes'
import { useToast } from '@/composables/useToast'

const { show } = useToast()

const types = ref<ErrorType[]>([])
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
    const res = await getErrorTypes()
    types.value = res.data || []
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    loading.value = false
  }
}

// ---- CRUD ----

async function addType() {
  if (!newName.value.trim()) return
  try {
    await createErrorType(newName.value.trim())
    show('错误类型创建成功', 'success')
    newName.value = ''
    showAdd.value = false
    await loadData()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

function startEdit(t: ErrorType) {
  editingId.value = t.id
  editName.value = t.name
}

async function saveEdit() {
  if (editingId.value === null || !editName.value.trim()) return
  try {
    await updateErrorType(editingId.value, editName.value.trim())
    show('错误类型更新成功', 'success')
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
  if (!confirm('确定要删除该错误类型？关联的中间表记录将自动清理。')) return
  try {
    await deleteErrorType(id)
    show('错误类型已删除', 'success')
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
      <h2 class="page-title">🏷️ 错误类型管理</h2>
      <button class="btn btn-primary" @click="showAdd = true">+ 新增错误类型</button>
    </div>

    <!-- 新增行 -->
    <div v-if="showAdd" class="card" style="margin-bottom: 16px">
      <div style="display: flex; gap: 8px; align-items: center">
        <input
          v-model="newName"
          class="form-control"
          placeholder="输入错误类型..."
          style="flex: 1"
          @keyup.enter="addType"
        />
        <button class="btn btn-primary" @click="addType">确认</button>
        <button class="btn" @click="showAdd = false">取消</button>
      </div>
    </div>

    <!-- 列表 -->
    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="!types.length" class="card">
      <div class="empty-state">
        <div class="empty-icon">📭</div>
        <div>暂无错误类型，请先新增</div>
      </div>
    </div>

    <div v-for="t in types" :key="t.id" class="card" style="padding: 12px 16px; margin-bottom: 8px">
      <div style="display: flex; justify-content: space-between; align-items: center">
        <!-- 编辑模式 -->
        <template v-if="editingId === t.id">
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
          <span style="font-size: 15px; font-weight: 500">{{ t.name }}</span>
          <div style="display: flex; gap: 4px; flex-shrink: 0">
            <button class="btn btn-sm btn-ghost" @click="startEdit(t)">编辑</button>
            <button class="btn btn-sm btn-ghost" style="color: var(--danger)" @click="confirmDelete(t.id)">删除</button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>
