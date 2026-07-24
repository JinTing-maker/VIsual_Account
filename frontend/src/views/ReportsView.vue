<template>
  <div class="min-h-screen bg-gray-100">
    <!-- 页面标题 -->
    <header class="bg-white shadow-md">
      <div class="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
        <h1 class="text-3xl font-bold text-gray-900">会计报表</h1>
        <p class="mt-2 text-sm text-gray-600">会计核算系统 - 报表管理</p>
      </div>
    </header>

    <main class="max-w-7xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
      <!-- 控制栏 -->
      <div class="bg-white rounded-lg shadow-md p-6 mb-6">
        <div class="flex items-center justify-between">
          <div class="flex items-center space-x-6">
            <div class="flex items-center space-x-3">
              <label class="text-gray-700 font-medium text-sm">开始期间:</label>
              <el-date-picker
                v-model="startPeriod"
                type="month"
                placeholder="选择开始期间"
                format="YYYY.MM"
                value-format="YYYY-MM"
                :clearable="false"
                class="w-150px"
              />
            </div>

            <div class="flex items-center space-x-3">
              <label class="text-gray-700 font-medium text-sm">结束期间:</label>
              <el-date-picker
                v-model="endPeriod"
                type="month"
                placeholder="选择结束期间"
                format="YYYY.MM"
                value-format="YYYY-MM"
                :clearable="false"
                class="w-150px"
              />
            </div>
          </div>

          <div class="flex items-center space-x-3">
            <el-button
              type="primary"
              @click="handleQuery"
              :loading="loading"
              size="default"
            >
              {{ loading ? '查询中...' : '查询' }}
            </el-button>
            <el-button
              circle
              @click="showThresholdDialog = true"
            >
              <template #icon>
                <svg xmlns="http://www.w3.org/2000/svg" class="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                  <path fill-rule="evenodd" d="M11.49 3.17c-.38-1.56-2.6-1.56-2.98 0a1.532 1.532 0 01-2.286.948c-1.372-.836-2.942.734-2.106 2.106.54.886.061 2.042-.947 2.287-1.561.379-1.561 2.6 0 2.978a1.532 1.532 0 01.947 2.287c-.836 1.372.734 2.942 2.106 2.106a1.532 1.532 0 012.287.947c.379 1.561 2.6 1.561 2.978 0a1.533 1.533 0 012.287-.947c1.372.836 2.942-.734 2.106-2.106a1.533 1.533 0 01.947-2.287c1.561-.379 1.561-2.6 0-2.978a1.532 1.532 0 01-.947-2.287c.836-1.372-.734-2.942-2.106-2.106a1.532 1.532 0 01-2.287-.947zM10 13a3 3 0 100-6 3 3 0 000 6z" clip-rule="evenodd" />
                </svg>
              </template>
            </el-button>
          </div>
        </div>
      </div>

      <!-- Tabs 内容 -->
      <div class="bg-white rounded-lg shadow-md">
        <el-tabs v-model="activeTab" class="p-4">
          <el-tab-pane label="表格明细" name="table">
            <TableDetailView
              :start-period="startPeriod"
              :end-period="endPeriod"
            />
          </el-tab-pane>
          <el-tab-pane label="可视化看板" name="dashboard">
            <AdvancedDashboard
              :dashboard-data="dashboardDataV2"
              :kpi-data="kpiData"
              :thresholds="thresholds"
              :loading="loading"
              :error="dashboardStore.error"
              @retry="handleQuery"
            />
          </el-tab-pane>
        </el-tabs>
      </div>
    </main>

    <!-- 阈值配置对话框 -->
    <ThresholdDialog v-model="showThresholdDialog" @saved="handleThresholdSaved" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useDashboardStore } from '@/stores/dashboard'
