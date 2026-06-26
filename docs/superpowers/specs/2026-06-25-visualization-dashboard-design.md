# 可视化分析看板组件设计文档

**日期:** 2026-06-25
**作者:** AI Assistant
**版本:** 1.0

---

## 一、项目概述

### 1.1 需求背景
为现有的财务核算系统(FastAPI + SQLite 后端)新增一个大型核心功能:**可视化分析看板组件**。该看板需要:
- 直观展示资产负债结构的平衡关系(资产=负债+所有者权益)
- 对比期初期末核心类目的趋势演变
- 提供账页式明细表查看具体数据
- 集成到现有的会计报表模块

### 1.2 技术栈决策
- **前端框架:** Vue 3 (Composition API + `<script setup>` 语法)
- **构建工具:** Vite
- **样式方案:** Tailwind CSS (PostCSS 插件,禁止手写 `<style>`)
- **可视化库:** Apache ECharts (标准 DOM 挂载,生命周期管理)
- **状态管理:** Pinia
- **路由管理:** Vue Router 4
- **类型安全:** TypeScript

### 1.3 实施策略
**完全重构整个前端为独立 Vue 应用**,一次性迁移所有现有功能(科目管理、凭证管理、报表)并新增可视化看板。

---

## 二、系统架构设计

### 2.1 整体架构方案
采用 **单体组件架构**,使用 Vue Router + Pinia 组合:

**优点:**
- 结构清晰,符合 Vue 最佳实践
- 易于开发、调试和维护
- 组件划分合理,职责明确
- 适合当前项目规模(中小型)

**架构图:**
```
┌─────────────────────────────────────────┐
│         Vue 3 Application               │
│  ┌────────────────────────────────────┐ │
│  │      Vue Router (路由层)           │ │
│  │  /dashboard  /accounts  /vouchers  │ │
│  │           /reports                 │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │      Pinia Stores (状态层)         │ │
│  │  accounts  vouchers  reports       │ │
│  │          dashboard                 │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │      Components (组件层)           │ │
│  │  - 通用UI组件 (common)             │ │
│  │  - 功能模块组件 (accounts/vouchers)│ │
│  │  - 报表组件 (reports)              │ │
│  │  - 可视化看板组件 (dashboard)      │ │
│  └────────────────────────────────────┘ │
│  ┌────────────────────────────────────┐ │
│  │      Services (API层)              │ │
│  │  apiClient  accountService         │ │
│  │  voucherService  reportService     │ │
│  └────────────────────────────────────┘ │
└─────────────────────────────────────────┘
         ↓ HTTP API 调用
┌─────────────────────────────────────────┐
│         FastAPI Backend                 │
│  - /api/accounts                        │
│  - /api/vouchers                        │
│  - /api/reports                         │
│  - /api/dashboard (新增)                │
└─────────────────────────────────────────┘
         ↓ SQLite 数据库
┌─────────────────────────────────────────┐
│         SQLite Database                 │
│  - accounts 表                          │
│  - vouchers 表                          │
│  - voucher_entries 表                   │
└─────────────────────────────────────────┘
```

