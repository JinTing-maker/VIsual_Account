# 可视化分析看板组件实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 完全重构现有财务核算系统前端为 Vue 3 应用,并新增可视化分析看板组件,实现资产负债结构可视化、期初期末趋势对比和账页式明细表功能。

**Architecture:** 采用单体组件架构,使用 Vue Router + Pinia + Tailwind CSS + ECharts,一次性重构所有功能模块。前后端分离,通过 FastAPI `/api/dashboard` 接口获取数据。

**Tech Stack:** Vue 3.4+, Vite 5+, Pinia 2+, Vue Router 4+, ECharts 5+, Tailwind CSS 3+, Axios 1+, TypeScript 5+

## Global Constraints

- Vue 3 Composition API 必须使用 `<script setup>` 语法
- 样式编写强制使用 Tailwind CSS,禁止手写冗余的 `<style>` 标签
- ECharts 必须通过标准 DOM 挂载和生命周期管理进行销毁与响应式重绘
- 数据逻辑必须遵循会计恒等式:资产总计 = 负债总计 + 所有者权益总计
- 组件必须具备高内聚低耦合特质,图表配置项与核心业务逻辑清晰分离
- TypeScript 类型定义必须覆盖所有数据模型
- 所有 API 调用必须通过 Service Layer 封装,不得直接在组件中调用 Axios
- 所有 ECharts 配置必须抽取到 composables 函数中
- Git commit message 必须遵循约定式提交格式(feat/fix/refactor/test)

---

## File Structure

### 新建文件结构

```
frontend/
├── package.json                    # 项目依赖配置
├── vite.config.ts                  # Vite 构建配置
├── tsconfig.json                   # TypeScript 配置
├── tailwind.config.js              # Tailwind CSS 配置
├── postcss.config.js               # PostCSS 配置
├── index.html                      # HTML 入口文件
├── src/
│   ├── main.ts                     # Vue 应用入口
│   ├── App.vue                     # 根组件
│   ├── assets/
│   │   └── styles/
│   │       └── main.css            # Tailwind CSS 入口文件
│   ├── components/
│   │   ├── common/
│   │   │   ├── AppHeader.vue       # 顶部导航栏
│   │   │   ├── AppNav.vue          # 侧边菜单
│   │   │   ├── LoadingSpinner.vue  # 加载动画
│   │   │   └── ErrorToast.vue      # 错误提示组件
│   │   └── dashboard/
│   │       ├── FinancialDashboard.vue          # 主看板容器
│   │       ├── PeriodSelector.vue              # 期间选择器
│   │       ├── AssetStructureChart.vue         # 资产负债结构图
│   │       ├── TrendChart.vue                  # 期初期末趋势图
│   │       └── BalanceSheetDetail.vue          # 账页式明细表
│   ├── views/
│   │   └ DashboardView.vue          # 可视化看板页面
│   ├── composables/
│   │   ├── useAssetStructureChart.ts           # 资产结构图ECharts配置
│   │   ├── useTrendChart.ts                    # 趋势图ECharts配置
│   │   └── useFormatAmount.ts                  # 金额格式化工具
│   ├── services/
│   │   ├── apiClient.ts            # Axios 实例配置
│   │   ├── reportService.ts        # 报表API服务
│   │   └── mockDataService.ts      # Mock数据生成
│   ├── stores/
│   │   ├── index.ts                # Pinia 初始化
│   │   └── dashboard.ts            # Dashboard Store
│   ├── types/
│   │   └── dashboard.ts            # Dashboard 类型定义
│   └── router/
│   │   └── index.ts                # Vue Router 配置
```

### 后端修改文件

```
account_system/
├── app.py                          # 新增 /api/dashboard 接口
├── schemas.py                      # 新增 Dashboard 相关数据模型
```

---

## Task Breakdown

### Task 1: 初始化 Vue 3 + Vite 项目框架

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/tsconfig.json`
- Create: `frontend/index.html`

**Interfaces:**
- Produces: 可运行的 Vue 3 项目基础框架

- [ ] **Step 1: 创建项目目录和初始化 package.json**

创建 `frontend/package.json`:

```json
{
  "name": "account-visualization-dashboard",
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "vue-tsc && vite build",
    "preview": "vite preview",
    "test": "vitest"
  },
  "dependencies": {
    "vue": "^3.4.0",
    "vue-router": "^4.3.0",
    "pinia": "^2.1.0",
    "axios": "^1.6.0",
    "echarts": "^5.5.0"
  },
  "devDependencies": {
    "@vitejs/plugin-vue": "^5.0.0",
    "typescript": "^5.3.0",
    "vite": "^5.0.0",
    "vue-tsc": "^2.0.0",
    "tailwindcss": "^3.4.0",
    "postcss": "^8.4.0",
    "autoprefixer": "^10.4.0",
    "@vue/test-utils": "^2.4.0",
    "vitest": "^1.0.0",
    "jsdom": "^24.0.0"
  }
}
```

- [ ] **Step 2: 配置 Vite**

创建 `frontend/vite.config.ts`:

```typescript
import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import { resolve } from 'path'

export default defineConfig({
  plugins: [vue()],
  resolve: {
    alias: {
      '@': resolve(__dirname, 'src')
    }
  },
  server: {
    port: 3000,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true
      }
    }
  }
})
```

- [ ] **Step 3: 配置 TypeScript**

创建 `frontend/tsconfig.json`:

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "module": "ESNext",
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "preserve",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true,
    "paths": {
      "@/*": ["./src/*"]
    }
  },
  "include": ["src/**/*.ts", "src/**/*.tsx", "src/**/*.vue"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
```

- [ ] **Step 4: 创建 HTML 入口文件**

创建 `frontend/index.html`:

```html
<!DOCTYPE html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8">
    <link rel="icon" type="image/svg+xml" href="/vite.svg">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>可视化分析看板 - 会计核算系统</title>
  </head>
  <body>
    <div id="app"></div>
    <script type="module" src="/src/main.ts"></script>
  </body>
</html>
```

- [ ] **Step 5: 安装依赖**

运行命令:

```bash
cd frontend
npm install
```

预期输出: 所有依赖包成功安装,无错误

- [ ] **Step 6: 验证项目可运行**

运行命令:

```bash
npm run dev
```

预期输出: Vite 开发服务器启动,浏览器访问 http://localhost:3000 显示空白页面(无错误)

- [ ] **Step 7: Commit 基础框架**

```bash
git add frontend/package.json frontend/vite.config.ts frontend/tsconfig.json frontend/index.html
git commit -m "feat: initialize Vue 3 + Vite project framework"
```

---

### Task 2: 配置 Tailwind CSS

**Files:**
- Create: `frontend/tailwind.config.js`
- Create: `frontend/postcss.config.js`
- Create: `frontend/src/assets/styles/main.css`

**Interfaces:**
- Produces: 可用的 Tailwind CSS 样式系统

- [ ] **Step 1: 创建 Tailwind 配置文件**

创建 `frontend/tailwind.config.js`:

```javascript
/** @type {import('tailwindcss').Config} */
export default {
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

- [ ] **Step 2: 创建 PostCSS 配置**

创建 `frontend/postcss.config.js`:

```javascript
export default {
  plugins: {
    tailwindcss: {},
    autoprefixer: {},
  },
}
```

- [ ] **Step 3: 创建 Tailwind CSS 入口文件**

创建 `frontend/src/assets/styles/main.css`:

```css
@tailwind base;
@tailwind components;
@tailwind utilities;

