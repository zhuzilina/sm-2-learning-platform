<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getSubjects, createSubject, updateSubject, deleteSubject } from '@/api/subjects'
import { getModules, createModule, updateModule, deleteModule } from '@/api/modules'
import type { Subject } from '@/api/subjects'
import type { Module } from '@/api/modules'
import { useToast } from '@/composables/useToast'

const { show } = useToast()

const subjects = ref<Subject[]>([])
const modulesMap = ref<Record<number, Module[]>>({})
const expandedIds = ref<Set<number>>(new Set())
const loading = ref(false)

// Add subject
const showAddSubject = ref(false)
const newSubjectName = ref('')
const newSubjectScore = ref<number | null>(null)

// Edit subject
const editingSubject = ref<Subject | null>(null)
const editSubjectName = ref('')
const editSubjectScore = ref<number | null>(null)

// Add module
const addModuleForSubject = ref<number | null>(null)
const newModuleName = ref('')

// Edit module
const editingModule = ref<{ id: number; name: string } | null>(null)
const editModuleName = ref('')

async function loadSubjects() {
  try {
    const res = await getSubjects()
    subjects.value = res.data || []
  } catch (e: any) {
    show(e.message, 'error')
  }
}

async function loadModules(subjectId: number) {
  try {
    const res = await getModules(subjectId)
    modulesMap.value[subjectId] = res.data || []
  } catch (e: any) {
    show(e.message, 'error')
  }
}

async function toggleExpand(subjectId: number) {
  if (expandedIds.value.has(subjectId)) {
    expandedIds.value.delete(subjectId)
  } else {
    expandedIds.value.add(subjectId)
    if (!modulesMap.value[subjectId]) {
      await loadModules(subjectId)
    }
  }
}

// ---- Subject CRUD ----

