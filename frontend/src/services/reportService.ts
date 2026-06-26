import apiClient from './apiClient'
import { generateMockDashboardData } from './mockDataService'
import type { DashboardData } from '@/types/dashboard'

/**
 * 获取 Dashboard 数据
 * 优先调用真实 API,失败则返回 Mock 数据
 */
export async function fetchDashboardData(startPeriod: string, endPeriod: string): Promise<DashboardData> {
  try {
    // 尝试调用真实 API
    const data: any = await apiClient.get('/dashboard', { 
      params: { 
        start_period: startPeriod, 
        end_period: endPeriod 
      } 
    })
    return data as DashboardData
  } catch (error) {
    console.warn('后端 API 未响应,使用 Mock 数据:', error)
    // 如果失败,返回 Mock 数据(使用结束期间作为期间标识)
    return generateMockDashboardData(endPeriod)
  }
}