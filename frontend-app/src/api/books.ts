import request from './request'
import type { ApiResponse } from './request'

export interface Book {
  id: number
  name: string
  subject_id: number | null
  subject_name: string | null
  created_at: string
}

export function getBooks(): Promise<ApiResponse<Book[]>> {
  return request.get('/books/')
}

export function getBook(id: number): Promise<ApiResponse<Book>> {
  return request.get(`/books/${id}`)
}

export function createBook(data: { name: string; subject_id?: number | null }): Promise<ApiResponse<Book>> {
  return request.post('/books/', data)
}

export function updateBook(id: number, data: { name?: string; subject_id?: number | null }): Promise<ApiResponse<Book>> {
  return request.put(`/books/${id}`, data)
}

export function deleteBook(id: number): Promise<ApiResponse<null>> {
  return request.delete(`/books/${id}`)
}

export function searchBooks(
  q: string,
): Promise<ApiResponse<{ id: number; name: string; subject_id: number | null }[]>> {
  return request.get('/books/search', { params: { q } })
}