### 2.2 项目文件结构
```
frontend/                     # Vue 3 项目根目录
├── public/
│   └── favicon.ico
├── src/
│   ├── assets/
│   │   └── styles/
│   │       └── main.css     # Tailwind CSS 入口文件
│   ├── components/
│   │   ├── common/
│   │   │   ├── AppHeader.vue
│   │   │   ├── AppNav.vue
│   │   │   ├── LoadingSpinner.vue
│   │   │   └── ErrorBoundary.vue
│   │   ├── accounts/
│   │   │   ├── AccountTree.vue
│   │   │   ├── AccountForm.vue
│   │   │   └── ImportModal.vue
│   │   ├── vouchers/
│   │   │   ├── VoucherList.vue
│   │   │   ├── VoucherForm.vue
│   │   │   ├── VoucherEntry.vue
│   │   │   └── StatusModal.vue
│   │   ├── reports/
│   │   │   ├── TrialBalanceTable.vue
│   │   │   ├── BalanceSheetTable.vue
│   │   │   └── IncomeStatementTable.vue
│   │   └── dashboard/       # 可视化看板组件(核心)
│   │       ├── FinancialDashboard.vue    # 主看板容器
│   │       ├── AssetStructureChart.vue   # 资产负债结构图
│   │       ├── TrendChart.vue            # 期初期末趋势图
│   │       └── BalanceSheetDetail.vue    # 账页式明细表
│   ├── views/
│   │   ├── AccountsView.vue
│   │   ├── VouchersView.vue
│   │   ├── ReportsView.vue
│   │   └── DashboardView.vue  # 可视化看板页面
│   ├── composables/
│   │   ├── useAccounts.ts
│   │   ├── useVouchers.ts
│   │   ├── useReports.ts
│   │   ├── useDashboard.ts
│   │   ├── useAssetStructureChart.ts    # ECharts配置提取
│   │   └── useTrendChart.ts             # ECharts配置提取
│   ├── services/
│   │   ├── apiClient.ts
│   │   ├── accountService.ts
│   │   ├── voucherService.ts
│   │   ├── reportService.ts
│   │   └── mockDataService.ts           # Mock数据生成
│   ├── stores/
│   │   ├── index.ts
│   │   ├── accounts.ts
│   │   ├── vouchers.ts
│   │   ├── reports.ts
│   │   └── dashboard.ts                 # Dashboard Store(核心)
│   ├── types/
│   │   ├── account.ts
│   │   ├── voucher.ts
│   │   ├── report.ts
│   │   └── dashboard.ts                 # 看板数据类型定义
│   ├── router/
│   │   └── index.ts
│   ├── App.vue
│   └── main.ts
├── index.html
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.js
└── postcss.config.js
```

---

## 三、路由设计

### 3.1 路由配置
使用 Vue Router 4,配置以下主要路由:

```typescript
const routes = [
  {
    path: '/',
    redirect: '/dashboard'  // 默认跳转到可视化看板
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/DashboardView.vue'),
    meta: { title: '可视化分析看板' }
  },
  {
    path: '/accounts',
    name: 'Accounts',
    component: () => import('@/views/AccountsView.vue'),
    meta: { title: '会计科目管理' }
  },
  {
    path: '/vouchers',
    name: 'Vouchers',
    component: () => import('@/views/VouchersView.vue'),
    meta: { title: '会计凭证管理' }
  },
  {
    path: '/reports',
    name: 'Reports',
    component: () => import('@/views/ReportsView.vue'),
    meta: { title: '会计报表' },
    children: [
      {
        path: '',
        redirect: '/reports/trial-balance'
      },
      {
        path: 'trial-balance',
        name: 'TrialBalance',
        component: () => import('@/components/reports/TrialBalanceTable.vue'),
        meta: { title: '科目余额表' }
      },
      {
        path: 'balance-sheet',
        name: 'BalanceSheet',
        component: () => import('@/components/reports/BalanceSheetTable.vue'),
        meta: { title: '资产负债表' }
      },
      {
        path: 'income-statement',
        name: 'IncomeStatement',
        component: () => import('@/components/reports/IncomeStatementTable.vue'),
        meta: { title: '利润表' }
      }
    ]
  }
]
```

### 3.2 路由特性
- **懒加载:** 使用动态 `import()` 按需加载组件
- **嵌套路由:** 报表模块支持子菜单切换
- **元信息管理:** `meta.title` 统一管理页面标题
- **路由守卫:** 自动更新浏览器标签页标题

---

## 四、状态管理设计(Pinia)

### 4.1 Dashboard Store(核心设计)

