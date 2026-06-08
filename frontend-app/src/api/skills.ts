import request from './request'
import type { ApiResponse } from './request'

export interface Skill {
  id: number
  name: string
  created_at: string
}

export function getSkills(): Promise<ApiResponse<Skill[]>> {
  return request.get('/skills/')
}

export function getSkill(id: number): Promise<ApiResponse<Skill>> {
  return request.get(`/skills/${id}`)
}

export function createSkill(name: string): Promise<ApiResponse<Skill>> {
  return request.post('/skills/', { name })
}

export function updateSkill(id: number, name: string): Promise<ApiResponse<Skill>> {
  return request.put(`/skills/${id}`, { name })
}

export function deleteSkill(id: number): Promise<ApiResponse<null>> {
  return request.delete(`/skills/${id}`)
}

export function searchSkills(q: string): Promise<ApiResponse<{ id: number; name: string }[]>> {
  return request.get('/skills/search', { params: { q } })
}