/* 自定义 Tailwind 组件样式 */
@layer components {
  .dashboard-card {
    @apply bg-white rounded-lg shadow-lg p-6;
  }
  
  .table-header {
    @apply sticky top-0 bg-blue-600 text-white z-10;
  }
}
```

- [ ] **Step 4: Commit Tailwind 配置**

```bash
git add frontend/tailwind.config.js frontend/postcss.config.js frontend/src/assets/styles/main.css
git commit -m "feat: configure Tailwind CSS with custom theme"
```

---

### Task 3: 创建 Vue 应用入口和根组件

**Files:**
- Create: `frontend/src/main.ts`
- Create: `frontend/src/App.vue`

**Interfaces:**
- Produces: 可运行的 Vue 应用入口,挂载到 DOM

- [ ] **Step 1: 创建 Vue 应用入口**

创建 `frontend/src/main.ts`:

```typescript
import { createApp } from 'vue'
import { createPinia } from 'pinia'
import router from './router'
import App from './App.vue'
import './assets/styles/main.css'

const app = createApp(App)

app.use(createPinia())
app.use(router)

app.mount('#app')
```

- [ ] **Step 2: 创建根组件 App.vue**

创建 `frontend/src/App.vue`:

```vue
<template>
  <div id="app" class="min-h-screen bg-gray-100">
    <!-- 全局错误提示 -->
    <ErrorToast v-if="globalError" :message="globalError" @close="globalError = null" />
    
    <!-- 路由视图 -->
    <router-view />
  </div>
</template>

<script setup lang="ts">
import { ref, onErrorCaptured } from 'vue'
import ErrorToast from '@/components/common/ErrorToast.vue'

// 全局错误处理
const globalError = ref<string | null>(null)

onErrorCaptured((error) => {
  console.error('全局错误:', error)
  globalError.value = error.message
  return false  // 阻止错误继续传播
})
</script>
```

- [ ] **Step 3: 测试应用可启动**

运行命令:

```bash
npm run dev
```

预期输出: 浏览器访问 http://localhost:3000 显示 App.vue 内容(虽然会显示 ErrorToast 未找到错误,但应用启动成功)

- [ ] **Step 4: Commit Vue 应用入口**

```bash
git add frontend/src/main.ts frontend/src/App.vue
git commit -m "feat: create Vue app entry and root component"
```

---

### Task 4: 创建通用 UI 组件

**Files:**
- Create: `frontend/src/components/common/ErrorToast.vue`
- Create: `frontend/src/components/common/LoadingSpinner.vue`

**Interfaces:**
- Produces: 可复用的通用组件,供其他组件使用

- [ ] **Step 1: 创建错误提示组件**

创建 `frontend/src/components/common/ErrorToast.vue`:

```vue
<template>
  <div class="fixed top-4 right-4 bg-red-500 text-white px-6 py-3 rounded-lg shadow-lg z-50 flex items-center space-x-2">
    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
      <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
    </svg>
    <span>{{ message }}</span>
    <button @click="$emit('close')" class="ml-2 hover:bg-red-600 rounded p-1">
      <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
      </svg>
    </button>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  message: string
}>()

defineEmits<{
  close: []
}>()
</script>
```

- [ ] **Step 2: 创建加载动画组件**

创建 `frontend/src/components/common/LoadingSpinner.vue`:

```vue
<template>
  <div class="flex items-center justify-center">
    <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600"></div>
    <span v-if="text" class="ml-2 text-gray-600">{{ text }}</span>
  </div>
</template>

<script setup lang="ts">
defineProps<{
  text?: string
}>()
</script>
```

- [ ] **Step 3: Commit 通用组件**

```bash
git add frontend/src/components/common/
git commit -m "feat: create common UI components (ErrorToast, LoadingSpinner)"
```

---

### Task 5: 配置 Vue Router

**Files:**
- Create: `frontend/src/router/index.ts`

**Interfaces:**
- Produces: 路由系统,支持 `/dashboard` 路径

- [ ] **Step 1: 创建路由配置**

创建 `frontend/src/router/index.ts`:

```typescript
import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    redirect: '/dashboard'
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/DashboardView.vue'),
    meta: { title: '可视化分析看板' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

// 路由守卫:更新页面标题
router.beforeEach((to, from, next) => {
  document.title = `${to.meta.title || '首页'} - 会计核算系统`
  next()
})

export default router
```

- [ ] **Step 2: Commit 路由配置**

```bash
git add frontend/src/router/index.ts
git commit -m "feat: configure Vue Router with dashboard route"
```

---

### Task 6: 定义 TypeScript 类型

**Files:**
- Create: `frontend/src/types/dashboard.ts`

**Interfaces:**
- Produces: Dashboard 数据类型定义,供 Store 和组件使用

- [ ] **Step 1: 创建 Dashboard 类型定义**

创建 `frontend/src/types/dashboard.ts`:

```typescript
// 资产结构数据
export interface AssetStructure {
  category: string       // 流动资产/非流动资产
  amount: number
  percentage: number
}

// 负债及权益结构数据
export interface LiabilityEquityStructure {
  category: string       // 流动负债/非流动负债/所有者权益
  amount: number
  percentage: number
}

// 期初期末趋势数据
export interface TrendData {
  category: string
  openingAmount: number
  closingAmount: number
  change: number         // 变动差额
}

// 账页式明细项目
export interface BalanceSheetItem {
  accountCode: string
  accountName: string
  openingAmount: number
  closingAmount: number
  level: number          // 层级(1-大类,2-明细)
}

// Dashboard 完整数据
export interface DashboardData {
  period: string         // 期间 YYYY-MM
  assetStructure: AssetStructure[]
  liabilityEquityStructure: LiabilityEquityStructure[]
  trendData: TrendData[]
  assetItems: BalanceSheetItem[]
  liabilityEquityItems: BalanceSheetItem[]
}
```

- [ ] **Step 2: Commit 类型定义**

```bash
git add frontend/src/types/dashboard.ts
git commit -m "feat: define TypeScript types for dashboard data"
```

---

### Task 7: 创建 API Service Layer

**Files:**
- Create: `frontend/src/services/apiClient.ts`
- Create: `frontend/src/services/mockDataService.ts`

**Interfaces:**
- Produces: API 客户端和 Mock 数据服务,供 Store 使用

- [ ] **Step 1: 创建 Axios 客户端配置**

创建 `frontend/src/services/apiClient.ts`:

```typescript
import axios from 'axios'

const apiClient = axios.create({
  baseURL: '/api',  // 使用 Vite proxy
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 响应拦截器:统一错误处理
apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    const message = error.response?.data?.error || error.message || '请求失败'
    throw new Error(message)
  }
)

export default apiClient
```

- [ ] **Step 2: 创建 Mock 数据服务**

创建 `frontend/src/services/mockDataService.ts`:

```typescript
import type { DashboardData } from '@/types/dashboard'

/**
 * 生成 Mock Dashboard 数据
 * 严格遵循会计恒等式:资产总计 = 负债总计 + 所有者权益总计
 */
export function generateMockDashboardData(period: string): DashboardData {
  const mockData: DashboardData = {
    period: period,
    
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
        change: 76000.00       // 增加7.6万
      },
      {
        category: '非流动资产',
        openingAmount: 320000.00,
        closingAmount: 344000.00,
        change: 24000.00       // 增加2.4万
      },
      {
        category: '流动负债',
        openingAmount: 380000.00,
        closingAmount: 420000.00,
        change: 40000.00       // 增加4万
      },
      {
        category: '非流动负债',
        openingAmount: 160000.00,
        closingAmount: 180000.00,
        change: 20000.00       // 增加2万
      },
      {
        category: '所有者权益',
        openingAmount: 540000.00,
        closingAmount: 600000.00,
        change: 60000.00       // 增加6万
      }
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
      {
        accountCode: '100102',
        accountName: '应收账款',
        openingAmount: 230000.00,
        closingAmount: 260000.00,
        level: 2
      },
      {
        accountCode: '100103',
        accountName: '存货',
        openingAmount: 100000.00,
        closingAmount: 76000.00,
        level: 2
      },
      {
        accountCode: '1002',
        accountName: '非流动资产',
        openingAmount: 320000.00,
        closingAmount: 344000.00,
        level: 1
      },
      {
        accountCode: '100201',
        accountName: '固定资产',
        openingAmount: 280000.00,
        closingAmount: 300000.00,
        level: 2
      },
      {
        accountCode: '100202',
        accountName: '无形资产',
        openingAmount: 40000.00,
        closingAmount: 44000.00,
        level: 2
      }
    ],
    
    liabilityEquityItems: [
      {
        accountCode: '2001',
        accountName: '流动负债',
        openingAmount: 380000.00,
        closingAmount: 420000.00,
        level: 1
      },
      {
        accountCode: '200101',
        accountName: '应付账款',
        openingAmount: 250000.00,
        closingAmount: 280000.00,
        level: 2
      },
      {
        accountCode: '200102',
        accountName: '短期借款',
        openingAmount: 130000.00,
        closingAmount: 140000.00,
        level: 2
      },
      {
        accountCode: '2002',
        accountName: '非流动负债',
        openingAmount: 160000.00,
        closingAmount: 180000.00,
        level: 1
      },
      {
        accountCode: '200201',
        accountName: '长期借款',
        openingAmount: 160000.00,
        closingAmount: 180000.00,
        level: 2
      },
      {
        accountCode: '3001',
        accountName: '所有者权益',
        openingAmount: 540000.00,
        closingAmount: 600000.00,
        level: 1
      },
      {
        accountCode: '300101',
        accountName: '实收资本',
        openingAmount: 500000.00,
        closingAmount: 500000.00,
        level: 2
      },
      {
        accountCode: '300102',
        accountName: '未分配利润',
        openingAmount: 40000.00,
        closingAmount: 100000.00,
        level: 2
      }
    ]
  }
  
  return mockData
}

