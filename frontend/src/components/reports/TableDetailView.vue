<template>
  <div class="table-detail-view">
    <!-- Error State -->
    <div v-if="error" class="flex flex-col items-center justify-center py-16 bg-white rounded-lg shadow">
      <div class="w-16 h-16 mb-4 rounded-full bg-red-100 flex items-center justify-center">
        <span class="text-red-500 text-2xl font-bold">!</span>
      </div>
      <p class="text-gray-700 text-lg mb-2">数据加载失败</p>
      <p class="text-gray-500 text-sm mb-6">{{ error }}</p>
      <el-button type="primary" @click="retryLoad">重新加载</el-button>
    </div>

    <!-- Loading State -->
    <div v-else-if="loading" class="bg-white rounded-lg shadow p-6">
      <el-skeleton :rows="8" animated />
    </div>

    <!-- Empty State -->
    <div v-else-if="isEmpty" class="bg-white rounded-lg shadow">
      <div class="text-center py-12">
        <svg class="mx-auto h-16 w-16 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="1.5" d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
        </svg>
        <p class="mt-4 text-gray-500 text-lg">该期间暂无凭证数据</p>
        <p class="mt-2 text-gray-400 text-sm">请先在凭证管理中录入并记账凭证，或选择其他期间查看</p>
      </div>
    </div>

    <!-- Tabbed Content -->
    <div v-else class="bg-white rounded-lg shadow">
      <el-tabs v-model="activeTab" type="card" class="report-tabs">
        <!-- Tab 1: 科目余额表 -->
        <el-tab-pane label="科目余额表" name="trialBalance">
          <div class="p-4">
            <el-table
              :data="trialBalanceData"
              row-key="id"
              stripe
              border
              lazy
              :load="loadTrialBalanceChildren"
              :tree-props="{ children: 'children', hasChildren: 'hasChildren' }"
              :default-expand-all="false"
              max-height="600"
              size="small"
              class="report-table"
            >
              <el-table-column prop="code" label="科目编码" width="120" />
              <el-table-column prop="name" label="科目名称" min-width="200" />
              <el-table-column prop="direction" label="方向" width="80" align="center" />
              <el-table-column label="期初借方" width="140" align="right">
                <template #default="{ row }">
                  <span :class="getAmountClass(row.openingDebit)">{{ formatAmount(row.openingDebit) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="期初贷方" width="140" align="right">
                <template #default="{ row }">
                  <span :class="getAmountClass(row.openingCredit)">{{ formatAmount(row.openingCredit) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="本期借方" width="140" align="right">
                <template #default="{ row }">
                  <span :class="getAmountClass(row.currentDebit)">{{ formatAmount(row.currentDebit) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="本期贷方" width="140" align="right">
                <template #default="{ row }">
                  <span :class="getAmountClass(row.currentCredit)">{{ formatAmount(row.currentCredit) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="期末借方" width="140" align="right">
                <template #default="{ row }">
                  <span :class="getAmountClass(row.closingDebit)">{{ formatAmount(row.closingDebit) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="期末贷方" width="140" align="right">
                <template #default="{ row }">
                  <span :class="getAmountClass(row.closingCredit)">{{ formatAmount(row.closingCredit) }}</span>
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-tab-pane>

        <!-- Tab 2: 资产负债表 -->
        <el-tab-pane label="资产负债表" name="balanceSheet">
          <div class="p-4">
            <!-- Balance Verification -->
            <div class="mb-4 flex flex-wrap items-center gap-3 p-3 bg-gray-50 rounded-lg border border-gray-200">
              <span class="text-sm font-medium text-gray-700">会计恒等式验证：</span>
              <el-tag v-if="balanceVerified" type="success" effect="dark">
                资产 = 负债 + 所有者权益（平衡）
              </el-tag>
              <el-tag v-else type="danger" effect="dark">
                资产 ≠ 负债 + 所有者权益（不平衡）
              </el-tag>
              <span class="text-sm text-gray-500 ml-auto">
                资产总计：<span class="font-mono font-medium">{{ formatAmount(totalAssets) }}</span>
              </span>
              <span class="text-sm text-gray-500">
                负债及权益总计：<span class="font-mono font-medium">{{ formatAmount(totalLiabilitiesEquity) }}</span>
              </span>
            </div>

            <div class="grid grid-cols-2 gap-4">
              <!-- Assets Panel -->
              <div>
                <h3 class="text-base font-bold text-blue-700 mb-2 pb-2 border-b-2 border-blue-500">资产</h3>
                <el-table
                  :data="bsAssets"
                  stripe
                  border
                  :row-class-name="getBSRowClass"
                  max-height="500"
                  size="small"
                  class="report-table"
                >
                  <el-table-column prop="code" label="项目编码" width="100" />
                  <el-table-column prop="name" label="项目名称" min-width="160" />
                  <el-table-column label="期末金额" width="130" align="right">
                    <template #default="{ row }">
                      <span :class="getAmountClass(row.closingAmount)">{{ formatAmount(row.closingAmount) }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="期初金额" width="130" align="right">
                    <template #default="{ row }">
                      <span :class="getAmountClass(row.openingAmount)">{{ formatAmount(row.openingAmount) }}</span>
                    </template>
                  </el-table-column>
                </el-table>
              </div>

              <!-- Liabilities & Equity Panel -->
              <div>
                <h3 class="text-base font-bold text-red-700 mb-2 pb-2 border-b-2 border-red-500">负债及所有者权益</h3>
                <el-table
                  :data="bsLiabilitiesEquity"
                  stripe
                  border
                  :row-class-name="getBSRowClass"
                  max-height="500"
                  size="small"
                  class="report-table"
                >
                  <el-table-column prop="code" label="项目编码" width="100" />
                  <el-table-column prop="name" label="项目名称" min-width="160" />
                  <el-table-column label="期末金额" width="130" align="right">
                    <template #default="{ row }">
                      <span :class="getAmountClass(row.closingAmount)">{{ formatAmount(row.closingAmount) }}</span>
                    </template>
                  </el-table-column>
                  <el-table-column label="期初金额" width="130" align="right">
                    <template #default="{ row }">
                      <span :class="getAmountClass(row.openingAmount)">{{ formatAmount(row.openingAmount) }}</span>
                    </template>
                  </el-table-column>
                </el-table>
              </div>
            </div>
          </div>
        </el-tab-pane>

        <!-- Tab 3: 利润表 -->
        <el-tab-pane label="利润表" name="incomeStatement">
          <div class="p-4">
            <el-table
              :data="incomeStatementData"
              stripe
              border
              :row-class-name="getISRowClass"
              max-height="500"
              size="small"
              class="report-table"
            >
              <el-table-column prop="code" label="项目编码" width="120" />
              <el-table-column prop="name" label="项目名称" min-width="260" />
              <el-table-column label="本期金额" width="160" align="right">
                <template #default="{ row }">
                  <span :class="getAmountClass(row.currentAmount)">{{ formatAmount(row.currentAmount) }}</span>
                </template>
              </el-table-column>
              <el-table-column label="上期金额" width="160" align="right">
                <template #default="{ row }">
                  <span :class="getAmountClass(row.previousAmount)">{{ formatAmount(row.previousAmount) }}</span>
                </template>
              </el-table-column>
            </el-table>

            <!-- Key Profit Indicators -->
            <div v-if="profitIndicators.length > 0" class="mt-6">
              <h4 class="text-sm font-medium text-gray-600 mb-3">关键利润指标</h4>
              <div class="grid grid-cols-4 gap-4">
                <div
                  v-for="indicator in profitIndicators"
                  :key="indicator.label"
                  class="rounded-lg p-4 text-center border"
                  :class="indicator.value >= 0 ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'"
                >
                  <p class="text-sm text-gray-500 mb-1">{{ indicator.label }}</p>
                  <p
                    class="text-xl font-bold font-mono"
                    :class="indicator.value >= 0 ? 'text-green-600' : 'text-red-600'"
                  >
                    {{ formatAmount(indicator.value) }}
                  </p>
                </div>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, computed } from 'vue'
import { ElMessage } from 'element-plus'
import apiClient from '@/services/apiClient'

// ─── Type Definitions ───────────────────────────────────────────────

interface TrialBalanceItem {
  id: number
  code: string
  name: string
  direction: string
  openingDebit: number
  openingCredit: number
  currentDebit: number
  currentCredit: number
  closingDebit: number
  closingCredit: number
  hasChildren: boolean
  children?: TrialBalanceItem[]
}

interface BSItem {
  id: number
  code: string
  name: string
  closingAmount: number
  openingAmount: number
  isSubtotal?: boolean
  isTotal?: boolean
}

interface BalanceSheetResponse {
  assets: BSItem[]
  liabilitiesEquity: BSItem[]
  totalAssets?: number
  totalLiabilitiesEquity?: number
}

interface ISItem {
  id: number
  code: string
  name: string
  currentAmount: number
  previousAmount: number
  isKeyIndicator?: boolean
}

// ─── Props ───────────────────────────────────────────────────────────

const props = defineProps<{
  startPeriod: string
  endPeriod: string
}>()

// ─── State ───────────────────────────────────────────────────────────

const loading = ref(true)
const error = ref<string | null>(null)
const activeTab = ref('trialBalance')
const trialBalanceData = ref<TrialBalanceItem[]>([])
const bsData = ref<BalanceSheetResponse | null>(null)
const incomeStatementData = ref<ISItem[]>([])

// ─── Computed ────────────────────────────────────────────────────────

const bsAssets = computed(() => bsData.value?.assets ?? [])
const bsLiabilitiesEquity = computed(() => bsData.value?.liabilitiesEquity ?? [])

const totalAssets = computed(() => {
  if (bsData.value?.totalAssets !== undefined) return bsData.value.totalAssets
  return bsAssets.value
    .filter(i => !i.isSubtotal && !i.isTotal)
    .reduce((sum, i) => sum + i.closingAmount, 0)
})

const totalLiabilitiesEquity = computed(() => {
  if (bsData.value?.totalLiabilitiesEquity !== undefined) return bsData.value.totalLiabilitiesEquity
  return bsLiabilitiesEquity.value
    .filter(i => !i.isSubtotal && !i.isTotal)
    .reduce((sum, i) => sum + i.closingAmount, 0)
})

const balanceVerified = computed(() => {
  if (totalAssets.value === 0 && totalLiabilitiesEquity.value === 0) return true
  return Math.abs(totalAssets.value - totalLiabilitiesEquity.value) < 0.01
})

const profitIndicators = computed(() => {
  return incomeStatementData.value
    .filter(item => item.isKeyIndicator)
    .map(item => ({ label: item.name, value: item.currentAmount }))
})

const isEmpty = computed(() => {
  if (loading.value) return false
  const trialEmpty = trialBalanceData.value.length === 0
  const bsEmpty = !bsData.value ||
    (bsData.value.assets.length === 0 && bsData.value.liabilitiesEquity.length === 0)
  const isEmpty = incomeStatementData.value.length === 0
  return trialEmpty && bsEmpty && isEmpty
})

// ─── Formatting Helpers ──────────────────────────────────────────────

const formatAmount = (amount: number | null | undefined): string => {
  if (amount === 0 || amount === undefined || amount === null) return '-'
  const abs = Math.abs(amount).toLocaleString('zh-CN', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2
  })
  return amount < 0 ? `(${abs})` : abs
}

const getAmountClass = (amount: number | null | undefined): string => {
  if (amount === undefined || amount === null) return 'text-gray-400'
  if (amount < 0) return 'amount-negative'
  return 'amount-normal'
}

// ─── Row Class Helpers ───────────────────────────────────────────────

const getBSRowClass = ({ row }: { row: BSItem }): string => {
  if (row.isTotal) return 'bs-total-row'
  if (row.isSubtotal) return 'bs-subtotal-row'
  return ''
}

const getISRowClass = ({ row }: { row: ISItem }): string => {
  if (row.isKeyIndicator) return 'is-key-indicator-row'
  return ''
}

// ─── Data Loading ────────────────────────────────────────────────────

const loadAllReports = async (): Promise<void> => {
  loading.value = true
  error.value = null

  await Promise.all([
    loadTrialBalance(),
    loadBalanceSheet(),
    loadIncomeStatement()
  ])

  loading.value = false
}

const loadTrialBalance = async (): Promise<void> => {
  try {
    const data = await apiClient.get('/reports/trial-balance', {
      params: { period: props.endPeriod }
    })
    trialBalanceData.value = data as unknown as TrialBalanceItem[]
  } catch (err: any) {
    const msg = err?.response?.data?.detail || err?.message || '未知错误'
    error.value = `科目余额表加载失败：${msg}`
    throw err
  }
}

const loadTrialBalanceChildren = async (
  row: TrialBalanceItem,
  _treeNode: any,
  resolve: (data: TrialBalanceItem[]) => void
): Promise<void> => {
  try {
    const children = await apiClient.get('/reports/trial-balance/children', {
      params: { parent_id: row.id, period: props.endPeriod }
    })
    resolve(children as unknown as TrialBalanceItem[])
  } catch (err: any) {
    console.error('Failed to load trial balance children:', err)
    ElMessage.warning('部分科目明细加载失败')
    resolve([])
  }
}

const loadBalanceSheet = async (): Promise<void> => {
  try {
    const data = await apiClient.get('/reports/balance-sheet', {
      params: { period: props.endPeriod }
    })
    // 后端返回 liabilities 和 equity 两个独立数组，前端合并为 liabilitiesEquity
    const raw = data as any
    bsData.value = {
      assets: raw.assets ?? [],
      liabilitiesEquity: [...(raw.liabilities ?? []), ...(raw.equity ?? [])],
      totalAssets: raw.total_assets,
      totalLiabilitiesEquity: (raw.total_liabilities ?? 0) + (raw.total_equity ?? 0),
    }
  } catch (err: any) {
    const msg = err?.response?.data?.detail || err?.message || '未知错误'
    error.value = `资产负债表加载失败：${msg}`
    throw err
  }
}

const loadIncomeStatement = async (): Promise<void> => {
  try {
    const data = await apiClient.get('/reports/income-statement', {
      params: { period: props.endPeriod }
    })
    incomeStatementData.value = data as unknown as ISItem[]
  } catch (err: any) {
    const msg = err?.response?.data?.detail || err?.message || '未知错误'
    error.value = `利润表加载失败：${msg}`
    throw err
  }
}

const retryLoad = async (): Promise<void> => {
  await loadAllReports()
}

// ─── Watchers ────────────────────────────────────────────────────────

watch(
  () => [props.startPeriod, props.endPeriod],
  () => {
    loadAllReports()
  }
)

// ─── Lifecycle ───────────────────────────────────────────────────────

onMounted(() => {
  loadAllReports()
})
</script>

<style scoped>
.report-tabs {
  --el-tabs-header-height: 42px;
}

.report-tabs :deep(.el-tabs__header) {
  margin: 0;
}

.report-tabs :deep(.el-tabs__item) {
  font-size: 14px;
  font-weight: 500;
  padding: 0 20px;
  height: 42px;
  line-height: 42px;
}

/* Report table styling */
.report-table :deep(.el-table__header th) {
  background-color: #f3f4f6;
  color: #374151;
  font-weight: 600;
  font-size: 12px;
  padding: 8px 4px;
}

.report-table :deep(.el-table__row td) {
  padding: 6px 4px;
  font-size: 13px;
}

.report-table :deep(.el-table__row--striped) {
  background-color: #fafbfc;
}

/* Amount styling */
.amount-normal {
  color: #111827;
  font-family: 'SF Mono', 'Monaco', 'Menlo', 'Consolas', monospace;
}

.amount-negative {
  color: #ef4444;
  font-family: 'SF Mono', 'Monaco', 'Menlo', 'Consolas', monospace;
}

/* Balance sheet row classes */
:deep(.bs-total-row) {
  font-weight: 700 !important;
  background-color: #f3f4f6 !important;
}

:deep(.bs-total-row td) {
  font-weight: 700 !important;
  color: #111827 !important;
}

:deep(.bs-subtotal-row) {
  font-weight: 600 !important;
}

:deep(.bs-subtotal-row td) {
  font-weight: 600 !important;
  color: #1f2937 !important;
}

/* Income statement key indicator rows */
:deep(.is-key-indicator-row) {
  font-weight: 600 !important;
  background-color: #fefce8 !important;
}

:deep(.is-key-indicator-row td) {
  font-weight: 600 !important;
  color: #1e3a5f !important;
}

/* El-table tree arrow styling */
.report-table :deep(.el-table__expand-icon) {
  color: #6b7280;
}

.report-table :deep(.el-table__expand-icon:hover) {
  color: #3b82f6;
}
</style>
