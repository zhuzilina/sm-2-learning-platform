<script setup lang="ts">
import { onMounted, onBeforeUnmount } from 'vue'
import { useEditor, EditorContent, VueRenderer } from '@tiptap/vue-3'
import StarterKit from '@tiptap/starter-kit'
import Mention from '@tiptap/extension-mention'
import Paragraph from '@tiptap/extension-paragraph'
import tippy from 'tippy.js'
import 'tippy.js/dist/tippy.css'

import { searchKnowledgePoints } from '@/api/knowledgePoints'
import { searchSkills, createSkill } from '@/api/skills'
import { searchErrorTypes, createErrorType } from '@/api/errorTypes'
import { searchBooks } from '@/api/books'
import MentionList from './MentionList.vue'
import NumberHighlight from './NumberHighlight'

const props = withDefaults(defineProps<{
  flat?: boolean
}>(), {
  flat: false,
})

// ── 自定义段落（支持 indent 属性） ──
const IndentParagraph = Paragraph.extend({
  name: 'paragraph',

  addAttributes() {
    return {
      indent: {
        default: null,
        parseHTML: (el) => {
          const val = el.getAttribute('data-indent')
          return val ? parseInt(val, 10) : null
        },
        renderHTML: (attrs) => {
          if (!attrs.indent) return {}
          return {
            'data-indent': attrs.indent,
            style: `padding-left: ${attrs.indent * 24}px`,
          }
        },
      },
    }
  },

  addKeyboardShortcuts() {
    return {
      Enter: () => {
        const { selection } = this.editor.state
        // 如果有缩进级别，回车继承缩进
        const indent = selection.$from.parent.attrs.indent
        if (indent) {
          this.editor
            .chain()
            .splitBlock()
            .updateAttributes('paragraph', { indent })
            .run()
          return true
        }
        return false
      },
      Backspace: () => {
        const { selection } = this.editor.state
        const { $from } = selection
        // 光标在缩进段落开头时，退格先删除缩进
        if ($from.parent.attrs.indent && $from.parentOffset === 0) {
          this.editor
            .chain()
            .updateAttributes('paragraph', { indent: null })
            .run()
          return true
        }
        return false
      },
    }
  },
})

// ── Mention 渲染工厂 ──
function createMentionRenderer() {
  let component: VueRenderer | null = null
  let popup: any = null

  return {
    onStart: (props: any) => {
      component = new VueRenderer(MentionList, {
        props: {
          items: props.items,
          command: (item: { id: number; label: string; subjectId?: number }) => {
            props.command({ id: item.id, label: item.label, subjectId: item.subjectId })
          },
        },
        editor: props.editor,
      })

      popup = tippy('body', {
        getReferenceClientRect: props.clientRect,
        appendTo: () => document.body,
        content: component!.element,
        showOnCreate: true,
        interactive: true,
        trigger: 'manual',
        placement: 'bottom-start',
      })
    },

    onUpdate: (props: any) => {
      component?.updateProps(props)
      if (popup?.[0]) {
        popup[0].setProps({ getReferenceClientRect: props.clientRect })
      }
    },

    onKeyDown: (props: any) => {
      if (props.event.key === 'Escape') {
        popup?.[0]?.hide()
        return true
      }
      return component?.ref?.onKeyDown(props) ?? false
    },

    onExit: () => {
      popup?.[0]?.destroy()
      component?.destroy()
    },
  }
}

// ── 查找光标上方最近的书籍标签科目ID ──
function findNearestBookSubjectId(editor: any): number | null {
  const { doc, selection } = editor.state
  const resolved = doc.resolve(selection.$from.pos)
  // 当前段落的起始位置（depth=1 为 paragraph 层级）
  const paragraphStart = resolved.before(1)
  if (paragraphStart == null || paragraphStart <= 0) return null

  let lastSubjectId: number | null = null
  doc.nodesBetween(0, paragraphStart, (node: any) => {
    if (node.type.name === 'paragraph') {
      node.content.forEach((child: any) => {
        if (child.type.name === 'bookMention' && child.attrs.subjectId != null) {
          lastSubjectId = child.attrs.subjectId
        }
      })
    }
  })
  return lastSubjectId
}

// ── Mention 扩展工厂 ──
function createMentionExtension({
  char,
  extensionName,
  className,
  searchFn,
  commandFn,
  useContextBook,
  extraAttrs,
  createFn,
}: {
  char: string
  extensionName: string
  className: string
  searchFn: (q: string, ...args: any[]) => Promise<any>
  commandFn?: (props: { editor: any; range: any; props: any }) => void
  useContextBook?: boolean
  extraAttrs?: Record<string, { default: any }>
  createFn?: (name: string) => Promise<any>
}) {
  const BaseMention = Mention.extend({
    name: extensionName,
    addAttributes() {
      const parent = this.parent?.() ?? {}
      if (!extraAttrs) return parent
      return { ...parent, ...extraAttrs }
    },
  })
  return BaseMention.configure({
    HTMLAttributes: { class: className },
    suggestion: {
      char,
      allowSpaces: false,
      items: async ({ query, editor }: { query: string; editor: any }) => {
        try {
          const subjectId = useContextBook ? findNearestBookSubjectId(editor) : undefined
          const res = await searchFn(query, subjectId ?? undefined)
          const items = res.data || []
          // 无精确匹配且可自动创建 → 添加"创建"选项
          if (query && createFn && !items.some(i => i.name === query)) {
            items.push({ id: -1, name: query, _isCreate: true })
          }
          return items
        } catch {
          return []
        }
      },
      render: createMentionRenderer,
      command: commandFn
        ? commandFn
        : async ({ editor, range, props }: { editor: any; range: any; props: any }) => {
            let targetId = props.id
            let targetLabel = props.label
            // id === -1 → 自动创建新实体
            if (targetId === -1 && createFn) {
              try {
                const res = await createFn(targetLabel)
                targetId = res.data.id
                targetLabel = res.data.name
              } catch {
                return
              }
            }
            editor
              .chain()
              .focus()
              .insertContentAt(range, [
                { type: extensionName, attrs: { id: targetId, label: targetLabel } },
                { type: 'text', text: ' ' },
              ])
              .run()
          },
    },
  })
}

