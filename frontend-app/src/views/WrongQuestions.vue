<script setup lang="ts">
import { ref, onMounted } from 'vue'
import {
  getWrongQuestions,
  createWrongQuestion,
  updateWrongQuestion,
  deleteWrongQuestion,
  reviewWrongQuestion,
} from '@/api/wrongQuestions'
import type { WrongQuestion, WrongQuestionForm } from '@/api/wrongQuestions'
import { getKnowledgePoints } from '@/api/knowledgePoints'
import type { KnowledgePoint } from '@/api/knowledgePoints'
import { getBooks } from '@/api/books'
import type { Book } from '@/api/books'
import { getErrorTypes } from '@/api/errorTypes'
import type { ErrorType } from '@/api/errorTypes'
import { useToast } from '@/composables/useToast'
import KpSelect from '@/components/KpSelect.vue'
import EtSelect from '@/components/EtSelect.vue'
import SkillSelect from '@/components/SkillSelect.vue'
import ExcelImport from '@/components/ExcelImport.vue'

const { show } = useToast()

const STORAGE_KEY = 'wq_last_book_id'

const wqList = ref<WrongQuestion[]>([])
const allKps = ref<KnowledgePoint[]>([])
const bookList = ref<Book[]>([])
const etList = ref<ErrorType[]>([])
const loading = ref(false)

// 筛选
const filters = ref({ kp_ids: '', book_name: '', due_only: '' })
const filterKpIds = ref<number[]>([])
const filterEtIds = ref<number[]>([])

// 模态框
const showModal = ref(false)
const editingWq = ref<WrongQuestion | null>(null)
const form = ref<WrongQuestionForm & { kp_ids: number[] }>({
  book_id: null,
  page_number: null,
  question_no: '',
  kp_ids: [],
})
const saving = ref(false)

// 删除
const deletingId = ref<number | null>(null)

// 导入
const showImportModal = ref(false)
const wqImportColumns = [
  { key: 'book_name', label: '书名', width: '120px' },
  { key: 'page_number', label: '页码', width: '50px' },
  { key: 'question_no', label: '题号', width: '120px' },
  { key: 'kp_names', label: '关联知识点', width: '160px' },
  { key: 'skill_names', label: '技巧', width: '120px' },
  { key: 'et_names', label: '错误类型', width: '120px' },
]

// 复习
const reviewingId = ref<number | null>(null)

async function loadData() {
  loading.value = true
  try {
    const params: Record<string, string> = {}
    if (filters.value.kp_ids) params.kp_ids = filters.value.kp_ids
    if (filters.value.book_name) params.book_name = filters.value.book_name
    if (filters.value.due_only) params.due_only = filters.value.due_only

    const [wqRes, kpRes] = await Promise.all([
      getWrongQuestions(params),
      getKnowledgePoints(),
    ])
    wqList.value = wqRes.data || []
    allKps.value = kpRes.data || []
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    loading.value = false
  }
}

async function loadBooks() {
  try {
    const res = await getBooks()
    bookList.value = res.data || []
  } catch {
    // silent
  }
}

async function loadErrorTypes() {
  try {
    const res = await getErrorTypes()
    etList.value = res.data || []
  } catch {
    // silent
  }
}

function applyFilterKp() {
  filters.value.kp_ids = filterKpIds.value.join(',')
  loadData()
}

function clearFilters() {
  filters.value = { kp_ids: '', book_name: '', due_only: '' }
  filterKpIds.value = []
  filterEtIds.value = []
  loadData()
}

function openCreate() {
  editingWq.value = null
  const savedBookId = sessionStorage.getItem(STORAGE_KEY)
  form.value = {
    book_id: savedBookId ? Number(savedBookId) : null,
    page_number: null,
    question_no: '',
    kp_ids: [],
    skill_ids: [],
    et_ids: [],
  }
  showModal.value = true
}

function onBookChange() {
  if (form.value.book_id) {
    sessionStorage.setItem(STORAGE_KEY, String(form.value.book_id))
  } else {
    sessionStorage.removeItem(STORAGE_KEY)
  }
}