import { useThresholdsStore } from '@/stores/thresholds'
import { calculateAllKPIs } from '@/composables/useKPICalculator'
import type { DashboardDataV2, KPIData } from '@/types/reports'
import type { ThresholdConfig } from '@/types/thresholds'
import TableDetailView from '@/components/reports/TableDetailView.vue'
import AdvancedDashboard from '@/components/reports/AdvancedDashboard.vue'
import ThresholdDialog from '@/components/reports/ThresholdDialog.vue'

const dashboardStore = useDashboardStore()
const thresholdsStore = useThresholdsStore()

// 期间选择
const currentDate = new Date()
const currentMonth = `${currentDate.getFullYear()}-${String(currentDate.getMonth() + 1).padStart(2, '0')}`

const startPeriod = ref<string>(currentMonth)
const endPeriod = ref<string>(currentMonth)

// 当前激活的 tab
const activeTab = ref('table')

// 阈值对话框
const showThresholdDialog = ref(false)

// 加载状态
const loading = computed(() => dashboardStore.loading)

// 转换 store 数据为 DashboardDataV2 格式（用于 AdvancedDashboard，不 fallback 到 mock）
const dashboardDataV2 = computed<DashboardDataV2>(() => {
  const data = dashboardStore.dashboardData
  if (!data) {
    return {
      period: '',
      assetStructure: [],
      liabilityEquityStructure: [],
      trendData: [],
      accountDetails: {},
      totalAssets: 0,
      totalLiabilities: 0,
      totalEquity: 0,
    }
  }
  return {
    period: data.period,
    assetStructure: data.assetStructure,
    liabilityEquityStructure: data.liabilityEquityStructure,
    trendData: data.trendData.map(t => ({
      period: t.category,
      openingBalance: t.openingAmount,
      closingBalance: t.closingAmount,
    })),
    accountDetails: (data as any).accountDetails || {},
    totalAssets: data.assetStructure.reduce((sum, item) => sum + item.amount, 0),
    totalLiabilities: data.liabilityEquityStructure
      .filter(item => item.category.includes('负债'))
      .reduce((sum, item) => sum + item.amount, 0),
    totalEquity: data.liabilityEquityStructure
      .filter(item => !item.category.includes('负债'))
      .reduce((sum, item) => sum + item.amount, 0),
  }
})

// KPI 数据
const kpiData = computed<KPIData>(() => {
  const d = dashboardDataV2.value
  const currentAssets = d.assetStructure.find(s => s.category.includes('流动'))?.amount ?? 0
  const currentLiabilities = d.liabilityEquityStructure.find(s => s.category.includes('流动负债'))?.amount ?? 0
  return calculateAllKPIs(
    d.totalAssets,
    d.totalLiabilities,
    d.totalEquity,
    currentAssets,
    currentLiabilities,
    0, // netProfit - not directly available from balance sheet
    d.totalEquity * 0.9, // prevEquity estimate
  )
})

// 阈值配置
const thresholds = computed<ThresholdConfig>(() => thresholdsStore.thresholds)

// 当开始期间变更后晚于结束期间时，自动将结束期间同步为开始期间
watch(startPeriod, (newVal) => {
  if (newVal && endPeriod.value && newVal > endPeriod.value) {
    endPeriod.value = newVal
  }
})

// 当结束期间变更后早于开始期间时，自动将开始期间同步为结束期间
watch(endPeriod, (newVal) => {
  if (newVal && startPeriod.value && newVal < startPeriod.value) {
    startPeriod.value = newVal
  }
})

// 查询处理（watch 已自动保证结束期间 ≥ 起始期间）
const handleQuery = async () => {
  if (startPeriod.value && endPeriod.value) {
    await dashboardStore.loadDashboardData(startPeriod.value, endPeriod.value)
  }
}

// 页面加载时自动查询当前月份数据
onMounted(() => {
  handleQuery()
})

// 阈值保存成功回调
const handleThresholdSaved = () => {
  showThresholdDialog.value = false
}
</script>

<style scoped>
.w-150px {
  width: 150px;
}
</style>
