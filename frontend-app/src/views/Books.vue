<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getBooks, createBook, updateBook, deleteBook } from '@/api/books'
import type { Book } from '@/api/books'
import { getSubjects } from '@/api/subjects'
import type { Subject } from '@/api/subjects'
import { useToast } from '@/composables/useToast'

const { show } = useToast()

const books = ref<Book[]>([])
const subjects = ref<Subject[]>([])
const loading = ref(false)

// 新增
const showAdd = ref(false)
const newName = ref('')
const newSubjectId = ref<number | null>(null)

// 编辑
const editingId = ref<number | null>(null)
const editName = ref('')
const editSubjectId = ref<number | null>(null)

async function loadBooks() {
  loading.value = true
  try {
    const [bookRes, subjRes] = await Promise.all([getBooks(), getSubjects()])
    books.value = bookRes.data || []
    subjects.value = subjRes.data || []
  } catch (e: any) {
    show(e.message, 'error')
  } finally {
    loading.value = false
  }
}

// ---- CRUD ----

async function addBook() {
  if (!newName.value.trim()) return
  try {
    await createBook({ name: newName.value.trim(), subject_id: newSubjectId.value })
    show('书名创建成功', 'success')
    newName.value = ''
    newSubjectId.value = null
    showAdd.value = false
    await loadBooks()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

function startEdit(book: Book) {
  editingId.value = book.id
  editName.value = book.name
  editSubjectId.value = book.subject_id
}

async function saveEdit() {
  if (editingId.value === null || !editName.value.trim()) return
  try {
    await updateBook(editingId.value, { name: editName.value.trim(), subject_id: editSubjectId.value })
    show('书名更新成功', 'success')
    editingId.value = null
    await loadBooks()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

function cancelEdit() {
  editingId.value = null
}

async function confirmDelete(id: number) {
  if (!confirm('确定要删除该书？关联错题的 book_id 将置为 NULL。')) return
  try {
    await deleteBook(id)
    show('书名已删除', 'success')
    await loadBooks()
  } catch (e: any) {
    show(e.message, 'error')
  }
}

onMounted(() => {
  loadBooks()
})
</script>

<template>
  <div>
    <div class="page-header">
      <h2 class="page-title">📖 书名管理</h2>
      <button class="btn btn-primary" @click="showAdd = true">+ 新增书名</button>
    </div>

    <!-- 新增行 -->
    <div v-if="showAdd" class="card" style="margin-bottom: 16px">
      <div style="display: flex; gap: 8px; align-items: center; flex-wrap: wrap">
        <input
          v-model="newName"
          class="form-control"
          placeholder="输入书名..."
          style="flex: 1; min-width: 160px"
          @keyup.enter="addBook"
        />
        <select v-model="newSubjectId" class="form-control" style="width: auto; min-width: 120px">
          <option :value="null">无科目</option>
          <option v-for="s in subjects" :key="s.id" :value="s.id">{{ s.name }}</option>
        </select>
        <button class="btn btn-primary" @click="addBook">确认</button>
        <button class="btn" @click="showAdd = false">取消</button>
      </div>
    </div>

    <!-- 列表 -->
    <div v-if="loading" class="loading">加载中...</div>
    <div v-else-if="!books.length" class="card">
      <div class="empty-state">
        <div class="empty-icon">📭</div>
        <div>暂无书名，请先新增</div>
      </div>
    </div>

    <div v-for="book in books" :key="book.id" class="card" style="padding: 12px 16px; margin-bottom: 8px">
      <div style="display: flex; justify-content: space-between; align-items: center; gap: 12px">
        <!-- 编辑模式 -->
        <template v-if="editingId === book.id">
          <input
            v-model="editName"
            class="form-control"
            style="flex: 1; min-width: 120px"
            @keyup.enter="saveEdit"
          />
          <select v-model="editSubjectId" class="form-control" style="width: auto; min-width: 100px">
            <option :value="null">无科目</option>
            <option v-for="s in subjects" :key="s.id" :value="s.id">{{ s.name }}</option>
          </select>
          <div style="display: flex; gap: 4px; flex-shrink: 0">
            <button class="btn btn-sm btn-primary" @click="saveEdit">保存</button>
            <button class="btn btn-sm" @click="cancelEdit">取消</button>
          </div>
        </template>
        <!-- 显示模式 -->
        <template v-else>
          <div style="display: flex; align-items: center; gap: 10px; flex: 1; min-width: 0">
            <span style="font-size: 15px; font-weight: 500">{{ book.name }}</span>
            <span v-if="book.subject_name" class="tag tag-primary">{{ book.subject_name }}</span>
            <span v-else style="font-size: 12px; color: var(--text-muted)">未关联科目</span>
          </div>
          <div style="display: flex; gap: 4px; flex-shrink: 0">
            <button class="btn btn-sm btn-ghost" @click="startEdit(book)">编辑</button>
            <button class="btn btn-sm btn-ghost" style="color: var(--danger)" @click="confirmDelete(book.id)">删除</button>
          </div>
        </template>
      </div>
    </div>
  </div>
</template>
