<script setup lang="ts">
import { ref, onMounted } from 'vue'
import {
  getKnowledgePoints,
  getKnowledgePointProgress,
  createKnowledgePoint,
  updateKnowledgePoint,
  deleteKnowledgePoint,
} from '@/api/knowledgePoints'
import type { KnowledgePoint, KnowledgePointForm, ProgressData } from '@/api/knowledgePoints'
import { getSubjects } from '@/api/subjects'
import { getModules } from '@/api/modules'
import type { Subject } from '@/api/subjects'
import type { Module } from '@/api/modules'
import { useToast } from '@/composables/useToast'
import ScoreProgress from '@/components/ScoreProgress.vue'
import ExcelImport from '@/components/ExcelImport.vue'

const { show } = useToast()

const KP_SUBJECT_KEY = 'kp_last_subject_id'

const statusOptions = [
  { value: '', label: '全部状态' },
  { value: 'not_started', label: '待开始' },
  { value: 'in_progress', label: '进行中' },
  { value: 'completed', label: '已完成' },
]

const statusLabels: Record<string, string> = {
  not_started: '待开始',
  in_progress: '进行中',
  completed: '已完成',
}

const statusColors: Record<string, string> = {
  not_started: 'tag-warning',
  in_progress: 'tag-primary',
  completed: 'tag-success',
}

const kpList = ref<KnowledgePoint[]>([])
const progress = ref<ProgressData | null>(null)
const loading = ref(false)

// Filter state
const filters = ref({ subject_id: '', module_id: '', status: '' })
const subjectList = ref<Subject[]>([])
const filterModules = ref<Module[]>([])

// Form state
const showModal = ref(false)
const editingKp = ref<KnowledgePoint | null>(null)
const form = ref<{ subject_id: number | null; module_id: number | null; name: string; weight: number; status: string }>({
  subject_id: null,
  module_id: null,
  name: '',
  weight: 1,
  status: 'not_started',
})
const formModules = ref<Module[]>([])
const saving = ref(false)

const deletingId = ref<number | null>(null)
const showImportModal = ref(false)

const kpImportColumns = [
  { key: 'subject_name', label: '科目', width: '100px' },
  { key: 'module_name', label: '模块', width: '100px' },
  { key: 'name', label: '知识点名称', width: '200px' },
  { key: 'weight', label: '权重', width: '60px' },
]

async function loadData() {
  loading.value = true
  try {
    const params: Record<string, string> = {}
    if (filters.value.subject_id) params.subject_id = filters.value.subject_id
    if (filters.value.module_id) params.module_id = filters.value.module_id
    if (filters.value.status) params.status = filters.value.status

    const [listRes, progressRes] = await Promise.all([
      getKnowledgePoints(params),
      getKnowledgePointProgress(),
    ])
    kpList.value = listRes.data || []
    progress.value = progressRes.data
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    loading.value = false
  }
}

async function loadSubjects() {
  try {
    const res = await getSubjects()
    subjectList.value = res.data || []
  } catch {
    // silent
  }
}

async function onFilterSubjectChange() {
  filters.value.module_id = ''
  if (filters.value.subject_id) {
    const res = await getModules(Number(filters.value.subject_id))
    filterModules.value = res.data || []
  } else {
    filterModules.value = []
  }
  loadData()
}

async function onFormSubjectChange() {
  form.value.module_id = null
  if (form.value.subject_id) {
    const res = await getModules(form.value.subject_id)
    formModules.value = res.data || []
  } else {
    formModules.value = []
  }
}

function openCreate() {
  editingKp.value = null
  const savedSubjectId = sessionStorage.getItem(KP_SUBJECT_KEY)
  const subjectId = savedSubjectId ? Number(savedSubjectId) : null
  form.value = { subject_id: subjectId, module_id: null, name: '', weight: 1, status: 'not_started' }
  // 恢复科目时同步加载模块
  if (subjectId) {
    getModules(subjectId).then((res) => {
      formModules.value = res.data || []
    })
  } else {
    formModules.value = []
  }
  showModal.value = true
}

