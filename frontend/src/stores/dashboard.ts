import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { fetchDashboardData } from '@/services/reportService'
import type { DashboardData } from '@/types/dashboard'

export const useDashboardStore = defineStore('dashboard', () => {
  // State
  const loading = ref(false)
  const error = ref<string | null>(null)
  const period = ref<string>('')
  const dashboardData = ref<DashboardData | null>(null)

  // Computed: 验证会计恒等式
  const balanceVerified = computed(() => {
    if (!dashboardData.value) return false

    const totalAssets = dashboardData.value.assetStructure.reduce((sum, item) => sum + item.amount, 0)
    const totalLiabilitiesEquity = dashboardData.value.liabilityEquityStructure.reduce((sum, item) => sum + item.amount, 0)

    return totalAssets === totalLiabilitiesEquity
  })

  // Actions
  async function loadDashboardData(startPeriod: string, endPeriod: string) {
    loading.value = true
    error.value = null

    try {
      const data = await fetchDashboardData(startPeriod, endPeriod)
      period.value = `${startPeriod}-${endPeriod}`
      dashboardData.value = data
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载数据失败'
      console.error('加载 Dashboard 数据失败:', err)
    } finally {
      loading.value = false
    }
  }

  return {
    // State
    loading,
    error,
    period,
    dashboardData,
    // Computed
    balanceVerified,
    // Actions
    loadDashboardData
  }
})