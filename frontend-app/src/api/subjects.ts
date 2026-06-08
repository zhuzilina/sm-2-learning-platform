import request from './request'
import type { ApiResponse } from './request'

export interface Subject {
  id: number
  name: string
  target_score: number
  created_at: string
}

export interface SubjectForm {
  name: string
  target_score?: number
}

export interface KpScoreDetail {
  kp_id: number
  kp_name: string
  weight: number
  wq_count: number
  mastered_count: number
  mastery: number
  question_proportion: number
  effective_weight: number
  score_share: number
  earned: number
}

export interface SubjectScoreProgress {
  subject_id: number
  subject_name: string
  target_score: number
  earned_score: number
  progress_percentage: number
  kp_details: KpScoreDetail[]
}

export interface OverallScoreProgress {
  subjects: SubjectScoreProgress[]
  total_target: number
  total_earned: number
  overall_progress: number
}

export function getSubjects(): Promise<ApiResponse<Subject[]>> {
  return request.get('/subjects/')
}

export function getSubject(id: number): Promise<ApiResponse<Subject>> {
  return request.get(`/subjects/${id}`)
}

export function createSubject(
  data: SubjectForm,
): Promise<ApiResponse<Subject>> {
  return request.post('/subjects/', data)
}

export function updateSubject(
  id: number,
  data: Partial<SubjectForm>,
): Promise<ApiResponse<Subject>> {
  return request.put(`/subjects/${id}`, data)
}

export function deleteSubject(id: number): Promise<ApiResponse<null>> {
  return request.delete(`/subjects/${id}`)
}

export function getScoreProgress(): Promise<ApiResponse<OverallScoreProgress>> {
  return request.get('/subjects/score-progress')
}

export function getSubjectScoreProgress(
  id: number,
): Promise<ApiResponse<SubjectScoreProgress>> {
  return request.get(`/subjects/${id}/score-progress`)
}