```typescript
// stores/dashboard.ts
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { fetchDashboardData } from '@/services/reportService'

export const useDashboardStore = defineStore('dashboard', () => {
  // State
  const loading = ref(false)
  const error = ref<string | null>(null)
  const period = ref<string>('')  // 期间 YYYY-MM
  
  // 资产负债结构数据
  const assetStructure = ref<AssetStructure[]>([])
  const liabilityEquityStructure = ref<LiabilityEquityStructure[]>([])
  
  // 期初期末趋势数据
  const trendData = ref<TrendData[]>([])
  
  // 账页式明细数据
  const assetItems = ref<BalanceSheetItem[]>([])
  const liabilityEquityItems = ref<BalanceSheetItem[]>([])
  
  // Computed - 汇总数据
  const totalAssets = computed(() => 
    assetStructure.value.reduce((sum, item) => sum + item.amount, 0)
  )
  
  const totalLiabilitiesEquity = computed(() => 
    liabilityEquityStructure.value.reduce((sum, item) => sum + item.amount, 0)
  )
  
  // 会计恒等式验证(核心业务逻辑)
  const isBalanced = computed(() => 
    Math.abs(totalAssets.value - totalLiabilitiesEquity.value) < 0.01
  )
  
  // Actions
  async function loadDashboardData(selectedPeriod: string) {
    loading.value = true
    error.value = null
    
    try {
      const data = await fetchDashboardData(selectedPeriod)
      
      // 更新所有响应式数据
      period.value = data.period
      assetStructure.value = data.assetStructure
      liabilityEquityStructure.value = data.liabilityEquityStructure
      trendData.value = data.trendData
      assetItems.value = data.assetItems
      liabilityEquityItems.value = data.liabilityEquityItems
      
    } catch (err) {
      error.value = err instanceof Error ? err.message : '加载数据失败'
    } finally {
      loading.value = false
    }
  }
  
  return {
    // State
    loading, error, period,
    assetStructure, liabilityEquityStructure,
    trendData, assetItems, liabilityEquityItems,
    
    // Computed
    totalAssets, totalLiabilitiesEquity, isBalanced,
    
    // Actions
    loadDashboardData
  }
})
```

**设计要点:**
1. **会计恒等式验证:** computed 自动验证资产=负债+权益
2. **响应式更新:** 数据变化时图表自动重绘
3. **错误处理:** 统一的 loading/error 状态管理
4. **类型安全:** TypeScript 定义数据模型

### 4.2 其他 Stores
- **Reports Store:** 管理报表期间选择和数据
- **Accounts Store:** 管理科目树形数据
- **Vouchers Store:** 管理凭证列表和状态

---

## 五、可视化看板组件设计(核心)

### 5.1 FinancialDashboard.vue - 主看板容器

**职责:** 协调所有子组件,提供统一布局和期间选择

**Tailwind 布局策略:**
```vue
<template>
  <div class="min-h-screen bg-gray-100">
    <!-- 期间选择器(顶部固定) -->
    <div class="bg-white shadow px-6 py-4 mb-6 sticky top-0 z-10">
      <PeriodSelector 
        :period="dashboardStore.period"
        @update="handlePeriodUpdate"
      />
    </div>
    
    <!-- 看板主内容区(Grid布局) -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 px-6">
      <!-- 左侧:资产负债结构剖析(深层阴影圆角卡片) -->
      <div class="bg-white rounded-lg shadow-lg p-6">
        <h2 class="text-xl font-bold mb-4">资产负债结构剖析</h2>
        <AssetStructureChart 
          :asset-data="dashboardStore.assetStructure"
          :liability-equity-data="dashboardStore.liabilityEquityStructure"
          :total-assets="dashboardStore.totalAssets"
        />
      </div>
      
      <!-- 右侧:期初期末趋势演变 -->
      <div class="bg-white rounded-lg shadow-lg p-6">
        <h2 class="text-xl font-bold mb-4">期初期末趋势演变</h2>
        <TrendChart 
          :trend-data="dashboardStore.trendData"
        />
      </div>
    </div>
    
    <!-- 底部:账页式明细表 -->
    <div class="mt-6 px-6">
      <BalanceSheetDetail 
        :assets="dashboardStore.assetItems"
        :liabilities-equity="dashboardStore.liabilityEquityItems"
        :is-balanced="dashboardStore.isBalanced"
      />
    </div>
  </div>
</template>
```

