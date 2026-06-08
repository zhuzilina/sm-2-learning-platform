import { Extension } from '@tiptap/core'
import { Plugin, PluginKey } from '@tiptap/pm/state'
import { Decoration, DecorationSet } from '@tiptap/pm/view'

/**
 * 数字高亮扩展
 *
 * 在缩进段落（错题条目）中，自动高亮：
 * - 第一个数字 → 页号（蓝色）
 * - 第二个数字 → 题号（绿色）
 *
 * 纯视觉装饰，不改动底层文本内容。
 */
const NumberHighlight = Extension.create({
  name: 'numberHighlight',

  addProseMirrorPlugins() {
    const plugin = new Plugin({
      key: new PluginKey('numberHighlight'),

      state: {
        init(_, state) {
          return buildDecorations(state.doc)
        },
        apply(tr, set, _oldState, newState) {
          if (tr.docChanged) {
            return buildDecorations(newState.doc)
          }
          return set.map(tr.mapping, tr.doc)
        },
      },

      props: {
        decorations(state) {
          return plugin.getState(state)
        },
      },
    })

    return [plugin]
  },
})

function buildDecorations(doc: any): DecorationSet {
  const decorations: Decoration[] = []

  doc.descendants((node: any, pos: number) => {
    // 仅处理缩进的段落
    if (node.type.name !== 'paragraph' || !node.attrs.indent) return

    const text = node.textContent
    if (!text) return

    let numberIndex = 0
    const regex = /(\d+)/g
    let match: RegExpExecArray | null

    while ((match = regex.exec(text)) !== null) {
      const from = pos + 1 + match.index
      const to = from + match[0].length
      const className = numberIndex === 0 ? 'hl-page' : numberIndex === 1 ? 'hl-question' : ''
      if (className) {
        decorations.push(Decoration.inline(from, to, { class: className }))
      }
      numberIndex++
    }
  })

  return DecorationSet.create(doc, decorations)
}

export default NumberHighlight
