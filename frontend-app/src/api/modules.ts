import request from './request'
import type { ApiResponse } from './request'

export interface Module {
  id: number
  name: string
  subject_id: number
  subject_name: string | null
  created_at: string
}

export function getModules(
  subjectId?: number,
): Promise<ApiResponse<Module[]>> {
  const params: Record<string, string> = {}
  if (subjectId !== undefined) params.subject_id = String(subjectId)
  return request.get('/modules/', { params })
}

export function getModule(id: number): Promise<ApiResponse<Module>> {
  return request.get(`/modules/${id}`)
}

export function createModule(
  name: string,
  subjectId: number,
): Promise<ApiResponse<Module>> {
  return request.post('/modules/', { name, subject_id: subjectId })
}

export function updateModule(
  id: number,
  name: string,
): Promise<ApiResponse<Module>> {
  return request.put(`/modules/${id}`, { name })
}

export function deleteModule(id: number): Promise<ApiResponse<null>> {
  return request.delete(`/modules/${id}`)
}