**设计要点:**
- **Grid布局:** `grid-cols-1 lg:grid-cols-2` 响应式双栏布局
- **卡片样式:** `bg-white rounded-lg shadow-lg` Dashboard质感
- **期间选择器吸顶:** `sticky top-0 z-10`

### 5.2 AssetStructureChart.vue - 资产负债结构图

**职责:** 使用双层嵌套环形图展示资产=负债+权益平衡关系

**图表设计方案:**
- **内层环形图:** 资产结构(流动资产、非流动资产)
- **外层环形图:** 负债及权益结构(流动负债、非流动负债、所有者权益)
- **中心文字:** 显示"资产总计"金额
- **配色方案:** 资产(蓝色系)、负债(红色系)、权益(绿色系)

**ECharts 配置(提取到 composables):**
```typescript
// composables/useAssetStructureChart.ts
export function useAssetStructureChart(assetData, liabilityEquityData, totalAssets) {
  const chartOption = computed(() => ({
    title: {
      text: '资产负债结构剖析',
      left: 'center',
      textStyle: { fontSize: 18, fontWeight: 'bold' }
    },
    tooltip: {
      trigger: 'item',
      formatter: (params) => {
        const amount = params.data.value
        const percent = params.percent
        return `${params.name}<br/>
                金额: ¥${formatAmount(amount)}<br/>
                占比: ${percent.toFixed(2)}%`
      }
    },
    legend: {
      orient: 'vertical',
      right: 10,
      top: 'center'
    },
    series: [
      // 内层:资产结构
      {
        name: '资产结构',
        type: 'pie',
        radius: ['30%', '50%'],
        center: ['50%', '50%'],
        data: assetData.map(item => ({
          name: item.category,
          value: item.amount
        })),
        label: { show: true, formatter: '{b}: {d}%' },
        emphasis: {
          label: { show: true, fontSize: 16, fontWeight: 'bold' }
        }
      },
      // 外层:负债及权益结构
      {
        name: '负债及权益结构',
        type: 'pie',
        radius: ['55%', '75%'],
        center: ['50%', '50%'],
        data: liabilityEquityData.map(item => ({
          name: item.category,
          value: item.amount
        })),
        label: { show: true, formatter: '{b}: {d}%' },
        emphasis: {
          label: { show: true, fontSize: 16, fontWeight: 'bold' }
        }
      }
    ],
    graphic: {
      type: 'text',
      left: 'center',
      top: 'center',
      style: {
        text: `资产总计\n¥${formatAmount(totalAssets)}`,
        textAlign: 'center',
        fill: '#333',
        fontSize: 16,
        fontWeight: 'bold'
      }
    }
  }))
  
  return { chartOption }
}
```

**生命周期管理:**
```typescript
// AssetStructureChart.vue
import * as echarts from 'echarts'
import { useAssetStructureChart } from '@/composables/useAssetStructureChart'

const chartRef = ref<HTMLDivElement | null>(null)
let chartInstance: echarts.ECharts | null = null

const { chartOption } = useAssetStructureChart(
  toRef(props, 'assetData'),
  toRef(props, 'liabilityEquityData'),
  toRef(props, 'totalAssets')
)

onMounted(() => {
  if (chartRef.value) {
    chartInstance = echarts.init(chartRef.value)
    chartInstance.setOption(chartOption.value)
    
    // 窗口自适应
    window.addEventListener('resize', () => {
      chartInstance?.resize()
    })
  }
})

// 监听数据变化自动重绘
watch(chartOption, (newOption) => {
  chartInstance?.setOption(newOption)
}, { deep: true })

onUnmounted(() => {
  chartInstance?.dispose()
  window.removeEventListener('resize', handleResize)
})
```

### 5.3 TrendChart.vue - 期初期末趋势图

**职责:** 使用分组柱状图对比核心类目的期初期末变动