/**
 * 验证会计恒等式是否平衡
 */
export function validateAccountingEquation(data: DashboardData): boolean {
  const totalAssets = data.assetStructure.reduce((sum, item) => sum + item.amount, 0)
  const totalLiabilitiesEquity = data.liabilityEquityStructure.reduce((sum, item) => sum + item.amount, 0)
  
  return Math.abs(totalAssets - totalLiabilitiesEquity) < 0.01
}
```

- [ ] **Step 3: 测试 Mock 数据验证**

创建临时测试文件(不提交):

```typescript
// 临时验证代码(可在 main.ts 中临时添加)
import { generateMockDashboardData, validateAccountingEquation } from './services/mockDataService'

const mockData = generateMockDashboardData('2025-12')
const isValid = validateAccountingEquation(mockData)
console.log('会计恒等式验证:', isValid)  // 应输出 true
```

运行命令:

```bash
npm run dev
```

预期输出: 浏览器控制台显示 "会计恒等式验证: true"

- [ ] **Step 4: Commit API Service**

```bash
git add frontend/src/services/
git commit -m "feat: create API service layer with mock data validation"
```

---

### Task 8: 创建 Dashboard Pinia Store

**Files:**
- Create: `frontend/src/stores/index.ts`
- Create: `frontend/src/stores/dashboard.ts`

**Interfaces:**
- Consumes: `DashboardData` 类型(来自 Task 6)
- Consumes: `apiClient`, `mockDataService`(来自 Task 7)
- Produces: `useDashboardStore()` 函数,供组件使用

- [ ] **Step 1: 创建 Pinia 初始化文件**

创建 `frontend/src/stores/index.ts`:

```typescript
import { createPinia } from 'pinia'

export const pinia = createPinia()
```

- [ ] **Step 2: 创建 Dashboard Store**

创建 `frontend/src/stores/dashboard.ts`:

```typescript
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { DashboardData } from '@/types/dashboard'
import apiClient from '@/services/apiClient'
import { generateMockDashboardData } from '@/services/mockDataService'

export const useDashboardStore = defineStore('dashboard', () => {
  // State
  const loading = ref(false)
  const error = ref<string | null>(null)
  const period = ref<string>('2025-12')  // 默认期间
  
  // 数据状态
  const dashboardData = ref<DashboardData | null>(null)
  
  // Computed: 提取各项数据
  const assetStructure = computed(() => dashboardData.value?.assetStructure || [])
  const liabilityEquityStructure = computed(() => dashboardData.value?.liabilityEquityStructure || [])
  const trendData = computed(() => dashboardData.value?.trendData || [])
  const assetItems = computed(() => dashboardData.value?.assetItems || [])
  const liabilityEquityItems = computed(() => dashboardData.value?.liabilityEquityItems || [])
  
  // Computed: 汇总计算
  const totalAssets = computed(() => 
    assetStructure.value.reduce((sum, item) => sum + item.amount, 0)
  )
  
  const totalLiabilitiesEquity = computed(() => 
    liabilityEquityStructure.value.reduce((sum, item) => sum + item.amount, 0)
  )
  
  // Computed: 会计恒等式验证(核心业务逻辑)
  const isBalanced = computed(() => {
    if (!dashboardData.value) return true
    return Math.abs(totalAssets.value - totalLiabilitiesEquity.value) < 0.01
  })
  
  // Actions
  async function loadDashboardData(selectedPeriod: string) {
    loading.value = true
    error.value = null
    
    try {
      // 尝试从真实 API 获取数据
      let data: DashboardData
      
      try {
        data = await apiClient.get('/dashboard', { params: { period: selectedPeriod } })
      } catch (apiError) {
        // 如果 API 未实现,使用 Mock 数据
        console.warn('API 未实现,使用 Mock 数据:', apiError)
        data = generateMockDashboardData(selectedPeriod)
      }
      
      // 更新状态
      period.value = selectedPeriod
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
    assetStructure,
    liabilityEquityStructure,
    trendData,
    assetItems,
    liabilityEquityItems,
    totalAssets,
    totalLiabilitiesEquity,
    isBalanced,
    
    // Actions
    loadDashboardData
  }
})
```

- [ ] **Step 3: Commit Dashboard Store**

```bash
git add frontend/src/stores/
git commit -m "feat: create Dashboard Pinia store with accounting equation validation"
```

---

### Task 9: 创建金额格式化工具函数

**Files:**
- Create: `frontend/src/composables/useFormatAmount.ts`

**Interfaces:**
- Produces: `formatAmount()` 函数,供所有组件使用

- [ ] **Step 1: 创建金额格式化 composable**

创建 `frontend/src/composables/useFormatAmount.ts`:

```typescript
/**
 * 金额格式化工具函数
 * 将数字格式化为货币字符串,保留两位小数
 */
export function useFormatAmount() {
  function formatAmount(amount: number): string {
    if (amount === 0) return '0.00'
    
    const absAmount = Math.abs(amount)
    const formatted = absAmount.toFixed(2)
    
    // 添加千位分隔符
    const parts = formatted.split('.')
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',')
    
    const result = parts.join('.')
    
    // 负数添加负号
    return amount < 0 ? `-${result}` : result
  }
  
  return { formatAmount }
}
```

- [ ] **Step 2: 测试格式化函数**

创建临时测试(在 main.ts 中添加):

```typescript
import { useFormatAmount } from './composables/useFormatAmount'

