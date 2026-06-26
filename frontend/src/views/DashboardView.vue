<template>
  <div class="min-h-screen bg-gray-100">
    <!-- 页面标题 -->
    <header class="bg-white shadow-md">
      <div class="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
        <h1 class="text-3xl font-bold text-gray-900">可视化分析看板</h1>
        <p class="mt-2 text-sm text-gray-600">会计核算系统 - 财务全景可视化</p>
      </div>
    </header>

    <main class="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
      <!-- 期间选择器 -->
      <PeriodSelector
        :loading="loading"
        @query="handleQuery"
      />

      <!-- 加载状态 -->
      <div v-if="loading" class="flex justify-center py-12">
        <LoadingSpinner text="正在加载数据..." />
      </div>

      <!-- 错误提示 -->
      <div v-else-if="error" class="bg-red-50 border border-red-200 rounded-lg p-6">
        <p class="text-red-700">{{ error }}</p>
      </div>

      <!-- Dashboard 内容 -->
      <FinancialDashboard
        v-else-if="dashboardData"
        :dashboard-data="dashboardData"
        :balance-verified="balanceVerified"
      />

      <!-- 空状态 -->
      <div v-else class="text-center py-12 text-gray-500">
        请选择期间并点击查询按钮以查看财务数据
      </div>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useDashboardStore } from '@/stores/dashboard'
import PeriodSelector from '@/components/dashboard/PeriodSelector.vue'
import FinancialDashboard from '@/components/dashboard/FinancialDashboard.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'

const dashboardStore = useDashboardStore()

// 从 Store 获取状态
const loading = computed(() => dashboardStore.loading)
const error = computed(() => dashboardStore.error)
const dashboardData = computed(() => dashboardStore.dashboardData)
const balanceVerified = computed(() => dashboardStore.balanceVerified)

// 处理查询
const handleQuery = async (startPeriod: string, endPeriod: string) => {
  await dashboardStore.loadDashboardData(startPeriod, endPeriod)
}
</script>