**设计方案:**
- **分组柱状图:** 每个类目显示三根柱子(期初、期末、变动)
- **配色:** 期初(蓝色)、期末(绿色)、变动(橙色)
- **Tooltip:** 显示详细增减金额
- **排序:** 按变动金额绝对值排序

**ECharts 配置:**
```typescript
export function useTrendChart(trendData) {
  const chartOption = computed(() => ({
    title: {
      text: '期初期末趋势演变',
      left: 'center'
    },
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'shadow' },
      formatter: (params) => {
        const category = params[0].name
        const opening = params[0].value
        const closing = params[1].value
        const change = params[2].value
        
        return `${category}<br/>
                期初余额: ¥${formatAmount(opening)}<br/>
                期末余额: ¥${formatAmount(closing)}<br/>
                变动金额: ¥${formatAmount(change)}`
      }
    },
    legend: {
      data: ['期初余额', '期末余额', '变动金额'],
      top: 30
    },
    xAxis: {
      type: 'category',
      data: trendData.value.map(d => d.category),
      axisLabel: { interval: 0, rotate: 30 }
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        formatter: (value) => `¥${formatAmount(value)}`
      }
    },
    series: [
      {
        name: '期初余额',
        type: 'bar',
        data: trendData.value.map(d => d.openingAmount),
        itemStyle: { color: '#5B9BD5' }
      },
      {
        name: '期末余额',
        type: 'bar',
        data: trendData.value.map(d => d.closingAmount),
        itemStyle: { color: '#70AD47' }
      },
      {
        name: '变动金额',
        type: 'bar',
        data: trendData.value.map(d => d.change),
        itemStyle: { color: '#ED7D31' }
      }
    ]
  }))
  
  return { chartOption }
}
```

### 5.4 BalanceSheetDetail.vue - 账页式明细表

**职责:** 使用 Tailwind 还原标准的左右双侧账页式报表结构

**设计方案:**
- **左侧表格:** 资产项目(流动资产→非流动资产→资产总计)
- **右侧表格:** 负债及权益(流动负债→非流动负债→所有者权益→合计)
- **表头吸顶:** `sticky top-0 bg-blue-600 text-white`
- **Hover交互:** `hover:bg-gray-50 transition`
- **层级缩进:** `paddingLeft: ${item.level * 20}px`

**Tailwind 实现:**
```vue
<template>
  <div class="bg-white rounded-lg shadow-lg overflow-hidden">
    <div class="grid grid-cols-2 gap-0">
      <!-- 左侧:资产 -->
      <div class="border-r border-gray-200">
        <table class="w-full">
          <thead class="sticky top-0 bg-blue-600 text-white z-10">
            <tr>
              <th class="px-4 py-3 text-left font-medium">资产</th>
              <th class="px-4 py-3 text-right font-medium">期初余额</th>
              <th class="px-4 py-3 text-right font-medium">期末余额</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-100">
            <tr v-for="item in assets" 
                :key="item.accountCode"
                class="hover:bg-gray-50 transition-colors duration-150"
                :style="{ paddingLeft: `${item.level * 20}px` }">
              <td class="px-4 py-3 text-gray-900">{{ item.accountName }}</td>
              <td class="px-4 py-3 text-right text-gray-700">{{ formatAmount(item.openingAmount) }}</td>
              <td class="px-4 py-3 text-right text-gray-700">{{ formatAmount(item.closingAmount) }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      
      <!-- 右侧:负债及权益 -->
      <div>
        <table class="w-full">
          <thead class="sticky top-0 bg-blue-600 text-white z-10">
            <tr>
              <th class="px-4 py-3 text-left font-medium">负债及所有者权益</th>
              <th class="px-4 py-3 text-right font-medium">期初余额</th>
              <th class="px-4 py-3 text-right font-medium">期末余额</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-100">
            <!-- 同样结构渲染 liabilitiesEquity -->
          </tbody>
        </table>
      </div>
    </div>
    
    <!-- 平衡验证徽章 -->
    <div class="text-center py-3 bg-gray-50">
      <span :class="isBalanced 
                    ? 'bg-green-100 text-green-700 border-green-300' 
                    : 'bg-red-100 text-red-700 border-red-300'"
            class="px-3 py-1 rounded-full text-sm font-medium border">
        {{ isBalanced ? '✓ 平衡验证通过' : '⚠ 平衡验证失败' }}
      </span>
    </div>
  </div>
</template>
```

