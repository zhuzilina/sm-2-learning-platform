import type { AxiosResponse } from 'axios'
import axios from 'axios'

export interface ApiResponse<T> {
  code: number
  data: T
  msg?: string
  total?: number
}

const request = axios.create({
  baseURL: '/api',
  timeout: 15000,
  headers: { 'Content-Type': 'application/json' },
})

request.interceptors.response.use(
  (response: AxiosResponse<ApiResponse<unknown>>) => response.data,
  (error) => {
    const msg = error.response?.data?.msg || error.message || '请求失败'
    console.error('[API Error]', msg)
    return Promise.reject(new Error(msg))
  },
)

export default request
