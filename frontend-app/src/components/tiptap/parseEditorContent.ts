import type { WrongQuestionForm } from '@/api/wrongQuestions'

/**
 * 将 Tiptap JSON 解析为 WrongQuestionForm[] 结构
 *
 * 解析规则:
 * 1. 遍历 doc.content 中的 paragraph 节点
 * 2. bookMention 节点设置当前 book 上下文
 * 3. indent=1 的段落生成一条错题记录
 * 4. 提取 text 节点 → question_no（第一个 text run），提取数字 → page_number
 * 5. 提取 knowledgeMention → kp_ids
 * 6. 提取 skillMention → skill_ids
 * 7. 提取 errorTypeMention → et_ids
 */
export function parseEditorContent(json: any): WrongQuestionForm[] {
  const results: WrongQuestionForm[] = []
  let currentBookId: number | null = null

  if (!json?.content || !Array.isArray(json.content)) {
    return results
  }

  for (const paragraph of json.content) {
    if (paragraph.type !== 'paragraph') continue

    const indent = paragraph.attrs?.indent ?? null
    const content = paragraph.content ?? []

    // Check for book mention (sets book context)
    const bookMention = content.find((n: any) => n.type === 'bookMention')
    if (bookMention) {
      currentBookId = bookMention.attrs?.id ?? null
      // Non-indented bookMention paragraphs just set context, skip generating a record
      if (!indent) continue
    }

    // Only process indented paragraphs as wrong question entries
    if (!indent || currentBookId === null) continue
    if (!content.length) continue

    // Extract text runs & mention IDs
    let fullText = ''
    const kpIds: number[] = []
    const skillIds: number[] = []
    const etIds: number[] = []
    let firstMentionIndex = -1

    for (const node of content) {
      if (node.type === 'text') {
        fullText += node.text || ''
      } else if (node.type === 'knowledgeMention') {
        if (firstMentionIndex < 0) firstMentionIndex = fullText.length
        if (node.attrs?.id != null) kpIds.push(node.attrs.id)
      } else if (node.type === 'skillMention') {
        if (firstMentionIndex < 0) firstMentionIndex = fullText.length
        if (node.attrs?.id != null) skillIds.push(node.attrs.id)
      } else if (node.type === 'errorTypeMention') {
        if (firstMentionIndex < 0) firstMentionIndex = fullText.length
        if (node.attrs?.id != null) etIds.push(node.attrs.id)
      }
    }

    const trimmedText = fullText.trim()
    if (!trimmedText) continue

    // Extract page_number: find first number sequence in the leading text
    const pageMatch = trimmedText.match(/(\d+)/)
    const pageNumber = pageMatch ? parseInt(pageMatch[1], 10) : null

    // question_no: everything before the first mention
    const questionNo =
      firstMentionIndex >= 0
        ? trimmedText.substring(0, firstMentionIndex).trim()
        : trimmedText

    results.push({
      book_id: currentBookId,
      page_number: pageNumber,
      question_no: questionNo || trimmedText,
      kp_ids: kpIds,
      skill_ids: skillIds,
      et_ids: etIds,
    })
  }

  return results
}