function openEdit(wq: WrongQuestion) {
  editingWq.value = wq
  form.value = {
    book_id: wq.book_id,
    page_number: wq.page_number,
    question_no: wq.question_no,
    kp_ids: [...(wq.kp_ids || [])],
    skill_ids: [...(wq.skill_ids || [])],
    et_ids: [...(wq.et_ids || [])],
  }
  showModal.value = true
}

async function save() {
  if (!form.value.page_number) {
    show('请填写页码', 'error')
    return
  }
  if (!form.value.question_no) {
    show('请填写题号', 'error')
    return
  }
  saving.value = true
  try {
    if (editingWq.value) {
      await updateWrongQuestion(editingWq.value.id, form.value)
      show('错题更新成功', 'success')
    } else {
      await createWrongQuestion(form.value)
      show('错题录入成功', 'success')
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
    await deleteWrongQuestion(id)
    show('错题已删除', 'success')
    deletingId.value = null
    await loadData()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

async function doReview(
  id: number,
  feedback: 'mastered' | 'hesitated' | 'failed',
) {
  reviewingId.value = id
  try {
    const res = await reviewWrongQuestion(id, feedback)
    const labels = { mastered: '掌握', hesitated: '犹豫', failed: '失败' }
    show(
      `复习反馈: ${labels[feedback]}，下次复习: ${res.data.next_review}`,
      'success',
    )
    await loadData()
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    reviewingId.value = null
  }
}

onMounted(() => {
  loadData()
  loadBooks()
  loadErrorTypes()
})
</script>

<template>
  <div>
    <div class="page-header">
      <h2 class="page-title">❌ 错题管理</h2>
      <div style="display: flex; gap: 8px">
        <button class="btn btn-primary" @click="openCreate">+ 录入错题</button>
        <button class="btn" @click="showImportModal = true">📥 导入 Excel</button>
      </div>
    </div>

    <!-- 筛选栏 -->
    <div class="card">
      <div class="filter-bar">
        <div style="min-width: 220px">
          <KpSelect v-model="filterKpIds" />
        </div>
        <div style="min-width: 220px">
          <EtSelect v-model="filterEtIds" />
        </div>
        <input
          v-model="filters.book_name"
          class="form-control"
          placeholder="按书名搜索..."
          style="min-width: 160px"
        />
        <label
          style="
            display: flex;
            align-items: center;
            gap: 4px;
            font-size: 14px;
            cursor: pointer;
            white-space: nowrap;
          "
        >
          <input
            v-model="filters.due_only"
            type="checkbox"
            true-value="1"
            false-value=""
          />
          仅待复习
        </label>
        <button class="btn btn-sm btn-primary" @click="applyFilterKp">筛选</button>
        <button class="btn btn-sm" @click="clearFilters">清除</button>
      </div>

      <div v-if="loading" class="loading">加载中...</div>
      <div v-else-if="!wqList.length" class="empty-state">
        <div class="empty-icon">📭</div>
        <div>暂无错题数据</div>
      </div>
      <table v-else class="data-table">
        <thead>
          <tr>
            <th>书名</th>
            <th>页码</th>
            <th>题号</th>
            <th>关联知识点</th>
            <th>错误类型</th>
            <th>技巧</th>
            <th>下次复习</th>
            <th>SM-2</th>
            <th style="width: 240px">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="wq in wqList" :key="wq.id">
            <td>{{ wq.book_name }}</td>
            <td>{{ wq.page_number }}</td>
            <td>{{ wq.question_no }}</td>
            <td>
              <span
                v-for="name in wq.kp_names"
                :key="name"
                class="tag tag-primary"
                >{{ name }}</span
              >
              <span v-if="!wq.kp_names.length" style="color: var(--text-muted)"
                >-</span
              >
            </td>
            <td>
              <span
                v-for="name in wq.et_names"
                :key="name"
                class="tag tag-warning"
                >{{ name }}</span
              >
              <span v-if="!wq.et_names.length" style="color: var(--text-muted)"
                >-</span
              >
            </td>
            <td>
              <span
                v-for="name in wq.skill_names"
                :key="name"
                class="tag" style="background: #fffbeb; color: #f59e0b"
                >{{ name }}</span
              >
              <span v-if="!wq.skill_names.length" style="color: var(--text-muted)"
                >-</span
              >
            </td>
            <td>{{ wq.next_review }}</td>
            <td style="font-size: 12px; color: var(--text-secondary)">
              EF={{ wq.ef.toFixed(2) }} I={{ wq.interval }}
            </td>
            <td>
              <div style="display: flex; gap: 4px; flex-wrap: wrap">
                <button class="btn btn-sm btn-ghost" @click="openEdit(wq)">
                  编辑
                </button>
                <button
                  class="btn btn-sm btn-ghost"
                  style="color: var(--danger)"
                  @click="deletingId = wq.id"
                >
                  删除
                </button>
                <button
                  class="btn btn-sm btn-success"
                  :disabled="reviewingId === wq.id"
                  @click="doReview(wq.id, 'mastered')"
                >
                  掌握
                </button>
                <button
                  class="btn btn-sm btn-warning"
                  :disabled="reviewingId === wq.id"
                  @click="doReview(wq.id, 'hesitated')"
                >
                  犹豫
                </button>
                <button
                  class="btn btn-sm btn-danger"
                  :disabled="reviewingId === wq.id"
                  @click="doReview(wq.id, 'failed')"
                >
                  失败
                </button>
              </div>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- 创建/编辑模态框 -->
    <div v-if="showModal" class="modal-overlay" @click.self="showModal = false">
      <div class="modal-content">
        <div class="modal-header">
          <h3>{{ editingWq ? '编辑错题' : '录入错题' }}</h3>
          <button class="modal-close" @click="showModal = false">&times;</button>
        </div>
        <div class="form-group">
          <label>书名</label>
          <select v-model.number="form.book_id" class="form-control" @change="onBookChange">
            <option :value="null">请选择书名</option>
            <option v-for="b in bookList" :key="b.id" :value="b.id">{{ b.name }}</option>
          </select>
        </div>
        <div class="form-row">
          <div class="form-group">
            <label>页码</label>
            <input
              v-model.number="form.page_number"
              type="number"
              class="form-control"
              min="1"
            />
          </div>
          <div class="form-group">
            <label>题号</label>
            <input
              v-model="form.question_no"
              class="form-control"
              placeholder="如：综合题第3题"
            />
          </div>
        </div>
        <div class="form-group">
          <label>关联知识点（可多选）</label>
          <KpSelect v-model="form.kp_ids" />
        </div>
        <div class="form-group">
          <label>技巧（可多选）</label>
          <SkillSelect v-model="form.skill_ids" />
        </div>
        <div class="form-group">
          <label>错误类型（可多选）</label>
          <EtSelect v-model="form.et_ids" />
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
    <div
      v-if="deletingId"
      class="modal-overlay"
      @click.self="deletingId = null"
    >
      <div class="modal-content" style="min-width: 360px">
        <div class="modal-header">
          <h3>确认删除</h3>
          <button class="modal-close" @click="deletingId = null">&times;</button>
        </div>
        <p style="font-size: 14px; color: var(--text-secondary); margin: 12px 0">
          确定要删除这道错题吗？中间表记录会自动清理。
        </p>
        <div class="modal-actions">
          <button class="btn" @click="deletingId = null">取消</button>
          <button class="btn btn-danger" @click="confirmDelete(deletingId)">
            确认删除
          </button>
        </div>
      </div>
    </div>

    <!-- Excel 导入模态框 -->
    <div v-if="showImportModal" class="modal-overlay" @click.self="showImportModal = false">
      <div class="modal-content" style="min-width: 640px">
        <div class="modal-header">
          <h3>📥 从 Excel 导入错题</h3>
          <button class="modal-close" @click="showImportModal = false">&times;</button>
        </div>
        <ExcelImport
          title="错题导入"
          templateUrl="/api/wrong-questions/import-template"
          previewUrl="/wrong-questions/import-preview"
          confirmUrl="/wrong-questions/import-confirm"
          :columns="wqImportColumns"
          :renderCell="(row: any, key: string) => (key === 'kp_names' || key === 'et_names' || key === 'skill_names') ? (row[key] || []).join('; ') : row[key]"
          @imported="showImportModal = false; loadData()"
        />
      </div>
    </div>
  </div>
</template>