---

## 六、数据流与 API 集成

### 6.1 API Service Layer

**apiClient.ts - Axios 实例配置:**
```typescript
import axios from 'axios'

const apiClient = axios.create({
  baseURL: 'http://localhost:8000/api',
  timeout: 10000,
  headers: { 'Content-Type': 'application/json' }
})

// 响应拦截器统一错误处理
apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message = error.response?.data?.error || '请求失败'
    throw new Error(message)
  }
)

export default apiClient
```

**reportService.ts - 报表服务:**
```typescript
import apiClient from './apiClient'

export async function fetchDashboardData(period: string) {
  return await apiClient.get('/dashboard', { params: { period } })
}
```

### 6.2 FastAPI 后端新增接口

需要在 `app.py` 中新增 `/api/dashboard` 接口:

```python
@app.get("/api/dashboard")
async def get_dashboard(period: str):
    """
    获取可视化看板数据
    
    Args:
        period: 期间参数 YYYY-MM 格式
    
    Returns:
        包含资产负债结构、趋势数据、明细表的完整数据
    """
    year, month = map(int, period.split('-'))
    
    # 1. 获取资产负债表数据
    balance_sheet = report_engine.generate_balance_sheet(year, month)
    
    # 2. 提取资产结构数据(流动/非流动)
    asset_structure = extract_asset_structure(balance_sheet.assets)
    
    # 3. 提取负债权益结构数据
    liability_equity_structure = extract_liability_equity_structure(
        balance_sheet.liabilities, 
        balance_sheet.equity
    )
    
    # 4. 计算期初期末趋势数据
    trend_data = calculate_trend_data(year, month)
    
    # 5. 提取账页式明细数据
    asset_items = format_balance_sheet_items(balance_sheet.assets)
    liability_equity_items = format_balance_sheet_items(
        balance_sheet.liabilities + balance_sheet.equity
    )
    
    return {
        "period": period,
        "assetStructure": asset_structure,
        "liabilityEquityStructure": liability_equity_structure,
        "trendData": trend_data,
        "assetItems": asset_items,
        "liabilityEquityItems": liability_equity_items
    }
```

### 6.3 Mock 数据设计(严格遵循会计恒等式)

```typescript
// services/mockDataService.ts
export function generateMockDashboardData(period: string) {
  const mockData = {
    period: '2025-12',
    
    assetStructure: [
      {
        category: '流动资产',
        amount: 856000.00,      // 85.6万
        percentage: 71.3
      },
      {
        category: '非流动资产',
        amount: 344000.00,      // 34.4万
        percentage: 28.7
      }
    ],
    
    liabilityEquityStructure: [
      {
        category: '流动负债',
        amount: 420000.00,      // 42万
        percentage: 35.0
      },
      {
        category: '非流动负债',
        amount: 180000.00,      // 18万
        percentage: 15.0
      },
      {
        category: '所有者权益',
        amount: 600000.00,      // 60万
        percentage: 50.0
      }
    ],
    
    // 会计恒等式验证:
    // 资产总计: 856000 + 344000 = 1,200,000
    // 负债权益总计: 420000 + 180000 + 600000 = 1,200,000
    // ✓ 平衡验证通过
    
    trendData: [
      {
        category: '流动资产',
        openingAmount: 780000.00,
        closingAmount: 856000.00,
        change: 76000.00
      },
      {
        category: '非流动资产',
        openingAmount: 320000.00,
        closingAmount: 344000.00,
        change: 24000.00
      },
      // ... 其他类目
    ],
    
    assetItems: [
      {
        accountCode: '1001',
        accountName: '流动资产',
        openingAmount: 780000.00,
        closingAmount: 856000.00,
        level: 1
      },
      {
        accountCode: '100101',
        accountName: '货币资金',
        openingAmount: 450000.00,
        closingAmount: 520000.00,
        level: 2
      },
      // ... 更多明细科目
    ]
  }
  
  return mockData
}
```