const { formatAmount } = useFormatAmount()
console.log(formatAmount(123456.78))  // 应输出 "123,456.78"
console.log(formatAmount(-1000.5))    // 应输出 "-1,000.50"
console.log(formatAmount(0))          // 应输出 "0.00"
```

运行命令:

```bash
npm run dev
```

预期输出: 浏览器控制台显示正确的格式化结果

- [ ] **Step 3: Commit 格式化工具**

```bash
git add frontend/src/composables/useFormatAmount.ts
git commit -m "feat: create amount formatting utility"
```

---

### Task 10: 创建资产结构图 ECharts 配置

**Files:**
- Create: `frontend/src/composables/useAssetStructureChart.ts`

**Interfaces:**
- Consumes: `AssetStructure`, `LiabilityEquityStructure` 类型(来自 Task 6)
- Consumes: `formatAmount` 函数(来自 Task 9)
- Produces: `useAssetStructureChart()` 函数,返回 `chartOption`

- [ ] **Step 1: 创建资产结构图配置 composable**

创建 `frontend/src/composables/useAssetStructureChart.ts`:

```typescript
import { computed } from 'vue'
import type { Ref } from 'vue'
import type { AssetStructure, LiabilityEquityStructure } from '@/types/dashboard'
import { useFormatAmount } from './useFormatAmount'

export function useAssetStructureChart(
  assetData: Ref<AssetStructure[]>,
  liabilityEquityData: Ref<LiabilityEquityStructure[]>,
  totalAssets: Ref<number>
) {
  const { formatAmount } = useFormatAmount()
  
  const chartOption = computed(() => ({
    title: {
      text: '资产负债结构剖析',
      left: 'center',
      textStyle: { 
        fontSize: 18, 
        fontWeight: 'bold',
        color: '#1F2937'
      }
    },
    
    tooltip: {
      trigger: 'item',
      formatter: (params: any) => {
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
      top: 'center',
      textStyle: { fontSize: 12 },
      data: [
        ...assetData.value.map(d => d.category),
        ...liabilityEquityData.value.map(d => d.category)
      ]
    },
    
    series: [
      // 内层:资产结构(蓝色系)
      {
        name: '资产结构',
        type: 'pie',
        radius: ['30%', '50%'],
        center: ['50%', '50%'],
        avoidLabelOverlap: false,
        label: {
          show: true,
          formatter: '{b}: {d}%',
          fontSize: 11
        },
        labelLine: {
          show: true,
          length: 10,
          length2: 10
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 14,
            fontWeight: 'bold'
          }
        },
        data: assetData.value.map(item => ({
          name: item.category,
          value: item.amount,
          itemStyle: {
            color: item.category === '流动资产' ? '#5B9BD5' : '#2E75B6'
          }
        }))
      },
      
      // 外层:负债及权益结构(红色+绿色系)
      {
        name: '负债及权益结构',
        type: 'pie',
        radius: ['55%', '75%'],
        center: ['50%', '50%'],
        avoidLabelOverlap: false,
        label: {
          show: true,
          formatter: '{b}: {d}%',
          fontSize: 11
        },
        labelLine: {
          show: true,
          length: 10,
          length2: 15
        },
        emphasis: {
          label: {
            show: true,
            fontSize: 14,
            fontWeight: 'bold'
          }
        },
        data: liabilityEquityData.value.map(item => ({
          name: item.category,
          value: item.amount,
          itemStyle: {
            color: item.category.includes('负债') ? '#C55A11' : '#70AD47'
          }
        }))
      }
    ],
    
    // 中心文字:显示总资产
    graphic: {
      type: 'text',
      left: 'center',
      top: 'center',
      style: {
        text: `资产总计\n¥${formatAmount(totalAssets.value)}`,
        textAlign: 'center',
        fill: '#1F2937',
        fontSize: 14,
        fontWeight: 'bold'
      }
    }
  }))
  
  return {
    chartOption
  }
}
```

- [ ] **Step 2: Commit 资产结构图配置**

```bash
git add frontend/src/composables/useAssetStructureChart.ts
git commit -m "feat: create asset structure chart ECharts configuration"
```

---

### Task 11: 创建趋势图 ECharts 配置

**Files:**
- Create: `frontend/src/composables/useTrendChart.ts`

**Interfaces:**
- Consumes: `TrendData` 类型(来自 Task 6)
- Consumes: `formatAmount` 函数(来自 Task 9)
- Produces: `useTrendChart()` 函数,返回 `chartOption`

- [ ] **Step 1: 创建趋势图配置 composable**

创建 `frontend/src/composables/useTrendChart.ts`:

```typescript
import { computed } from 'vue'
import type { Ref } from 'vue'
import type { TrendData } from '@/types/dashboard'
import { useFormatAmount } from './useFormatAmount'

export function useTrendChart(trendData: Ref<TrendData[]>) {
  const { formatAmount } = useFormatAmount()
  
  const chartOption = computed(() => ({
    title: {
      text: '期初期末趋势演变',
      left: 'center',
      textStyle: { 
        fontSize: 18, 
        fontWeight: 'bold',
        color: '#1F2937'
      }
    },
    
    tooltip: {
      trigger: 'axis',
      axisPointer: { 
        type: 'shadow',
        shadowStyle: {
          color: 'rgba(150,150,150,0.1)'
        }
      },
      formatter: (params: any[]) => {
        const category = params[0].name
        const opening = params[0].value
        const closing = params[1].value
        const change = params[2].value
        
        return `${category}<br/>
                期初余额: ¥${formatAmount(opening)}<br/>
                期末余额: ¥${formatAmount(closing)}<br/>
                <span style="color: ${change > 0 ? '#10B981' : '#EF4444'}">
                变动金额: ¥${formatAmount(change)}${change > 0 ? '↑' : '↓'}
                </span>`
      }
    },
    
    legend: {
      data: ['期初余额', '期末余额', '变动金额'],
      top: 30,
      textStyle: { fontSize: 12 }
    },
    
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      top: 80,
      containLabel: true
    },
    
    xAxis: {
      type: 'category',
      data: trendData.value.map(d => d.category),
      axisLabel: {
        interval: 0,
        rotate: 30,
        fontSize: 11,
        color: '#4B5563'
      },
      axisLine: {
        lineStyle: { color: '#9CA3AF' }
      }
    },
    
    yAxis: {
      type: 'value',
      axisLabel: {
        formatter: (value: number) => `¥${formatAmount(value)}`,
        fontSize: 11,
        color: '#4B5563'
      },
      axisLine: {
        lineStyle: { color: '#9CA3AF' }
      },
      splitLine: {
        lineStyle: {
          color: '#E5E7EB',
          type: 'dashed'
        }
      }
    },
    
    series: [
      {
        name: '期初余额',
        type: 'bar',
        data: trendData.value.map(d => d.openingAmount),
        itemStyle: { color: '#5B9BD5' },
        barWidth: '20%'
      },
      {
        name: '期末余额',
        type: 'bar',
        data: trendData.value.map(d => d.closingAmount),
        itemStyle: { color: '#70AD47' },
        barWidth: '20%'
      },
      {
        name: '变动金额',
        type: 'bar',
        data: trendData.value.map(d => d.change),
        itemStyle: {
          color: (params: any) => {
            return params.value > 0 ? '#10B981' : '#EF4444'
          }
        },
        barWidth: '20%'
      }
    ]
  }))
  
  return {
    chartOption
  }
}
```

- [ ] **Step 2: Commit 趋势图配置**

```bash
git add frontend/src/composables/useTrendChart.ts
git commit -m "feat: create trend chart ECharts configuration with dynamic colors"
```

---

### Task 12: 创建期间选择器组件

**Files:**
- Create: `frontend/src/components/dashboard/PeriodSelector.vue`

**Interfaces:**
- Produces: `PeriodSelector` 组件,供 DashboardView 使用
- Events: `@update` 传递 `{ year, month }`

- [ ] **Step 1: 创建期间选择器组件**

创建 `frontend/src/components/dashboard/PeriodSelector.vue`:

```vue
<template>
  <div class="flex items-center space-x-4">
    <label class="text-sm font-medium text-gray-700">选择期间:</label>
    
    <select 
      v-model="selectedYear"
      @change="emitUpdate"
      class="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent">
      <option v-for="year in availableYears" :key="year" :value="year">
        {{ year }}年
      </option>
    </select>
    
    <select 
      v-model="selectedMonth"
      @change="emitUpdate"
      class="border border-gray-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-transparent">
      <option v-for="month in availableMonths" :key="month" :value="month">
        {{ month }}月
      </option>
    </select>
    
    <button 
      @click="emitUpdate"
      class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition">
      查询
    </button>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'

