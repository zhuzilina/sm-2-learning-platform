<script setup lang="ts">
import { ref } from 'vue'
import request from '@/api/request'
import { useToast } from '@/composables/useToast'

const { show } = useToast()

const props = defineProps<{
  title: string
  templateUrl: string
  previewUrl: string
  confirmUrl: string
  columns: { key: string; label: string; width?: string }[]
  renderCell?: (row: any, key: string) => string
}>()

const emit = defineEmits<{
  imported: []
}>()

// 步骤: idle → preview → done
const step = ref<'idle' | 'preview' | 'done'>('idle')
const file = ref<File | null>(null)
const previewRows = ref<any[]>([])
const selectedRows = ref<Set<number>>(new Set())
const importing = ref(false)
const dragOver = ref(false)
const resultMsg = ref('')

// 默认全选
function toggleAll(checked: boolean) {
  if (checked) {
    selectedRows.value = new Set(previewRows.value.map((_, i) => i))
  } else {
    selectedRows.value = new Set()
  }
}

function toggleRow(idx: number) {
  const s = new Set(selectedRows.value)
  if (s.has(idx)) s.delete(idx)
  else s.add(idx)
  selectedRows.value = s
}

function handleFile(f: File) {
  if (!f.name.endsWith('.xlsx') && !f.name.endsWith('.xls')) {
    show('仅支持 .xlsx / .xls 格式', 'error')
    return
  }
  file.value = f
  uploadPreview(f)
}

async function uploadPreview(f: File) {
  try {
    const fd = new FormData()
    fd.append('file', f)
    const res: any = await request.post(props.previewUrl, fd, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
    previewRows.value = res.data?.rows || []
    // 默认全选
    selectedRows.value = new Set(previewRows.value.map((_, i) => i))
    step.value = 'preview'
    if (!previewRows.value.length) {
      show('文件中未解析到有效数据', 'error')
    }
  } catch (e: any) {
    show(e.message || '文件解析失败', 'error')
  }
}

function downloadTemplate() {
  window.open(props.templateUrl, '_blank')
}

async function confirmImport() {
  const rows = previewRows.value.filter((_, i) => selectedRows.value.has(i))
  if (!rows.length) {
    show('请至少选择一条数据导入', 'error')
    return
  }
  importing.value = true
  try {
    const res: any = await request.post(props.confirmUrl, { rows })
    resultMsg.value = res.msg || `成功导入 ${res.data?.created || 0} 条`
    step.value = 'done'
    show(resultMsg.value, 'success')
    emit('imported')
  } catch (e: any) {
    show(e.message || '导入失败', 'error')
  } finally {
    importing.value = false
  }
}

function reset() {
  step.value = 'idle'
  file.value = null
  previewRows.value = []
  selectedRows.value = new Set()
  resultMsg.value = ''
}
</script>

<template>
  <div class="excel-import">
    <!-- 步骤1: 上传文件 -->
    <template v-if="step === 'idle'">
      <div
        :class="['upload-zone', { 'drag-over': dragOver }]"
        @dragover.prevent="dragOver = true"
        @dragleave="dragOver = false"
        @drop.prevent="dragOver = false; handleFile(($event as DragEvent).dataTransfer?.files[0]!)"
      >
        <input
          type="file"
          accept=".xlsx,.xls"
          class="file-input"
          @change="($event.target as HTMLInputElement).files && handleFile(($event.target as HTMLInputElement).files[0])"
        />
        <div class="upload-placeholder">
          <span style="font-size: 36px">📂</span>
          <span>拖拽或点击选择 Excel 文件</span>
          <span style="font-size: 12px; color: #999">支持 .xlsx / .xls 格式</span>
        </div>
      </div>
      <div style="text-align: center; margin-top: 8px">
        <button class="btn btn-sm btn-ghost" @click="downloadTemplate">
          📄 下载标准模板
        </button>
      </div>
    </template>

    <!-- 步骤2: 预览数据 -->
    <template v-if="step === 'preview'">
      <div class="preview-bar">
        <span>共解析 <strong>{{ previewRows.length }}</strong> 条数据，已选 <strong>{{ selectedRows.size }}</strong> 条</span>
        <div style="display: flex; gap: 6px">
          <button class="btn btn-sm" @click="reset">重新选择</button>
          <button class="btn btn-sm btn-primary" :disabled="importing" @click="confirmImport">
            {{ importing ? '导入中...' : '确认导入' }}
          </button>
        </div>
      </div>
      <div class="preview-table-wrap">
        <table class="data-table">
          <thead>
            <tr>
              <th style="width: 36px">
                <input
                  type="checkbox"
                  :checked="selectedRows.size === previewRows.length"
                  @change="toggleAll(($event.target as HTMLInputElement).checked)"
                />
              </th>
              <th style="width: 40px">#</th>
              <th v-for="col in columns" :key="col.key" :style="{ width: col.width }">{{ col.label }}</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(row, i) in previewRows" :key="i" :class="{ 'row-selected': selectedRows.has(i) }">
              <td>
                <input
                  type="checkbox"
                  :checked="selectedRows.has(i)"
                  @change="toggleRow(i)"
                />
              </td>
              <td style="color: #999; font-size: 12px">{{ i + 1 }}</td>
              <td v-for="col in columns" :key="col.key" style="font-size: 13px">
                {{ renderCell ? renderCell(row, col.key) : row[col.key] }}
              </td>
            </tr>
            <tr v-if="!previewRows.length">
              <td :colspan="columns.length + 2" class="empty-state" style="padding: 24px">
                暂无数据
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <!-- 步骤3: 导入完成 -->
    <template v-if="step === 'done'">
      <div class="done-card">
        <span style="font-size: 48px">✅</span>
        <span style="font-size: 16px; font-weight: 600; color: #16a34a; margin-top: 8px">{{ resultMsg }}</span>
        <button class="btn btn-primary" @click="reset">继续导入</button>
      </div>
    </template>
  </div>
</template>

<style scoped>
.excel-import {
  min-height: 200px;
}

.upload-zone {
  border: 2px dashed #d1d5db;
  border-radius: 12px;
  padding: 32px;
  text-align: center;
  cursor: pointer;
  transition: all 0.2s;
  background: #fafafa;
  position: relative;
}

.upload-zone:hover,
.upload-zone.drag-over {
  border-color: #6366f1;
  background: #eef2ff;
}

.file-input {
  position: absolute;
  inset: 0;
  opacity: 0;
  cursor: pointer;
}

.upload-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  color: #666;
  pointer-events: none;
}

.preview-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
  font-size: 14px;
  color: #555;
}

.preview-table-wrap {
  max-height: 400px;
  overflow-y: auto;
  border: 1px solid var(--border);
  border-radius: 8px;
}

.preview-table-wrap .data-table {
  margin-bottom: 0;
}

.preview-table-wrap :deep(td) {
  padding: 6px 8px !important;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.row-selected {
  background: #eef2ff !important;
}

.done-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 40px 24px;
}
</style>
