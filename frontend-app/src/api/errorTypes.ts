import request from './request'
import type { ApiResponse } from './request'

export interface ErrorType {
  id: number
  name: string
  created_at: string
}

export function getErrorTypes(): Promise<ApiResponse<ErrorType[]>> {
  return request.get('/error-types/')
}

export function getErrorType(id: number): Promise<ApiResponse<ErrorType>> {
  return request.get(`/error-types/${id}`)
}

export function createErrorType(
  name: string,
): Promise<ApiResponse<ErrorType>> {
  return request.post('/error-types/', { name })
}

export function updateErrorType(
  id: number,
  name: string,
): Promise<ApiResponse<ErrorType>> {
  return request.put(`/error-types/${id}`, { name })
}

export function deleteErrorType(id: number): Promise<ApiResponse<null>> {
  return request.delete(`/error-types/${id}`)
}

export function searchErrorTypes(
  q: string,
): Promise<ApiResponse<{ id: number; name: string }[]>> {
  return request.get('/error-types/search', { params: { q } })
}