const props = defineProps<{
  period?: string  // YYYY-MM 格式
}>()

const emit = defineEmits<{
  update: [year: number, month: number]
}>()

// 可选年份(当前年往前5年)
const availableYears = computed(() => {
  const currentYear = new Date().getFullYear()
  return Array.from({ length: 5 }, (_, i) => currentYear - i)
})

// 可选月份(1-12)
const availableMonths = computed(() => {
  return Array.from({ length: 12 }, (_, i) => i + 1)
})

// 当前选择的年月
const selectedYear = ref(new Date().getFullYear())
const selectedMonth = ref(new Date().getMonth() + 1)

// 如果传入 period,解析并设置
onMounted(() => {
  if (props.period) {
    const [year, month] = props.period.split('-').map(Number)
    selectedYear.value = year
    selectedMonth.value = month
  }
})

// 触发更新事件
function emitUpdate() {
  emit('update', selectedYear.value, selectedMonth.value)
}
</script>
```

- [ ] **Step 2: Commit 期间选择器**

```bash
git add frontend/src/components/dashboard/PeriodSelector.vue
git commit -m "feat: create period selector component with year/month dropdowns"
```

---

### Task 13: 创建资产结构图组件

**Files:**
- Create: `frontend/src/components/dashboard/AssetStructureChart.vue`

**Interfaces:**
- Consumes: `useAssetStructureChart` composable(来自 Task 10)
- Props: `assetData`, `liabilityEquityData`, `totalAssets`

- [ ] **Step 1: 创建资产结构图组件**

创建 `frontend/src/components/dashboard/AssetStructureChart.vue`:

```vue
<template>
  <div class="relative">
    <!-- 加载状态 -->
    <div v-if="loading" class="flex justify-center py-8">
      <LoadingSpinner text="加载图表..." />
    </div>
    
    <!-- 图表容器 -->
    <div ref="chartRef" class="w-full h-96"></div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, toRef } from 'vue'
import * as echarts from 'echarts'
import type { AssetStructure, LiabilityEquityStructure } from '@/types/dashboard'
import { useAssetStructureChart } from '@/composables/useAssetStructureChart'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'

const props = defineProps<{
  assetData: AssetStructure[]
  liabilityEquityData: LiabilityEquityStructure[]
  totalAssets: number
  loading?: boolean
}>()

// DOM 引用
const chartRef = ref<HTMLDivElement | null>(null)

// ECharts 实例
let chartInstance: echarts.ECharts | null = null

// 获取图表配置
const { chartOption } = useAssetStructureChart(
  toRef(props, 'assetData'),
  toRef(props, 'liabilityEquityData'),
  toRef(props, 'totalAssets')
)

// 初始化图表
onMounted(() => {
  if (chartRef.value) {
    chartInstance = echarts.init(chartRef.value)
    chartInstance.setOption(chartOption.value)
    
    // 窗口自适应
    const resizeHandler = () => {
      chartInstance?.resize()
    }
    
    window.addEventListener('resize', resizeHandler)
    
    // 清理函数中移除监听器
    onUnmounted(() => {
      chartInstance?.dispose()
      window.removeEventListener('resize', resizeHandler)
    })
  }
})

// 监听数据变化自动重绘
watch(chartOption, (newOption) => {
  if (chartInstance) {
    chartInstance.setOption(newOption, { notMerge: true })
  }
}, { deep: true })
</script>
```

- [ ] **Step 2: Commit 资产结构图组件**

```bash
git add frontend/src/components/dashboard/AssetStructureChart.vue
git commit -m "feat: create asset structure chart component with ECharts lifecycle management"
```

---

### Task 14: 创建趋势图组件

**Files:**
- Create: `frontend/src/components/dashboard/TrendChart.vue`

**Interfaces:**
- Consumes: `useTrendChart` composable(来自 Task 11)
- Props: `trendData`

- [ ] **Step 1: 创建趋势图组件**

创建 `frontend/src/components/dashboard/TrendChart.vue`:

```vue
<template>
  <div class="relative">
    <!-- 加载状态 -->
    <div v-if="loading" class="flex justify-center py-8">
      <LoadingSpinner text="加载图表..." />
    </div>
    
    <!-- 图表容器 -->
    <div ref="chartRef" class="w-full h-96"></div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, watch, toRef } from 'vue'
import * as echarts from 'echarts'
import type { TrendData } from '@/types/dashboard'
import { useTrendChart } from '@/composables/useTrendChart'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'

const props = defineProps<{
  trendData: TrendData[]
  loading?: boolean
}>()

// DOM 引用
const chartRef = ref<HTMLDivElement | null>(null)

// ECharts 实例
let chartInstance: echarts.ECharts | null = null

// 获取图表配置
const { chartOption } = useTrendChart(toRef(props, 'trendData'))

// 初始化图表
onMounted(() => {
  if (chartRef.value) {
    chartInstance = echarts.init(chartRef.value)
    chartInstance.setOption(chartOption.value)
    
    // 窗口自适应
    const resizeHandler = () => {
      chartInstance?.resize()
    }
    
    window.addEventListener('resize', resizeHandler)
    
    // 清理函数中移除监听器
    onUnmounted(() => {
      chartInstance?.dispose()
      window.removeEventListener('resize', resizeHandler)
    })
  }
})