async function addSubject() {
  if (!newSubjectName.value.trim()) return
  try {
    await createSubject({
      name: newSubjectName.value.trim(),
      target_score: newSubjectScore.value || 0,
    })
    show('科目创建成功', 'success')
    newSubjectName.value = ''
    newSubjectScore.value = null
    showAddSubject.value = false
    await loadSubjects()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

function startEditSubject(subject: Subject) {
  editingSubject.value = subject
  editSubjectName.value = subject.name
  editSubjectScore.value = subject.target_score
}

async function saveEditSubject() {
  if (!editingSubject.value || !editSubjectName.value.trim()) return
  try {
    await updateSubject(editingSubject.value.id, {
      name: editSubjectName.value.trim(),
      target_score: editSubjectScore.value || 0,
    })
    show('科目更新成功', 'success')
    editingSubject.value = null
    await loadSubjects()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

async function confirmDeleteSubject(id: number) {
  if (!confirm('确定要删除该科目？下属模块将一并删除，关联知识点将取消科目/模块关联。')) return
  try {
    await deleteSubject(id)
    show('科目已删除', 'success')
    delete modulesMap.value[id]
    expandedIds.value.delete(id)
    await loadSubjects()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

// ---- Module CRUD ----

function startAddModule(subjectId: number) {
  addModuleForSubject.value = subjectId
  newModuleName.value = ''
}

async function addModule() {
  const subjectId = addModuleForSubject.value
  if (!subjectId || !newModuleName.value.trim()) return
  try {
    await createModule(newModuleName.value.trim(), subjectId)
    show('模块创建成功', 'success')
    newModuleName.value = ''
    addModuleForSubject.value = null
    await loadModules(subjectId)
  } catch (e: any) {
    show(e.message, 'error')
  }
}

function startEditModule(mod: Module) {
  editingModule.value = { id: mod.id, name: mod.name }
  editModuleName.value = mod.name
}

async function saveEditModule() {
  if (!editingModule.value || !editModuleName.value.trim()) return
  const modId = editingModule.value.id
  try {
    await updateModule(modId, editModuleName.value.trim())
    show('模块更新成功', 'success')
    editingModule.value = null
    // Reload modules for all subjects that have this module
    for (const sid of Object.keys(modulesMap.value)) {
      const hasMod = modulesMap.value[Number(sid)]?.some(m => m.id === modId)
      if (hasMod) await loadModules(Number(sid))
    }
  } catch (e: any) {
    show(e.message, 'error')
  }
}

async function confirmDeleteModule(id: number, subjectId: number) {
  if (!confirm('确定要删除该模块？关联知识点将取消模块关联。')) return
  try {
    await deleteModule(id)
    show('模块已删除', 'success')
    await loadModules(subjectId)
  } catch (e: any) {
    show(e.message, 'error')
  }
}

onMounted(loadSubjects)
</script>

<template>
  <div>
    <div class="page-header">
      <h2 class="page-title">📂 科目/模块管理</h2>
      <button class="btn btn-primary" @click="showAddSubject = true">+ 新增科目</button>
    </div>

    <!-- 新增科目 -->
    <div v-if="showAddSubject" class="card" style="margin-bottom: 16px">
      <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
        <input
          v-model="newSubjectName"
          class="form-control"
          placeholder="输入科目名称..."
          style="flex: 1; min-width: 160px"
          @keyup.enter="addSubject"
        />
        <input
          v-model.number="newSubjectScore"
          type="number"
          class="form-control"
          placeholder="目标分"
          min="0"
          style="width: 100px"
        />
        <button class="btn btn-primary" @click="addSubject">确认</button>
        <button class="btn" @click="showAddSubject = false">取消</button>
      </div>
    </div>

    <!-- 科目列表 -->
    <div v-if="!subjects.length" class="card">
      <div class="empty-state">
        <div class="empty-icon">📭</div>
        <div>暂无科目，请先新增科目</div>
      </div>
    </div>

    <div v-for="subject in subjects" :key="subject.id" class="card subject-card">
      <!-- 科目行 -->
      <div class="subject-row">
        <div class="subject-left" @click="toggleExpand(subject.id)">
          <span class="expand-icon">{{ expandedIds.has(subject.id) ? '▼' : '▶' }}</span>
          <span class="subject-name">{{ subject.name }}</span>
          <span v-if="subject.target_score" class="subject-score-badge">🎯 {{ subject.target_score }}分</span>
        </div>
        <div class="subject-actions">
          <button class="btn btn-sm btn-ghost" @click="startEditSubject(subject)">编辑</button>
          <button class="btn btn-sm btn-ghost" style="color: var(--danger)" @click="confirmDeleteSubject(subject.id)">删除</button>
          <button class="btn btn-sm btn-primary" @click.stop="startAddModule(subject.id)">+ 模块</button>
        </div>
      </div>

      <!-- 编辑科目 -->
      <div v-if="editingSubject?.id === subject.id" class="inline-edit">
        <input v-model="editSubjectName" class="form-control" placeholder="科目名称" style="flex: 1" @keyup.enter="saveEditSubject" />
        <input v-model.number="editSubjectScore" type="number" class="form-control" placeholder="目标分" min="0" style="width: 90px" />
        <button class="btn btn-sm btn-primary" @click="saveEditSubject">保存</button>
        <button class="btn btn-sm" @click="editingSubject = null">取消</button>
      </div>

      <!-- 模块列表 -->
      <div v-if="expandedIds.has(subject.id)" class="module-list">
        <!-- 新增模块 -->
        <div v-if="addModuleForSubject === subject.id" class="inline-edit" style="margin-bottom: 8px">
          <input v-model="newModuleName" class="form-control" placeholder="输入模块名称..." @keyup.enter="addModule" />
          <button class="btn btn-sm btn-primary" @click="addModule">确认</button>
          <button class="btn btn-sm" @click="addModuleForSubject = null">取消</button>
        </div>

        <div v-if="!modulesMap[subject.id]?.length" class="empty-state" style="padding: 16px">
          暂无模块
        </div>
        <div v-for="mod in modulesMap[subject.id] || []" :key="mod.id" class="module-row">
          <div class="module-name">
            <span class="module-bullet">•</span>
            <template v-if="editingModule?.id === mod.id">
              <input v-model="editModuleName" class="form-control" style="flex: 1" @keyup.enter="saveEditModule" />
              <button class="btn btn-sm btn-primary" @click="saveEditModule">保存</button>
              <button class="btn btn-sm" @click="editingModule = null">取消</button>
            </template>
            <template v-else>
              <span>{{ mod.name }}</span>
            </template>
          </div>
          <div v-if="editingModule?.id !== mod.id" class="module-actions">
            <button class="btn btn-sm btn-ghost" @click="startEditModule(mod)">编辑</button>
            <button class="btn btn-sm btn-ghost" style="color: var(--danger)" @click="confirmDeleteModule(mod.id, subject.id)">删除</button>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.subject-card {
  padding: 0;
  overflow: hidden;
}

.subject-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  cursor: pointer;
  transition: background 0.15s;
}

.subject-row:hover {
  background: #f8fafc;
}

.subject-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.expand-icon {
  font-size: 10px;
  color: var(--text-muted);
  width: 14px;
}

.subject-name {
  font-size: 15px;
  font-weight: 600;
}

.subject-score-badge {
  font-size: 12px;
  background: #fef3c7;
  color: #92400e;
  padding: 2px 8px;
  border-radius: 10px;
  margin-left: 8px;
  font-weight: 500;
}

.subject-actions {
  display: flex;
  gap: 4px;
}

.inline-edit {
  display: flex;
  gap: 8px;
  align-items: center;
  padding: 8px 16px 8px 38px;
  background: #f8fafc;
  border-top: 1px solid var(--border);
}

.module-list {
  border-top: 1px solid var(--border);
  padding: 8px 16px 8px 38px;
}

.module-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 0;
}

.module-name {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
}

.module-bullet {
  color: var(--primary);
  font-size: 16px;
}

.module-actions {
  display: flex;
  gap: 4px;
}
</style>