function onFormSubjectSave() {
  if (form.value.subject_id) {
    sessionStorage.setItem(KP_SUBJECT_KEY, String(form.value.subject_id))
  } else {
    sessionStorage.removeItem(KP_SUBJECT_KEY)
  }
}

function openEdit(kp: KnowledgePoint) {
  editingKp.value = kp
  form.value = {
    subject_id: kp.subject_id,
    module_id: kp.module_id,
    name: kp.name,
    weight: kp.weight,
    status: kp.status,
  }
  // Load modules for the subject
  if (kp.subject_id) {
    getModules(kp.subject_id).then((res) => {
      formModules.value = res.data || []
    })
  } else {
    formModules.value = []
  }
  showModal.value = true
}

async function save() {
  if (!form.value.name) {
    show('请填写知识点名称', 'error')
    return
  }
  saving.value = true
  try {
    const payload = {
      name: form.value.name,
      weight: form.value.weight,
      subject_id: form.value.subject_id || undefined,
      module_id: form.value.module_id || undefined,
    } as any
    if (editingKp.value) {
      payload.status = form.value.status
      await updateKnowledgePoint(editingKp.value.id, payload)
      show('知识点更新成功', 'success')
    } else {
      // 新增时不传 status，由后端固定为 not_started
      await createKnowledgePoint(payload)
      show('知识点创建成功', 'success')
    }
    showModal.value = false
    await loadData()
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    saving.value = false
  }
}

