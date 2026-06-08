import request from './request'
import type { ApiResponse } from './request'
import type { WrongQuestion } from './wrongQuestions'
import type { KnowledgePoint } from './knowledgePoints'
import type { DailyLog } from './dailyLogs'

export interface HotKp {
  name: string
  count: number
}

export interface CoOccurrence {
  kp_a: string
  kp_b: string
  count: number
}

export interface DailyTasksData {
  date: string
  due_review_count: number
  due_questions: WrongQuestion[]
  today_knowledge_points: KnowledgePoint[]
  target_kps: string[]
  hot_kps: HotKp[]
}

export interface WeeklyMetrics {
  reviewed_count: number
  new_knowledge_points: number
  total_knowledge_points: number
  completed_knowledge_points: number
  progress_percentage: number
}

export interface ErrorBook {
  book: string
  error_count: number
  detail: string
}

export interface WeeklySummaryData {
  period: { start: string; end: string }
  metrics: WeeklyMetrics
  error_books: ErrorBook[]
  hot_kps: HotKp[]
  top_co_occur: CoOccurrence[]
  daily_logs: DailyLog[]
}

export interface LlmPromptData {
  metrics: {
    新增错题数: number
    复习题数: number
    攻克知识点: number
  }
  error_books: string[]
  hot_knowledge_points: HotKp[]
  top_co_occurrence_pairs: CoOccurrence[]
  daily_logs: {
    date: string
    focus: number
    fatigue: number
    note: string
  }[]
}

export interface WeeklySummaryResponse {
  summary: WeeklySummaryData
  llm_prompt_data: LlmPromptData
}

export function getDailyTasks(): Promise<ApiResponse<DailyTasksData>> {
  return request.get('/reviews/daily-tasks')
}

export function getWeeklySummary(): Promise<
  ApiResponse<WeeklySummaryResponse>
> {
  return request.get('/reviews/weekly-summary')
}
