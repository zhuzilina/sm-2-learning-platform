import request from './request'
import type { ApiResponse } from './request'

export interface WrongQuestion {
  id: number
  book_id: number | null
  book_name: string | null
  page_number: number
  question_no: string
  kp_ids: number[]
  kp_names: string[]
  et_ids: number[]
  et_names: string[]
  skill_ids: number[]
  skill_names: string[]
  next_review: string
  created_at: string
  ef: number
  interval: number
  n: number
  last_feedback: string | null
}

export interface WrongQuestionForm {
  book_id?: number | null
  page_number?: number | null
  question_no: string
  kp_ids?: number[]
  et_ids?: number[]
  skill_ids?: number[]
}

export interface WrongQuestionFilters {
  kp_ids?: string
  book_name?: string
  due_only?: string
}

export interface ReviewResult {
  feedback: string
  new_ef: number
  new_interval: number
  new_n: number
  next_review: string
}

export function getWrongQuestions(
  params?: WrongQuestionFilters,
): Promise<ApiResponse<WrongQuestion[]>> {
  return request.get('/wrong-questions/', { params })
}

export function getWrongQuestion(
  id: number,
): Promise<ApiResponse<WrongQuestion>> {
  return request.get(`/wrong-questions/${id}`)
}

export function createWrongQuestion(
  data: WrongQuestionForm,
): Promise<ApiResponse<WrongQuestion>> {
  return request.post('/wrong-questions/', data)
}

export function updateWrongQuestion(
  id: number,
  data: Partial<WrongQuestionForm> & { kp_ids?: number[] },
): Promise<ApiResponse<WrongQuestion>> {
  return request.put(`/wrong-questions/${id}`, data)
}

export function deleteWrongQuestion(
  id: number,
): Promise<ApiResponse<null>> {
  return request.delete(`/wrong-questions/${id}`)
}

export function reviewWrongQuestion(
  id: number,
  feedback: 'mastered' | 'hesitated' | 'failed',
): Promise<ApiResponse<ReviewResult>> {
  return request.post(`/wrong-questions/${id}/review`, { feedback })
}

export function getDueQuestions(): Promise<
  ApiResponse<WrongQuestion[]>
> {
  return request.get('/wrong-questions/due')
}

export function batchCreateWrongQuestions(
  questions: WrongQuestionForm[],
): Promise<ApiResponse<{ created: number; errors: { index: number; msg: string }[] }>> {
  return request.post('/wrong-questions/batch', { questions })
}