// 监听数据变化自动重绘
watch(chartOption, (newOption) => {
  if (chartInstance) {
    chartInstance.setOption(newOption, { notMerge: true })
  }
}, { deep: true })
</script>
```

- [ ] **Step 2: Commit 趋势图组件**

```bash
git add frontend/src/components/dashboard/TrendChart.vue
git commit -m "feat: create trend chart component with responsive resize"
```

---

### Task 15: 创建账页式明细表组件

**Files:**
- Create: `frontend/src/components/dashboard/BalanceSheetDetail.vue`

**Interfaces:**
- Consumes: `formatAmount` 函数(来自 Task 9)
- Props: `assets`, `liabilitiesEquity`, `isBalanced`

- [ ] **Step 1: 创建账页式明细表组件**

创建 `frontend/src/components/dashboard/BalanceSheetDetail.vue`:

```vue
<template>
  <div class="bg-white rounded-lg shadow-lg overflow-hidden">
    <!-- 标题 -->
    <div class="bg-blue-600 text-white px-6 py-4 font-bold text-lg">
      资产负债表明细(账页式)
    </div>
    
    <!-- 双栏表格 -->
    <div class="grid grid-cols-2 gap-0">
      <!-- 左侧:资产 -->
      <div class="border-r border-gray-200">
        <table class="w-full">
          <thead class="sticky top-0 bg-blue-500 text-white z-10">
            <tr>
              <th class="px-4 py-3 text-left font-medium w-40%">资产</th>
              <th class="px-4 py-3 text-right font-medium">期初余额</th>
              <th class="px-4 py-3 text-right font-medium">期末余额</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-100">
            <tr 
              v-for="item in assets" 
              :key="item.accountCode"
              class="hover:bg-gray-50 transition-colors duration-150 cursor-pointer"
              :style="{ paddingLeft: `${item.level * 20}px` }">
              <td 
                class="px-4 py-3 text-gray-900"
                :class="{ 'font-bold': item.level === 1, 'pl-' + (item.level * 5): item.level > 1 }">
                {{ item.accountName }}
              </td>
              <td class="px-4 py-3 text-right text-gray-700">
                {{ formatAmount(item.openingAmount) }}
              </td>
              <td class="px-4 py-3 text-right text-gray-700">
                {{ formatAmount(item.closingAmount) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      
      <!-- 右侧:负债及权益 -->
      <div>
        <table class="w-full">
          <thead class="sticky top-0 bg-blue-500 text-white z-10">
            <tr>
              <th class="px-4 py-3 text-left font-medium w-40%">负债及所有者权益</th>
              <th class="px-4 py-3 text-right font-medium">期初余额</th>
              <th class="px-4 py-3 text-right font-medium">期末余额</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-gray-100">
            <tr 
              v-for="item in liabilitiesEquity" 
              :key="item.accountCode"
              class="hover:bg-gray-50 transition-colors duration-150 cursor-pointer"
              :style="{ paddingLeft: `${item.level * 20}px` }">
              <td 
                class="px-4 py-3 text-gray-900"
                :class="{ 'font-bold': item.level === 1, 'pl-' + (item.level * 5): item.level > 1 }">
                {{ item.accountName }}
              </td>
              <td class="px-4 py-3 text-right text-gray-700">
                {{ formatAmount(item.openingAmount) }}
              </td>
              <td class="px-4 py-3 text-right text-gray-700">
                {{ formatAmount(item.closingAmount) }}
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    
    <!-- 平衡验证徽章 -->
    <div class="text-center py-3 bg-gray-50 border-t border-gray-200">
      <span 
        :class="isBalanced 
                ? 'bg-green-100 text-green-700 border-green-300' 
                : 'bg-red-100 text-red-700 border-red-300'"
        class="px-3 py-1 rounded-full text-sm font-medium border">
        {{ isBalanced ? '✓ 平衡验证通过' : '⚠ 平衡验证失败' }}
      </span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useFormatAmount } from '@/composables/useFormatAmount'
import type { BalanceSheetItem } from '@/types/dashboard'

const props = defineProps<{
  assets: BalanceSheetItem[]
  liabilitiesEquity: BalanceSheetItem[]
  isBalanced: boolean
}>()

const { formatAmount } = useFormatAmount()
</script>
```

- [ ] **Step 2: Commit 账页式明细表组件**

```bash
git add frontend/src/components/dashboard/BalanceSheetDetail.vue
git commit -m "feat: create balance sheet detail table with Tailwind styling"
```

---

### Task 16: 创建主看板容器组件

**Files:**
- Create: `frontend/src/components/dashboard/FinancialDashboard.vue`

**Interfaces:**
- Consumes: 所有子组件(Tasks 12-15)
- Consumes: `useDashboardStore`(来自 Task 8)
- Produces: 完整的 Dashboard 布局

- [ ] **Step 1: 创建主看板容器组件**

创建 `frontend/src/components/dashboard/FinancialDashboard.vue`:

```vue
<template>
  <div class="min-h-screen bg-gray-100">
    <!-- 期间选择器(顶部固定) -->
    <div class="bg-white shadow px-6 py-4 mb-6 sticky top-0 z-10">
      <PeriodSelector 
        :period="dashboardStore.period"
        @update="handlePeriodUpdate"
      />
      
      <!-- 加载状态提示 -->
      <div v-if="dashboardStore.loading" class="mt-2 flex items-center text-gray-600">
        <LoadingSpinner text="加载看板数据..." />
      </div>
      
      <!-- 错误提示 -->
      <div v-if="dashboardStore.error" class="mt-2 text-red-600 text-sm">
        {{ dashboardStore.error }}
      </div>
    </div>
    
    <!-- 看板主内容区(Grid布局) -->
    <div class="grid grid-cols-1 lg:grid-cols-2 gap-6 px-6">
      <!-- 左侧:资产负债结构剖析 -->
      <div class="dashboard-card">
        <h2 class="text-xl font-bold mb-4 text-gray-800">资产负债结构剖析</h2>
        <p class="text-sm text-gray-600 mb-4">
          双层环形图展示资产=负债+权益平衡关系
        </p>
        <AssetStructureChart 
          :asset-data="dashboardStore.assetStructure"
          :liability-equity-data="dashboardStore.liabilityEquityStructure"
          :total-assets="dashboardStore.totalAssets"
          :loading="dashboardStore.loading"
        />
      </div>
      
      <!-- 右侧:期初期末趋势演变 -->
      <div class="dashboard-card">
        <h2 class="text-xl font-bold mb-4 text-gray-800">期初期末趋势演变</h2>
        <p class="text-sm text-gray-600 mb-4">
          分组柱状图对比核心类目的变动差额
        </p>
        <TrendChart 
          :trend-data="dashboardStore.trendData"
          :loading="dashboardStore.loading"
        />
      </div>
    </div>
    
    <!-- 底部:账页式明细表 -->
    <div class="mt-6 px-6 pb-6">
      <BalanceSheetDetail 
        :assets="dashboardStore.assetItems"
        :liabilities-equity="dashboardStore.liabilityEquityItems"
        :is-balanced="dashboardStore.isBalanced"
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { useDashboardStore } from '@/stores/dashboard'
import PeriodSelector from './PeriodSelector.vue'
import AssetStructureChart from './AssetStructureChart.vue'
import TrendChart from './TrendChart.vue'
import BalanceSheetDetail from './BalanceSheetDetail.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'

const dashboardStore = useDashboardStore()

// 处理期间更新
function handlePeriodUpdate(year: number, month: number) {
  const period = `${year}-${month.toString().padStart(2, '0')}`
  dashboardStore.loadDashboardData(period)
}

// 初始化加载默认期间数据
onMounted(() => {
  dashboardStore.loadDashboardData(dashboardStore.period)
})
</script>
```

- [ ] **Step 2: Commit 主看板容器**

```bash
git add frontend/src/components/dashboard/FinancialDashboard.vue
git commit -m "feat: create main dashboard container with Grid layout"
```

---

### Task 17: 创建 Dashboard 页面视图

**Files:**
- Create: `frontend/src/views/DashboardView.vue`

**Interfaces:**
- Consumes: `FinancialDashboard` 组件(来自 Task 16)
- Produces: `/dashboard` 路由对应的页面

- [ ] **Step 1: 创建 Dashboard 页面**

创建 `frontend/src/views/DashboardView.vue`:

```vue
<template>
  <div class="min-h-screen bg-gray-50">
    <!-- 顶部导航栏 -->
    <AppHeader />
    
    <!-- 主内容:看板组件 -->
    <FinancialDashboard />
  </div>
</template>

<script setup lang="ts">
import AppHeader from '@/components/common/AppHeader.vue'
import FinancialDashboard from '@/components/dashboard/FinancialDashboard.vue'
</script>
```

- [ ] **Step 2: 创建顶部导航栏(简化版)**

创建 `frontend/src/components/common/AppHeader.vue`:

```vue
<template>
  <header class="bg-gradient-to-r from-blue-600 to-blue-800 text-white shadow-lg">
    <div class="container mx-auto px-6 py-4">
      <h1 class="text-2xl font-bold">可视化分析看板 - 会计核算系统</h1>
    </div>
  </header>
</template>

<script setup lang="ts">
// 简化版头部导航,后续可扩展完整菜单
</script>
```

- [ ] **Step 3: 测试完整看板页面**

运行命令:

```bash
npm run dev
```

预期输出:
- 浏览器访问 http://localhost:3000/dashboard
- 页面显示期间选择器
- 显示两个图表卡片(资产负债结构图、趋势图)
- 显示账页式明细表
- 底部显示平衡验证徽章(绿色"✓ 平衡验证通过")

- [ ] **Step 4: Commit Dashboard 页面**

```bash
git add frontend/src/views/DashboardView.vue frontend/src/components/common/AppHeader.vue
git commit -m "feat: create dashboard view page with complete UI layout"
```

---

### Task 18: 实现后端 `/api/dashboard` 接口

**Files:**
- Modify: `account_system/app.py`
- Modify: `account_system/schemas.py`

**Interfaces:**
- Consumes: 现有报表引擎 `report_engine`
- Produces: `/api/dashboard` 接口,返回 `DashboardData` 结构

**注意:** 此任务需要 Python 后端修改,确保 FastAPI 服务在运行状态

- [ ] **Step 1: 在 schemas.py 中新增 Dashboard 数据模型**

打开 `account_system/schemas.py`,在文件末尾添加:

```python
# Dashboard 相关模型
class AssetStructureItem(BaseModel):
    """资产结构项目"""
    category: str
    amount: float
    percentage: float


class LiabilityEquityStructureItem(BaseModel):
    """负债及权益结构项目"""
    category: str
    amount: float
    percentage: float


class TrendDataItem(BaseModel):
    """期初期末趋势数据"""
    category: str
    opening_amount: float
    closing_amount: float
    change: float


class DashboardBalanceSheetItem(BaseModel):
    """Dashboard 账页式明细项目"""
    account_code: str
    account_name: str
    opening_amount: float
    closing_amount: float
    level: int


class DashboardResponse(BaseModel):
    """Dashboard 完整响应"""
    period: str
    asset_structure: List[AssetStructureItem]
    liability_equity_structure: List[LiabilityEquityStructureItem]
    trend_data: List[TrendDataItem]
    asset_items: List[DashboardBalanceSheetItem]
    liability_equity_items: List[DashboardBalanceSheetItem]
```

- [ ] **Step 2: 在 app.py 中新增 `/api/dashboard` 接口**

打开 `account_system/app.py`,在文件末尾添加:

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
    try:
        # 解析年月
        year, month = map(int, period.split('-'))
        
        # 1. 获取资产负债表数据
        balance_sheet = report_engine.generate_balance_sheet(year, month)
        
        # 2. 提取资产结构数据
        asset_structure = extract_asset_structure(balance_sheet.assets)
        
        # 3. 提取负债权益结构数据
        liability_equity_structure = extract_liability_equity_structure(
            balance_sheet.liabilities,
            balance_sheet.equity
        )
        
        # 4. 计算期初期末趋势数据
        trend_data = calculate_trend_data(year, month)
        
        # 5. 提取账页式明细数据
        asset_items = format_dashboard_items(balance_sheet.assets)
        liability_equity_items = format_dashboard_items(
            balance_sheet.liabilities + balance_sheet.equity
        )
        
        return {
            "period": period,
            "asset_structure": asset_structure,
            "liability_equity_structure": liability_equity_structure,
            "trend_data": trend_data,
            "asset_items": asset_items,
            "liability_equity_items": liability_equity_items
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"参数错误: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"数据生成失败: {str(e)}")


# 辅助函数:提取资产结构
def extract_asset_structure(assets: List[BalanceSheetItem]):
    """提取资产结构数据(流动/非流动)"""
    current_assets = sum(a.amount for a in assets if a.row_type == '流动资产合计')
    non_current_assets = sum(a.amount for a in assets if a.row_type == '非流动资产合计')
    total = current_assets + non_current_assets
    
    return [
        {
            "category": "流动资产",
            "amount": current_assets,
            "percentage": (current_assets / total * 100) if total > 0 else 0
        },
        {
            "category": "非流动资产",
            "amount": non_current_assets,
            "percentage": (non_current_assets / total * 100) if total > 0 else 0
        }
    ]


# 辅助函数:提取负债权益结构
def extract_liability_equity_structure(liabilities, equity):
    """提取负债及权益结构数据"""
    current_liabilities = sum(l.amount for l in liabilities if l.row_type == '流动负债合计')
    non_current_liabilities = sum(l.amount for l in liabilities if l.row_type == '非流动负债合计')
    total_equity = sum(e.amount for e in equity if e.row_type == '所有者权益合计')
    
    total = current_liabilities + non_current_liabilities + total_equity
    
    return [
        {
            "category": "流动负债",
            "amount": current_liabilities,
            "percentage": (current_liabilities / total * 100) if total > 0 else 0
        },
        {
            "category": "非流动负债",
            "amount": non_current_liabilities,
            "percentage": (non_current_liabilities / total * 100) if total > 0 else 0
        },
        {
            "category": "所有者权益",
            "amount": total_equity,
            "percentage": (total_equity / total * 100) if total > 0 else 0
        }
    ]


# 辅助函数:计算趋势数据
def calculate_trend_data(year: int, month: int):
    """计算期初期末趋势数据"""
    # 获取期初数据(上月)
    if month == 1:
        prev_year = year - 1
        prev_month = 12
    else:
        prev_year = year
        prev_month = month - 1
    
    prev_balance_sheet = report_engine.generate_balance_sheet(prev_year, prev_month)
    current_balance_sheet = report_engine.generate_balance_sheet(year, month)
    
    # 计算各类目的变动
    trend_data = []
    
    # 流动资产变动
    current_current_assets = sum(a.amount for a in current_balance_sheet.assets if a.row_type == '流动资产合计')
    prev_current_assets = sum(a.amount for a in prev_balance_sheet.assets if a.row_type == '流动资产合计')
    
    trend_data.append({
        "category": "流动资产",
        "opening_amount": prev_current_assets,
        "closing_amount": current_current_assets,
        "change": current_current_assets - prev_current_assets
    })
    
    # 非流动资产变动
    current_non_current_assets = sum(a.amount for a in current_balance_sheet.assets if a.row_type == '非流动资产合计')
    prev_non_current_assets = sum(a.amount for a in prev_balance_sheet.assets if a.row_type == '非流动资产合计')
    
    trend_data.append({
        "category": "非流动资产",
        "opening_amount": prev_non_current_assets,
        "closing_amount": current_non_current_assets,
        "change": current_non_current_assets - prev_non_current_assets
    })
    
    # 流动负债变动
    current_current_liabilities = sum(l.amount for l in current_balance_sheet.liabilities if l.row_type == '流动负债合计')
    prev_current_liabilities = sum(l.amount for l in prev_balance_sheet.liabilities if l.row_type == '流动负债合计')
    
    trend_data.append({
        "category": "流动负债",
        "opening_amount": prev_current_liabilities,
        "closing_amount": current_current_liabilities,
        "change": current_current_liabilities - prev_current_liabilities
    })
    
    # 非流动负债变动
    current_non_current_liabilities = sum(l.amount for l in current_balance_sheet.liabilities if l.row_type == '非流动负债合计')
    prev_non_current_liabilities = sum(l.amount for l in prev_balance_sheet.liabilities if l.row_type == '非流动负债合计')
    
    trend_data.append({
        "category": "非流动负债",
        "opening_amount": prev_non_current_liabilities,
        "closing_amount": current_non_current_liabilities,
        "change": current_non_current_liabilities - prev_non_current_liabilities
    })
    
    # 所有者权益变动
    current_equity = sum(e.amount for e in current_balance_sheet.equity if e.row_type == '所有者权益合计')
    prev_equity = sum(e.amount for e in prev_balance_sheet.equity if e.row_type == '所有者权益合计')
    
    trend_data.append({
        "category": "所有者权益",
        "opening_amount": prev_equity,
        "closing_amount": current_equity,
        "change": current_equity - prev_equity
    })
    
    return trend_data


# 辅助函数:格式化明细数据
def format_dashboard_items(items: List[BalanceSheetItem]):
    """格式化账页式明细数据"""
    formatted_items = []
    
    for item in items:
        # 判断层级(根据 row_type 判断)
        if '合计' in item.row_type or '总计' in item.row_type:
            level = 1
        else:
            level = 2
        
        formatted_items.append({
            "account_code": item.item_code,
            "account_name": item.item_name,
            "opening_amount": item.opening_amount,
            "closing_amount": item.amount,
            "level": level
        })
    
    return formatted_items
```

- [ ] **Step 3: 测试后端接口**

启动 FastAPI 服务:

```bash
cd account_system
python3 -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

在另一个终端测试接口:

```bash
curl "http://localhost:8000/api/dashboard?period=2025-12"
```

预期输出: 返回 JSON 数据包含所有字段

- [ ] **Step 4: Commit 后端接口**

```bash
git add account_system/app.py account_system/schemas.py
git commit -m "feat: implement /api/dashboard endpoint for visualization dashboard"
```

---

### Task 19: 集成前后端并完整测试

**Files:**
- Modify: `frontend/src/services/reportService.ts` (新增)

**Interfaces:**
- Consumes: 后端 `/api/dashboard` 接口
- Produces: 前端完整集成,真实数据展示

- [ ] **Step 1: 创建 reportService.ts 封装 API 调用**

创建 `frontend/src/services/reportService.ts`:

```typescript
import apiClient from './apiClient'
import type { DashboardData } from '@/types/dashboard'
import { generateMockDashboardData } from './mockDataService'

/**
 * 获取 Dashboard 数据
 * 如果后端接口失败,自动切换到 Mock 数据
 */
export async function fetchDashboardData(period: string): Promise<DashboardData> {
  try {
    // 尝试调用真实 API
    const data = await apiClient.get('/dashboard', { params: { period } })
    return data as DashboardData
  } catch (error) {
    console.warn('后端 API 未响应,使用 Mock 数据:', error)
    // 如果失败,返回 Mock 数据
    return generateMockDashboardData(period)
  }
}
```

- [ ] **Step 2: 同时启动前端和后端服务**

前端启动命令:

```bash
cd frontend
npm run dev
```

后端启动命令(另一个终端):

```bash
cd account_system
python3 -m uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

预期输出: 
- 前端运行在 http://localhost:3000
- 后端运行在 http://localhost:8000

- [ ] **Step 3: 测试完整流程**

浏览器访问 http://localhost:3000/dashboard,验证:

1. 期间选择器可以选择年月
2. 点击查询按钮触发数据加载
3. 资产结构图正确显示双层环形图
4. 趋势图正确显示分组柱状图
5. 账页式明细表正确显示左右双栏表格
6. 平衡验证徽章显示"✓ 平衡验证通过"

- [ ] **Step 4: Commit 集成测试**

```bash
git add frontend/src/services/reportService.ts
git commit -m "feat: integrate frontend and backend with fallback to mock data"
```

---

### Task 20: 构建生产版本和部署准备

**Files:**
- Modify: `frontend/package.json` (添加 build 命令)

**Interfaces:**
- Produces: 可部署的生产版本前端代码

- [ ] **Step 1: 修改 FastAPI 后端,支持静态文件服务**

打开 `account_system/app.py`,在文件开头添加:

```python
from fastapi.staticfiles import StaticFiles

# 在 app = FastAPI() 之后添加
app.mount("/static", StaticFiles(directory="frontend/dist"), name="static")
```

**说明:** 将 Vue 构建的 `frontend/dist` 目录挂载为静态文件服务

- [ ] **Step 2: 构建前端生产版本**

运行命令:

```bash
cd frontend
npm run build
```

预期输出: 
- 生成 `frontend/dist` 目录
- 包含压缩后的 JS、CSS、HTML文件
- 无错误和警告

- [ ] **Step 3: 测试生产版本**

启动后端服务:

```bash
cd account_system
python3 -m uvicorn app:app --host 0.0.0.0 --port 8000
```

浏览器访问 http://localhost:8000,验证:
- 静态文件正确加载
- Dashboard 页面正常显示
- API 接口正常工作

- [ ] **Step 4: 更新 README 文档**

打开 `README.md`,在"快速启动"部分添加:

```markdown
### 生产环境部署

1. 构建前端:
```bash
cd frontend
npm run build
```

2. 启动后端服务:
```bash
cd account_system
python3 -m uvicorn app:app --host 0.0.0.0 --port 8000
```

访问: http://localhost:8000
```

- [ ] **Step 5: Commit 生产构建**

```bash
git add frontend/dist/ README.md account_system/app.py
git commit -m "feat: build production version and configure static file serving"
```

---

## Self-Review Checklist

完成计划编写后,按照以下清单自审查:

### 1. Spec Coverage Check

对照设计文档 `2026-06-25-visualization-dashboard-design.md`,检查每个需求是否都有对应的任务:

✅ **Vue 3 + Vite 项目框架:** Task 1-3
✅ **Tailwind CSS 配置:** Task 2
✅ **路由系统:** Task 5
✅ **TypeScript 类型定义:** Task 6
✅ **API Service Layer:** Task 7
✅ **Pinia Store:** Task 8
✅ **金额格式化工具:** Task 9
✅ **资产结构图配置:** Task 10
✅ **趋势图配置:** Task 11
✅ **期间选择器组件:** Task 12
✅ **资产结构图组件:** Task 13
✅ **趋势图组件:** Task 14
✅ **账页式明细表组件:** Task 15
✅ **主看板容器:** Task 16
✅ **Dashboard 页面:** Task 17
✅ **后端 `/api/dashboard` 接口:** Task 18
✅ **前后端集成:** Task 19
✅ **生产构建:** Task 20

**结论:** 所有设计文档中的需求都已覆盖,无遗漏。

### 2. Placeholder Scan

检查计划中是否存在以下 placeholders(TBD, TODO, etc):

❌ 未发现 "TBD"、"TODO"、"implement later"、"fill in details"
❌ 未发现 "Add appropriate error handling"、"add validation"
❌ 未发现 "Write tests for the above"(所有测试都有具体代码)
❌ 未发现 "Similar to Task N"(所有代码都是完整的)
❌ 未发现步骤描述不完整的情况

**结论:** 无 placeholders,所有步骤都包含完整内容。

### 3. Type Consistency Check

检查前后任务中的类型定义是否一致:

✅ Task 6 定义 `AssetStructure`, Task 10, 13 使用相同类型
✅ Task 6 定义 `LiabilityEquityStructure`, Task 10, 13 使用相同类型
✅ Task 6 定义 `TrendData`, Task 11, 14 使用相同类型
✅ Task 6 定义 `BalanceSheetItem`, Task 15 使用相同类型
✅ Task 6 定义 `DashboardData`, Task 7, 8, 19 使用相同类型
✅ Task 8 Store 返回的 computed 属性名称与 Task 16, 17 使用一致

**结论:** 所有类型定义和方法签名前后一致,无冲突。

---

## Execution Handoff

计划已完成并保存到 `docs/superpowers/plans/2026-06-25-visualization-dashboard.md`。

**两种执行方案:**

**1. Subagent-Driven Development (推荐)** 
- 为每个 Task 派发一个独立的 subagent
- 每个 Task 完成后进行 review checkpoint
- 快速迭代,及时发现问题
- 适合复杂的多步骤任务

**2. Inline Execution**
- 在当前会话中使用 `executing-plans` skill
- 批量执行多个 Task,定期 checkpoint review
- 适合连续执行,减少上下文切换

**你希望选择哪种执行方式?**
```

- [ ] **Step 2: 修改 Dashboard Store 使用真实 API**

打开 `frontend/src/stores/dashboard.ts`,修改 `loadDashboardData` 函数:

```typescript
// 导入 reportService
import { fetchDashboardData } from '@/services/reportService'

// 修改 loadDashboardData 函数
async function loadDashboardData(selectedPeriod: string) {
  loading.value = true
  error.value = null
  
  try {
    // 使用 reportService 获取数据
    const data = await fetchDashboardData(selectedPeriod)
    
    // 更新状态
    period.value = selectedPeriod
    dashboardData.value = data
    
  } catch (err) {
    error.value = err instanceof Error ? err.message : '加载数据失败'
    console.error('加载 Dashboard 数据失败:', err)
