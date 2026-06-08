import request from './request'
import type { ApiResponse } from './request'

export interface KnowledgePoint {
  id: number
  subject_id: number | null
  subject_name: string | null
  module_id: number | null
  module_name: string | null
  name: string
  weight: number
  status: string
  completed_at: string | null
}

export interface KnowledgePointForm {
  subject_id?: number | null
  module_id?: number | null
  name: string
  weight?: number
  status?: string
}

export interface ProgressData {
  total_knowledge_points: number
  completed_knowledge_points: number
  total_weight: number
  completed_weight: number
  progress_percentage: number
  remaining_actions: number
  score_progress?: {
    subjects: {
      subject_id: number
      subject_name: string
      target_score: number
      earned_score: number
      progress_percentage: number
    }[]
    total_target: number
    total_earned: number
    overall_progress: number
  }
}

export interface KnowledgePointFilters {
  subject_id?: string
  module_id?: string
  status?: string
}

export function getKnowledgePoints(
  params?: KnowledgePointFilters,
): Promise<ApiResponse<KnowledgePoint[]>> {
  return request.get('/knowledge-points/', { params })
}

export function getKnowledgePoint(
  id: number,
): Promise<ApiResponse<KnowledgePoint>> {
  return request.get(`/knowledge-points/${id}`)
}

export function createKnowledgePoint(
  data: KnowledgePointForm,
): Promise<ApiResponse<KnowledgePoint>> {
  return request.post('/knowledge-points/', data)
}

export function updateKnowledgePoint(
  id: number,
  data: Partial<KnowledgePointForm>,
): Promise<ApiResponse<KnowledgePoint>> {
  return request.put(`/knowledge-points/${id}`, data)
}

export function deleteKnowledgePoint(
  id: number,
): Promise<ApiResponse<null>> {
  return request.delete(`/knowledge-points/${id}`)
}

export function getKnowledgePointProgress(): Promise<
  ApiResponse<ProgressData>
> {
  return request.get('/knowledge-points/progress')
}

export function searchKnowledgePoints(
  q: string,
  subjectId?: number | null,
): Promise<ApiResponse<{ id: number; name: string; subject_name: string | null }[]>> {
  const params: Record<string, string | number> = { q }
  if (subjectId != null) params.subject_id = subjectId
  return request.get('/knowledge-points/search', { params })
}