async function confirmDelete(id: number) {
  try {
    await deleteKnowledgePoint(id)
    show('知识点已删除', 'success')
    deletingId.value = null
    await loadData()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

onMounted(() => {
  loadData()
  loadSubjects()
})
</script>

<template>
  <div>
    <div class="page-header">
      <h2 class="page-title">📚 知识点管理</h2>
      <div style="display: flex; gap: 8px">
        <button class="btn btn-primary" @click="openCreate">+ 新增知识点</button>
        <button class="btn" @click="showImportModal = true">📥 导入 Excel</button>
      </div>
    </div>

    <!-- 进度卡片 -->
    <div v-if="progress" class="card">
      <ScoreProgress :progress="progress" />

      <div
        style="
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 8px;
        "
      >
        <span class="card-title">知识点进度</span>
        <span style="font-size: 14px; font-weight: 600; color: var(--primary)">
          {{ progress.progress_percentage }}%
        </span>
      </div>
      <div class="progress-bar">
        <div
          class="progress-fill"
          :style="{ width: progress.progress_percentage + '%' }"
        ></div>
      </div>
      <div class="progress-text">
        <span
          >已完成 {{ progress.completed_knowledge_points }}/{{
            progress.total_knowledge_points
          }}
          个知识点</span
        >
        <span>剩余 {{ progress.remaining_actions }} 个操作</span>
      </div>
    </div>

    <!-- 筛选 + 表格 -->
    <div class="card">
      <div class="filter-bar">
        <select v-model="filters.subject_id" class="form-control" @change="onFilterSubjectChange">
          <option value="">全部科目</option>
          <option v-for="s in subjectList" :key="s.id" :value="String(s.id)">{{ s.name }}</option>
        </select>
        <select v-model="filters.module_id" class="form-control" @change="loadData">
          <option value="">全部模块</option>
          <option v-for="m in filterModules" :key="m.id" :value="String(m.id)">{{ m.name }}</option>
        </select>
        <select v-model="filters.status" class="form-control" @change="loadData">
          <option v-for="opt in statusOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
        </select>
      </div>

      <div v-if="loading" class="loading">加载中...</div>
      <div v-else-if="!kpList.length" class="empty-state">
        <div class="empty-icon">📭</div>
        <div>暂无知识点数据</div>
      </div>
      <table v-else class="data-table">
        <thead>
          <tr>
            <th>科目</th>
            <th>模块</th>
            <th>名称</th>
            <th>权重</th>
            <th>状态</th>
            <th>完成时间</th>
            <th style="width: 140px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="kp in kpList" :key="kp.id">
            <td>{{ kp.subject_name || '-' }}</td>
            <td>{{ kp.module_name || '-' }}</td>
            <td><strong>{{ kp.name }}</strong></td>
            <td>{{ kp.weight }}</td>
            <td>
              <span :class="['tag', statusColors[kp.status] || 'tag-warning']">
                {{ statusLabels[kp.status] || kp.status }}
              </span>
            </td>
            <td>{{ kp.completed_at || '-' }}</td>
            <td>
              <button class="btn btn-sm btn-ghost" @click="openEdit(kp)">编辑</button>
              <button
                class="btn btn-sm btn-ghost"
                style="color: var(--danger)"
                @click="deletingId = kp.id"
              >
                删除
              </button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 创建/编辑模态框 -->
    <div v-if="showModal" class="modal-overlay" @click.self="showModal = false">
      <div class="modal-content">
        <div class="modal-header">
          <h3>{{ editingKp ? '编辑知识点' : '新增知识点' }}</h3>
          <button class="modal-close" @click="showModal = false">&times;</button>
        </div>
        <div class="form-group">
          <label>科目</label>
          <select v-model.number="form.subject_id" class="form-control" @change="onFormSubjectChange; onFormSubjectSave()">
            <option :value="null">请选择科目</option>
            <option v-for="s in subjectList" :key="s.id" :value="s.id">{{ s.name }}</option>
          </select>
        </div>
        <div class="form-group">
          <label>模块</label>
          <select v-model.number="form.module_id" class="form-control">
            <option :value="null">请选择模块</option>
            <option v-for="m in formModules" :key="m.id" :value="m.id">{{ m.name }}</option>
          </select>
        </div>
        <div class="form-group">
          <label>知识点名称</label>
          <input v-model="form.name" class="form-control" placeholder="如：等价无穷小代换" />
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>权重</label>
            <input v-model.number="form.weight" type="number" class="form-control" min="1" />
          </div>
          <div v-if="editingKp" class="form-group">
            <label>学习状态</label>
            <select v-model="form.status" class="form-control">
              <option value="not_started">待开始</option>
              <option value="in_progress">进行中</option>
              <option value="completed">已完成</option>
            </select>
          </div>
        </div>
        <div class="modal-actions">
          <button class="btn" @click="showModal = false">取消</button>
          <button class="btn btn-primary" :disabled="saving" @click="save">
            {{ saving ? '保存中...' : '保存' }}
          </button>
        </div>
      </div>
    </div>

    <!-- 删除确认 -->
    <div v-if="deletingId" class="modal-overlay" @click.self="deletingId = null">
      <div class="modal-content" style="min-width: 360px">
        <div class="modal-header">
          <h3>确认删除</h3>
          <button class="modal-close" @click="deletingId = null">&times;</button>
        </div>
        <p style="font-size: 14px; color: var(--text-secondary); margin: 12px 0">
          确定要删除该知识点吗？关联的中间表记录会自动清理，相关错题不受影响。
        </p>
        <div class="modal-actions">
          <button class="btn" @click="deletingId = null">取消</button>
          <button class="btn btn-danger" @click="confirmDelete(deletingId)">确认删除</button>
        </div>
      </div>
    </div>

    <!-- Excel 导入模态框 -->
    <div v-if="showImportModal" class="modal-overlay" @click.self="showImportModal = false">
      <div class="modal-content" style="min-width: 640px">
        <div class="modal-header">
          <h3>📥 从 Excel 导入知识点</h3>
          <button class="modal-close" @click="showImportModal = false">&times;</button>
        </div>
        <ExcelImport
          title="知识点导入"
          templateUrl="/api/knowledge-points/import-template"
          previewUrl="/knowledge-points/import-preview"
          confirmUrl="/knowledge-points/import-confirm"
          :columns="kpImportColumns"
          @imported="showImportModal = false; loadData()"
        />
      </div>
    </div>
  </div>
</template>