**数据流完整流程:**
```
用户选择期间 → DashboardView.vue
  ↓
调用 dashboardStore.loadDashboardData(period)
  ↓
reportService.fetchDashboardData(period)
  ↓
FastAPI Backend: /api/dashboard
  ↓
Database Engine: 查询科目余额、计算汇总
  ↓
返回结构化 JSON 数据
  ↓
Store 更新响应式数据
  ↓
组件自动重绘 ECharts 图表
```

---

## 七、错误处理与测试策略

### 7.1 错误处理

**前端错误处理:**
- 全局错误捕获: `onErrorCaptured` 组件级错误处理
- API 错误拦截: Axios 拦截器统一处理
- Store 错误状态: `error.value` + `showErrorToast` 提示

**后端错误处理:**
- FastAPI 异常处理器: `@app.exception_handler(Exception)`
- 参数验证: HTTPException 400 错误
- 业务错误: HTTPException 500 错误

### 7.2 测试策略

**前端测试(Vitest + Vue Test Utils):**
- 组件渲染测试: 验证 ECharts 初始化和数据绑定
- Store 测试: 验证会计恒等式计算逻辑
- API Mock: 使用 Mock Service Worker 模拟后端

**后端测试(pytest):**
- API 接口测试: 验证 `/api/dashboard` 响应结构
- 会计恒等式验证: 确保数据平衡
- 异常场景测试: 无效参数、空数据等

### 7.3 性能优化

- **前端:** 路由懒加载、ECharts 按需引入、computed 缓存
- **后端:** 数据库索引、批量查询、缓存报表数据
- **图表:** resize 防抖、大数据集采样

---

## 八、实施计划

### 8.1 开发优先级
1. **第一阶段:** 构建 Vue 3 + Vite 项目框架
2. **第二阶段:** 实现可视化看板组件(核心)
3. **第三阶段:** 迁移现有功能(科目管理、凭证管理、报表)
4. **第四阶段:** 集成测试和性能优化

### 8.2 技术风险
- ECharts 生命周期管理需要严格测试
- 会计恒等式验证逻辑需确保数据准确性
- 大数据量图表渲染性能优化

### 8.3 依赖项清单
- Vue 3.4+
- Vite 5+
- Pinia 2+
- Vue Router 4+
- ECharts 5+
- Tailwind CSS 3+
- Axios 1+
- TypeScript 5+

---

## 九、附录

### 9.1 TypeScript 类型定义

```typescript
// types/dashboard.ts

interface AssetStructure {
  category: string
  amount: number
  percentage: number
}

interface LiabilityEquityStructure {
  category: string
  amount: number
  percentage: number
}

interface TrendData {
  category: string
  openingAmount: number
  closingAmount: number
  change: number
}

interface BalanceSheetItem {
  accountCode: string
  accountName: string
  openingAmount: number
  closingAmount: number
  level: number
}

interface DashboardData {
  period: string
  assetStructure: AssetStructure[]
  liabilityEquityStructure: LiabilityEquityStructure[]
  trendData: TrendData[]
  assetItems: BalanceSheetItem[]
  liabilityEquityItems: BalanceSheetItem[]
}
```

### 9.2 Tailwind 配置示例

```javascript
// tailwind.config.js
module.exports = {
  content: [
    "./index.html",
    "./src/**/*.{vue,js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: '#3B82F6',    // 资产蓝色
        secondary: '#EF4444',  // 负债红色
        accent: '#10B981',     // 权益绿色
      }
    },
  },
  plugins: [],
}
```

---

**文档状态:** 已完成
**待用户审查:** 是
**下一步:** 用户审查设计文档 → 调用 writing-plans skill 创建实现计划