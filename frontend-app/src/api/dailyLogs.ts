import request from './request'
import type { ApiResponse } from './request'

export interface DailyLog {
  date: string
  focus_level: number
  fatigue_level: number
  daily_note: string
  added_errors_count: number
  reviewed_count: number
  created_at: string
}

export interface DailyLogForm {
  date: string
  focus_level: number
  fatigue_level: number
  daily_note?: string
  added_errors_count?: number
  reviewed_count?: number
}

export function getDailyLogs(
  params?: { start_date?: string; end_date?: string },
): Promise<ApiResponse<DailyLog[]>> {
  return request.get('/daily-logs/', { params })
}

export function getDailyLog(
  date: string,
): Promise<ApiResponse<DailyLog>> {
  return request.get(`/daily-logs/${date}`)
}

export function upsertDailyLog(
  data: DailyLogForm,
): Promise<ApiResponse<DailyLog>> {
  return request.post('/daily-logs/', data)
}