// ── 创建编辑器 ──
const editor = useEditor({
  content: '',
  extensions: [
    StarterKit.configure({
      paragraph: false, // 使用自定义段落
    }),
    IndentParagraph,
    NumberHighlight,
    createMentionExtension({
      char: '@',
      extensionName: 'knowledgeMention',
      className: 'mention-knowledge',
      searchFn: searchKnowledgePoints,
      useContextBook: true,
    }),
    createMentionExtension({
      char: '#',
      extensionName: 'skillMention',
      className: 'mention-skill',
      searchFn: searchSkills,
      createFn: async (name: string) => createSkill(name),
    }),
    createMentionExtension({
      char: '*',
      extensionName: 'errorTypeMention',
      className: 'mention-error-type',
      searchFn: searchErrorTypes,
      createFn: async (name: string) => createErrorType(name),
    }),
    createMentionExtension({
      char: '+',
      extensionName: 'bookMention',
      className: 'mention-book',
      searchFn: searchBooks,
      extraAttrs: { subjectId: { default: null } },
      commandFn: ({ editor, range, props }) => {
        editor
          .chain()
          .focus()
          .insertContentAt(range, [
            {
              type: 'bookMention',
              attrs: { id: props.id, label: props.label, subjectId: props.subjectId },
            },
            { type: 'paragraph', attrs: { indent: 1 } },
          ])
          .run()
      },
    }),
  ],
  editorProps: {
    attributes: {
      class: 'tiptap-editor',
      placeholder: '输入错题笔记… @知识点 #技巧 *错误类型 +书名',
    },
  },
})

// ── 自动获得焦点 ──
onMounted(() => {
  setTimeout(() => {
    focus()
  }, 100)
})

onBeforeUnmount(() => {
  editor.value?.destroy()
})

// ── 暴露方法（防御性调用，编辑器可能未就绪） ──
function getJSON() {
  try {
    return editor.value?.getJSON() ?? null
  } catch {
    return null
  }
}

function clearContent() {
  try {
    editor.value?.commands.clearContent()
  } catch {
    // editor not ready
  }
}

function focus() {
  try {
    editor.value?.commands.focus()
  } catch {
    // editor not ready
  }
}

function insertText(text: string) {
  try {
    editor.value?.commands.focus()
    editor.value?.commands.insertContent(text)
  } catch {
    // editor not ready
  }
}

defineExpose({ editor, getJSON, clearContent, focus, insertText })
</script>

<template>
  <div
    :class="['editor-wrapper', { 'editor-flat': flat }]"
    @click="editor?.commands.focus()"
  >
    <EditorContent :editor="editor" class="editor-content" />
  </div>
</template>

<style scoped>
.editor-wrapper {
  border: 1px solid #d1d5db;
  border-radius: 8px;
  background: #fff;
  transition: border-color 0.2s;
  cursor: text;
}

.editor-wrapper.editor-flat {
  border-radius: 0;
  border-left: none;
  border-right: none;
}

.editor-wrapper:focus-within {
  border-color: #6366f1;
  box-shadow: 0 0 0 2px rgba(99, 102, 241, 0.15);
}

.editor-flat:focus-within {
  box-shadow: none;
  border-color: #6366f1;
}

.editor-content {
  padding: 12px 16px;
}

.editor-content :deep(.ProseMirror) {
  min-height: 280px;
  outline: none;
}
</style>

<style>
/* ── 全局样式（非 scoped，因为 Tiptap 生成的 DOM 不在 scoped 范围内） ── */
.tiptap-editor {
  outline: none;
  min-height: 120px;
  font-size: 14px;
  line-height: 1.7;
  color: #374151;
}

.tiptap-editor p {
  margin: 4px 0;
}

.tiptap-editor p.is-editor-empty:first-child::before {
  content: attr(placeholder);
  float: left;
  color: #9ca3af;
  pointer-events: none;
  height: 0;
}

/* ── Mention Chip 样式 ── */
.mention-knowledge {
  display: inline;
  background: #eef2ff;
  color: #6366f1;
  border-radius: 4px;
  padding: 2px 6px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
}

.mention-skill {
  display: inline;
  background: #fffbeb;
  color: #f59e0b;
  border-radius: 4px;
  padding: 2px 6px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
}

.mention-error-type {
  display: inline;
  background: #fef2f2;
  color: #ef4444;
  border-radius: 4px;
  padding: 2px 6px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
}

.mention-book {
  display: inline;
  background: #eff6ff;
  color: #3b82f6;
  border-radius: 4px;
  padding: 2px 6px;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  white-space: nowrap;
}

/* ── 数字高亮 ── */
.hl-page {
  background: #dbeafe;
  color: #2563eb;
  border-radius: 3px;
  padding: 1px 4px;
  font-weight: 600;
}

.hl-question {
  background: #d1fae5;
  color: #059669;
  border-radius: 3px;
  padding: 1px 4px;
  font-weight: 600;
}
</style>
