# 可视化分析看板深度重构实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 将现有"会计报表"模块重构为Vue应用，实现表格明细与可视化看板的视图切换，并升级可视化看板为具备商业诊断价值的财务大屏。

**Architecture:** 采用 Vue 3 Composition API + Element Plus + ECharts 5.x + Pinia 状态管理。通过 `/reports` 路由承载主容器 `ReportsView.vue`，内部通过 Element Plus Tabs 切换"表格明细"和"可视化看板"两个视图。可视化看板采用三层 Grid 布局，包含 KPI 诊断卡片、矩形树图、动态平衡图、瀑布图和趋势图共 5 种图表。

**Tech Stack:** Vue 3 + TypeScript + Element Plus + Tailwind CSS + ECharts 5.x + Pinia + FastAPI + SQLite

**Design Spec:** 参考 `docs/superpowers/specs/2026-06-25-advanced-dashboard-refactoring-design.md`

## Global Constraints

- 资产负债表必须进行恒等校验：资产 = 负债 + 所有者权益（误差 < 0.01 元）
- 所有金额字段必须右对齐，千分位格式化，保留两位小数
- KPI 预警阈值从用户配置读取，默认使用行业标准值
- 可视化看板必须支持 Mock 数据回退（无凭证时显示演示数据水印）
- 图表必须支持响应式适配（桌面 ≥1024px / 平板 ≥768px / 移动 <768px）
- 结束期间不能小于起始期间（前端 + 后端双重校验）

---

## 文件结构

### 前端新增文件

```
frontend/src/
├── views/
│   └── ReportsView.vue                 # 主容器（Tabs 切换）
├── components/reports/
│   ├── TableDetailView.vue             # 表格明细视图
│   ├── AdvancedDashboard.vue           # 可视化看板容器
│   ├── KPICards.vue                    # KPI 诊断卡片（4个）
│   ├── AssetTreemap.vue               # 矩形树图（含钻取）
│   ├── BalanceComparisonChart.vue      # 动态平衡图（双向柱状）
│   ├── WorkingCapitalWaterfall.vue     # 营运资金瀑布图
│   ├── TrendAnalysisChart.vue          # 期初期末多维趋势图
│   └── ThresholdDialog.vue             # 预警阈值配置弹窗
├── composables/
│   ├── useKPICalculator.ts             # KPI 计算函数
│   ├── useTreemapChart.ts              # Treemap ECharts 配置
│   ├── useBalanceComparisonChart.ts    # 平衡图 ECharts 配置
│   ├── useWaterfallChart.ts            # 瀑布图 ECharts 配置
│   └── useTrendChart.ts               # 趋势图 ECharts 配置
├── stores/
│   └── thresholds.ts                   # Pinia 阈值配置 Store
├── types/
│   ├── reports.ts                      # 报表相关 TypeScript 类型
│   └── thresholds.ts                   # 阈值配置类型
```

### 前端修改文件

```
frontend/src/
├── router/index.ts                     # 新增 /reports 路由
├── services/
│   ├── reportService.ts                # 扩展 dashboard API 调用
│   └── mockDataService.ts              # 扩展 Mock 数据（二级科目+趋势）
```

### 后端修改文件

```
account_system/
├── app.py                              # 扩展 /api/dashboard，新增阈值配置 API
├── schemas.py                          # 扩展 DashboardData 模型
```

---

## 第一阶段：基础架构重构

### Task 1: 创建 /reports 路由和主容器

**Files:**
- Modify: `frontend/src/router/index.ts`
- Create: `frontend/src/views/ReportsView.vue`
- Test: 路由可访问，Tab 可切换

**Interfaces:**
- Consumes: 无
- Produces: `/reports` 路由，`ReportsView.vue` 主容器

- [ ] **Step 1: 在 router/index.ts 中添加 /reports 路由**

```typescript
{
  path: '/reports',
  name: 'Reports',
  component: () => import('@/views/ReportsView.vue'),
  meta: { title: '会计报表' }
}
```

- [ ] **Step 2: 创建 ReportsView.vue 主容器骨架**

包含：
- 顶部控制栏：期间选择器（`el-date-picker` ×2）+ 阈值设置按钮（Gear Icon）
- Element Plus `<el-tabs>` 组件，两个 Tab：「表格明细」「可视化看板」
- 两个 `<el-tab-pane>` 分别包裹 `TableDetailView` 和 `AdvancedDashboard`
- 监听期间变化，通过 `provide`/`inject` 向子组件传递期间数据
- 结束期间校验：`endPeriod < startPeriod` 时弹出 `ElMessage.warning`

- [ ] **Step 3: 提交**

```bash
git add frontend/src/router/index.ts frontend/src/views/ReportsView.vue
git commit -m "feat: add /reports route and ReportsView main container"
```

---

### Task 2: 创建 TypeScript 类型定义

**Files:**
- Create: `frontend/src/types/reports.ts`
- Create: `frontend/src/types/thresholds.ts`
- Test: TypeScript 编译通过

**Interfaces:**
- Consumes: 无
- Produces: 报表和阈值 TypeScript 类型

- [ ] **Step 1: 创建 reports.ts 类型文件**

```typescript
// 科目明细
export interface AccountDetail {
  code: string
  name: string
  amount: number
  children?: AccountDetail[]
}

// 资产/负债结构
export interface StructureItem {
  category: string
  amount: number
}

// 趋势数据点
export interface TrendDataPoint {
  period: string
  openingBalance: number
  closingBalance: number
}

// Dashboard 完整数据
export interface DashboardData {
  assetStructure: StructureItem[]
  liabilityEquityStructure: StructureItem[]
  trendData: TrendDataPoint[]
  accountDetails: Record<string, AccountDetail>
  totalAssets: number
  totalLiabilities: number
  totalEquity: number
}

// KPI 指标
export interface KPIData {
  debtAssetRatio: number        // 资产负债率（%）
  currentRatio: number           // 流动比率
  roe: number                    // 净资产收益率（%）
  workingCapital: number         // 营运资金
}
```

- [ ] **Step 2: 创建 thresholds.ts 类型文件**

```typescript
export interface ThresholdConfig {
  currentRatioWarning: number       // 流动比率预警阈值（默认 1.5）
  currentRatioDanger: number        // 流动比率危险阈值（默认 1.0）
  debtAssetRatioWarning: number     // 资产负债率预警阈值（默认 70%）
  debtAssetRatioDanger: number      // 资产负债率危险阈值（默认 85%）
  roeWarning: number                // ROE 预警阈值（默认 5%）
  roeDanger: number                 // ROE 危险阈值（默认 0%）
}

export interface ThresholdsState {
  thresholds: ThresholdConfig | null
  loading: boolean
  error: string | null
}
```

- [ ] **Step 3: 提交**

```bash
git add frontend/src/types/reports.ts frontend/src/types/thresholds.ts
git commit -m "feat: add TypeScript types for reports and thresholds"
```

---

### Task 3: 实现 TableDetailView.vue（表格明细视图）

**Files:**
- Create: `frontend/src/components/reports/TableDetailView.vue`
- Test: 三张报表展示正确，数据与原 HTML 版本一致

**Interfaces:**
- Consumes: 报表 API（`/api/reports/trial-balance`, `/api/reports/balance-sheet`, `/api/reports/income-statement`）
- Produces: 表格明细视图（树形科目余额表 + 左右双栏资产负债表 + 利润表）

- [ ] **Step 1: 创建 TableDetailView.vue 文件**

功能复刻原有 HTML 页面的三张报表：
- **科目余额表**：使用 `el-table` + 展开行实现树形表格，支持层级缩进、按需展开子科目
- **资产负债表**：左右双栏账页式布局，资产在左、负债和权益在右
- **利润表**：单栏明细表，阶梯式显示（毛利 → 营业利润 → 利润总额 → 净利润）
- 从父组件 `inject` 期间范围，自动 reload
- 金额格式化：右对齐、千分位、两位小数，负数红色括号显示

- [ ] **Step 2: 实现 loadTrialBalance / loadBalanceSheet / loadIncomeStatement 方法**

分别调用三个后端 API，处理 loading/error 状态

- [ ] **Step 3: 实现金额格式化函数（千分位 + 右对齐 + 负数额色）**

```typescript
const formatAmount = (amount: number): string => {
  if (amount === 0) return '-'
  const abs = Math.abs(amount).toLocaleString('zh-CN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })
  return amount < 0 ? `(${abs})` : abs
}
```

- [ ] **Step 4: 提交**

```bash
git add frontend/src/components/reports/TableDetailView.vue
git commit -m "feat: implement TableDetailView with 3 financial reports"
```

---

### Task 4: 扩展后端 Dashboard API

**Files:**
- Modify: `account_system/app.py`
- Modify: `account_system/schemas.py`
- Test: API 返回正确的二级科目明细数据

**Interfaces:**
- Consumes: `BalanceSheetGenerator`, `AccountBalanceEngine`
- Produces: 扩展的 `/api/dashboard` 端点，新增 `accountDetails` 字段

- [ ] **Step 1: 在 schemas.py 中扩展 DashboardData 模型**

新增字段：
- `assetStructure`: 一级资产大类及其金额
- `liabilityEquityStructure`: 一级负债/权益大类及其金额
- `trendData`: 期初期末趋势数组
- `accountDetails`: `Dict[str, AccountDetail]` — 包含二级科目明细

- [ ] **Step 2: 在 app.py 中扩展 get_dashboard 端点**

新增参数：`level: int = Query(default=2)`

核心逻辑：
```python
# 计算资产/负债结构（一级科目）
asset_structure = _calculate_structure(balance_sheet['assets'], engine, period)

# 获取二级科目明细
account_details = _get_account_details(engine, period, level)

# 计算多期间趋势数据
trend_data = _calculate_trend(engine, start_period, end_period)
```

- [ ] **Step 3: 添加后端日期校验**

```python
if end_period < start_period:
    raise HTTPException(status_code=400, detail="结束期间不能小于起始期间")
```

- [ ] **Step 4: 测试 API**

```bash
curl "http://localhost:8000/api/dashboard?start_period=2026-01&end_period=2026-06&level=2"
```

- [ ] **Step 5: 提交**

```bash
git add account_system/app.py account_system/schemas.py
git commit -m "feat: extend dashboard API with accountDetails and trend data"
```

---

### Task 5: 创建阈值配置 API 和 Pinia Store

**Files:**
- Modify: `account_system/app.py` — 新增 `GET/POST /api/config/thresholds`
- Create: `frontend/src/stores/thresholds.ts`
- Test: API 可读写阈值，Store 状态正确

**Interfaces:**
- Consumes: 无
- Produces: 阈值配置 API、`useThresholdsStore`

- [ ] **Step 1: 在后端添加阈值配置 API**

```python
@app.get("/api/config/thresholds")
def get_thresholds():
    """获取用户预警阈值配置，未配置时返回默认值"""

@app.post("/api/config/thresholds")
def save_thresholds(config: ThresholdConfig):
    """保存用户预警阈值配置"""
```

阈值默认值：
```json
{
  "currentRatioWarning": 1.5,
  "currentRatioDanger": 1.0,
  "debtAssetRatioWarning": 70,
  "debtAssetRatioDanger": 85,
  "roeWarning": 5,
  "roeDanger": 0
}
```

- [ ] **Step 2: 创建 thresholds.ts Pinia Store**

```typescript
export const useThresholdsStore = defineStore('thresholds', () => {
  const thresholds = ref<ThresholdConfig | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  async function fetchThresholds() { /* GET /api/config/thresholds */ }
  async function updateThresholds(config: ThresholdConfig) { /* POST /api/config/thresholds */ }

  return { thresholds, loading, error, fetchThresholds, updateThresholds }
})
```

- [ ] **Step 3: 提交**

```bash
git add account_system/app.py frontend/src/stores/thresholds.ts
git commit -m "feat: add threshold config API and Pinia store"
```

---

### Task 6: 扩展 Mock 数据服务

**Files:**
- Modify: `frontend/src/services/mockDataService.ts`
- Test: Mock 数据符合会计恒等式

**Interfaces:**
- Consumes: 无
- Produces: 符合恒等式的 Mock 数据（含二级科目 + 多期间趋势）

- [ ] **Step 1: 添加二级科目 Mock 数据**

```typescript
const mockAccountDetails = {
  '1001': { name: '库存现金', amount: 50000, children: [] },
  '1002': {
    name: '银行存款',
    amount: 450000,
    children: [
      { code: '100201', name: '工商银行', amount: 300000 },
      { code: '100202', name: '建设银行', amount: 150000 },
    ]
  },
  // ...更多科目
}
```

- [ ] **Step 2: 添加多期间趋势 Mock 数据**

```typescript
const mockTrendData = [
  { period: '2026-01', openingBalance: 1800000, closingBalance: 1850000 },
  { period: '2026-02', openingBalance: 1850000, closingBalance: 1880000 },
  // ...6个月数据
]
```

- [ ] **Step 3: 添加恒等式校验**

所有 Mock 数据必须满足：`totalAssets === totalLiabilities + totalEquity`

- [ ] **Step 4: 提交**

```bash
git add frontend/src/services/mockDataService.ts
git commit -m "feat: extend mock data with account details and trend data"
```

---

## 第二阶段：核心图表开发

### Task 7: 实现 KPI 计算函数

**Files:**
- Create: `frontend/src/composables/useKPICalculator.ts`
- Test: 计算结果准确

**Interfaces:**
- Consumes: `DashboardData`
- Produces: `KPIData`（4个诊断指标）

- [ ] **Step 1: 创建 useKPICalculator.ts**

核心公式：
```typescript
// 资产负债率
debtAssetRatio = (totalLiabilities / totalAssets) * 100

// 流动比率
currentRatio = currentAssets / currentLiabilities

// 净资产收益率（ROE）
roe = (netProfit / averageOwnersEquity) * 100

// 营运资金
workingCapital = currentAssets - currentLiabilities
```

- [ ] **Step 2: 实现预警状态判定逻辑**

```typescript
function getStatus(value: number, warning: number, danger: number): 'normal' | 'warning' | 'danger' {
  if (value < danger) return 'danger'
  if (value < warning) return 'warning'
  return 'normal'
}
```

- [ ] **Step 3: 提交**

```bash
git add frontend/src/composables/useKPICalculator.ts
git commit -m "feat: implement KPI calculator composable"
```

---

### Task 8: 开发 KPICards.vue（KPI 诊断卡片）

**Files:**
- Create: `frontend/src/components/reports/KPICards.vue`
- Test: 4 个卡片渲染正确，预警徽章颜色准确

**Interfaces:**
- Consumes: `DashboardData`（通过 props），`useThresholdsStore`
- Produces: 4 个 KPI 诊断卡片

- [ ] **Step 1: 创建 KPICards.vue 组件**

4 个卡片：
- **资产负债率**：显示比率值 + 环比箭头（↑绿色/↓红色）
- **流动比率**：显示比率值 + 预警徽章（黄色 Warning / 红色 Danger）
- **净资产收益率**：显示百分比 + 同比趋势
- **营运资金**：显示金额 + 健康状态指示器（绿/黄/红圆点）

- [ ] **Step 2: 实现卡片 UI**

每个卡片使用 Tailwind：
```html
<div class="bg-white rounded-lg shadow-lg p-6">
  <div class="flex items-center justify-between mb-2">
    <span class="text-gray-500 text-sm">资产负债率</span>
    <el-icon><WarningFilled v-if="status==='warning'" class="text-yellow-500"/></el-icon>
  </div>
  <div class="text-2xl font-bold">42.5%</div>
  <div class="text-sm text-green-500 mt-1">↓ 2.1% 较上期</div>
</div>
```

- [ ] **Step 3: 提交**

```bash
git add frontend/src/components/reports/KPICards.vue
git commit -m "feat: implement KPICards component with 4 diagnostic cards"
```

---

### Task 9: 开发 AssetTreemap.vue（资产分布矩形树图）

**Files:**
- Create: `frontend/src/composables/useTreemapChart.ts`
- Create: `frontend/src/components/reports/AssetTreemap.vue`
- Test: 树图渲染正确，钻取交互流畅

**Interfaces:**
- Consumes: `accountDetails` from `DashboardData`
- Produces: ECharts Treemap 图表，支持钻取

- [ ] **Step 1: 创建 useTreemapChart.ts ECharts 配置**

配置要点：
- `type: 'treemap'`，`roam: false`（禁止缩放平移）
- `nodeClick: 'link'`（点击触发钻取）
- BreadCrumb 导航显示层级路径
- 颜色渐变：浅蓝 `#93C5FD` → 中蓝 `#3B82F6` → 深蓝 `#1E40AF`
- Tooltip 显示：科目名称、金额、占比

- [ ] **Step 2: 创建 AssetTreemap.vue 组件**

核心功能：
- 首次加载显示一级科目 Treemap
- 点击科目块 → `drillDown(accountCode)`:
  - 有 children → 渲染二级科目 Treemap
  - 无 children → 请求 API 获取明细
- 显示"返回上一级"按钮（BreadCrumb 导航）
- 维护 `currentLevel` 和 `breadcrumbPath` 状态

- [ ] **Step 3: 提交**

```bash
git add frontend/src/composables/useTreemapChart.ts frontend/src/components/reports/AssetTreemap.vue
git commit -m "feat: implement AssetTreemap with drill-down interaction"
```

---

### Task 10: 开发 BalanceComparisonChart.vue（资产负债动态平衡图）

**Files:**
- Create: `frontend/src/composables/useBalanceComparisonChart.ts`
- Create: `frontend/src/components/reports/BalanceComparisonChart.vue`
- Test: 左右双向柱状图渲染正确，高度严格对齐

**Interfaces:**
- Consumes: `assetStructure` + `liabilityEquityStructure`
- Produces: 双向水平柱状图

- [ ] **Step 1: 创建 useBalanceComparisonChart.ts ECharts 配置**

配置要点：
- 左侧 YAxis `inverse: true`（资产向左延伸）
- 右侧 YAxis 正常方向（负债+权益向右延伸）
- 中间空白分隔线（值 = 0）
- 资产柱子颜色：`#3B82F6`，负债权益柱子颜色：`#10B981`
- Tooltip 格式化：显示金额和占比

- [ ] **Step 2: 创建 BalanceComparisonChart.vue 组件**

核心功能：
- 从数据中提取流动资产、非流动资产、流动负债、非流动负债、所有者权益
- 左右高度严格对齐（CSS Grid 强制等高一倍）
- 图表标注"资产 = 负债 + 所有者权益"恒等式

- [ ] **Step 3: 提交**

```bash
git add frontend/src/composables/useBalanceComparisonChart.ts frontend/src/components/reports/BalanceComparisonChart.vue
git commit -m "feat: implement BalanceComparisonChart as bidirectional bar chart"
```

---

### Task 11: 开发 WorkingCapitalWaterfall.vue（营运资金瀑布图）

**Files:**
- Create: `frontend/src/composables/useWaterfallChart.ts`
- Create: `frontend/src/components/reports/WorkingCapitalWaterfall.vue`
- Test: 瀑布图计算逻辑正确，净营运资金准确

**Interfaces:**
- Consumes: 流动资产 + 流动负债明细
- Produces: ECharts 瀑布图

- [ ] **Step 1: 创建 useWaterfallChart.ts ECharts 配置**

计算逻辑：
```
起始值：流动资产（500k 绿色）
减项1：短期借款（-200k 红色）
减项2：应付账款（-150k 红色）
减项3：其他流动负债（-50k 红色）
终止值：净营运资金 = 500k - 400k = 100k（蓝色高亮）
```

配置要点：
- 使用 `stack: 'total'` 实现瀑布效果
- 增项绿色 `#10B981`，减项红色 `#EF4444`，终止值蓝色 `#3B82F6`
- 连接虚线展示逐步扣减过程

- [ ] **Step 2: 创建 WorkingCapitalWaterfall.vue 组件**

- [ ] **Step 3: 提交**

```bash
git add frontend/src/composables/useWaterfallChart.ts frontend/src/components/reports/WorkingCapitalWaterfall.vue
git commit -m "feat: implement WorkingCapitalWaterfall chart"
```

---

### Task 12: 开发 TrendAnalysisChart.vue（期初期末多维趋势图）

**Files:**
- Create: `frontend/src/composables/useTrendChart.ts`（扩展现有或新建）
- Create: `frontend/src/components/reports/TrendAnalysisChart.vue`
- Test: 趋势柱状图+折线图渲染正确，Tooltip 数据完整

**Interfaces:**
- Consumes: `trendData` from `DashboardData`
- Produces: 组合图表（柱状图 + 折线图）

- [ ] **Step 1: 创建 useTrendChart.ts ECharts 配置**

图表类型：组合图表（柱状图 bar + 折线图 line）
- X 轴：期间（2026-01 ~ 2026-06）
- 柱状图：期初余额（浅色）、期末余额（深色）
- 折线图：变动率百分比（红色虚线）

- [ ] **Step 2: 实现增强 Tooltip**

```typescript
tooltip: {
  trigger: 'axis',
  formatter: (params) => {
    // 显示：类别、期初余额、期末余额、变动额、变动率
  }
}
```

- [ ] **Step 3: 创建 TrendAnalysisChart.vue 组件**

分组逻辑：流动资产、非流动资产、流动负债、非流动负债、所有者权益五个维度

- [ ] **Step 4: 提交**

```bash
git add frontend/src/composables/useTrendChart.ts frontend/src/components/reports/TrendAnalysisChart.vue
git commit -m "feat: implement TrendAnalysisChart with bar+line combo"
```

---

### Task 13: 实现 AdvancedDashboard.vue（可视化看板容器）

**Files:**
- Create: `frontend/src/components/reports/AdvancedDashboard.vue`
- Test: 三层 Grid 布局正确，所有图表渲染成功

**Interfaces:**
- Consumes: 所有 5 种图表组件 + KPICards + DashboardData
- Produces: 完整可视化看板

- [ ] **Step 1: 创建 AdvancedDashboard.vue 容器**

三层 Grid 布局：
```
第一层: grid-cols-4 → 4 个 KPI 卡片
第二层: grid-cols-2 → 左 Treemap + 右 BalanceComparisonChart
第三层: grid-cols-1 → 通栏 WorkingCapitalWaterfall
第四层: grid-cols-2 → 双栏 TrendAnalysisChart
```

- [ ] **Step 2: 实现响应式适配**

```html
<!-- 桌面端 ≥1024px -->
<div class="grid grid-cols-4 gap-6"> <!-- KPI 卡片 --> </div>

<!-- 平板端 ≥768px -->
<div class="grid grid-cols-2 md:grid-cols-4 gap-6"> <!-- KPI 卡片 --> </div>

<!-- 移动端 <768px -->
<div class="grid grid-cols-1 gap-6"> <!-- Stack 排列 --> </div>
```

- [ ] **Step 3: 实现数据加载和错误回退**

- 加载中状态：Element Plus `<el-skeleton>` 骨架屏
- API 失败：切换到 Mock 数据 + 显示"当前使用演示数据"水印
- 数据恒等校验：`totalAssets - (totalLiabilities + totalEquity) > 0.01` 时显示警告

- [ ] **Step 4: 提交**

```bash
git add frontend/src/components/reports/AdvancedDashboard.vue
git commit -m "feat: implement AdvancedDashboard container with 3-layer grid layout"
```

---

## 第三阶段：阈值配置与集成

### Task 14: 开发 ThresholdDialog.vue（阈值配置弹窗）

**Files:**
- Create: `frontend/src/components/reports/ThresholdDialog.vue`
- Test: 配置可保存、读取，KPI 卡片同步刷新

**Interfaces:**
- Consumes: `useThresholdsStore`
- Produces: 阈值配置 Dialog 弹窗

- [ ] **Step 1: 创建 ThresholdDialog.vue 组件**

使用 Element Plus `<el-dialog>` + `<el-form>`：
- 6 个配置项：`currentRatioWarning/Danger`、`debtAssetRatioWarning/Danger`、`roeWarning/Danger`
- 每个配置项使用 `<el-input-number>`，带说明标签
- 保存按钮调用 `thresholdsStore.updateThresholds()`
- 重置按钮恢复默认值

- [ ] **Step 2: 集成到 ReportsView.vue**

顶部控制栏的 Gear Icon 按钮 → 点击打开 ThresholdDialog

- [ ] **Step 3: KPI 卡片联动**

KPICards 组件 `watch` ThresholdsStore 变化，自动更新预警状态判定

- [ ] **Step 4: 提交**

```bash
git add frontend/src/components/reports/ThresholdDialog.vue
git commit -m "feat: implement ThresholdDialog for user-customizable alerts"
```

---

### Task 15: 前后端数据集成与 API 切换

**Files:**
- Modify: `frontend/src/services/reportService.ts`
- Test: 真实数据 vs Mock 数据切换正确

- [ ] **Step 1: 扩展 reportService.ts**

```typescript
export async function fetchDashboardData(start: string, end: string, level: number = 2): Promise<DashboardData> {
  try {
    const response = await api.get('/api/dashboard', { params: { start_period: start, end_period: end, level } })
    return response.data
  } catch (error) {
    // Fallback 到 Mock 数据
    console.warn('API 请求失败，使用演示数据')
    return generateMockDashboardData(start, end)
  }
}
```

- [ ] **Step 2: 对账数据恒等式验证**

```typescript
function validateBalanceEquation(data: DashboardData): boolean {
  return Math.abs(data.totalAssets - data.totalLiabilities - data.totalEquity) < 0.01
}
```

- [ ] **Step 3: 提交**

```bash
git add frontend/src/services/reportService.ts
git commit -m "feat: integrate real API with mock data fallback"
```

---

## 第四阶段：优化与测试

### Task 16: ECharts 图表样式优化

**Files:**
- Modify: 所有 `use*Chart.ts` composables
- Test: Tooltip 样式美观，动画流畅

- [ ] **Step 1: 统一 Tooltip 样式**

所有图表使用一致的 Tooltip 模板：圆角卡片、深色背景、金额右对齐

- [ ] **Step 2: 优化图表动画**

添加入场动画：`animationDuration: 800`、`animationEasing: 'cubicOut'`

- [ ] **Step 3: 优化响应式 Resize 处理**

使用 `ResizeObserver` 监听容器尺寸变化，自动调用 `chart.resize()`

- [ ] **Step 4: 提交**

```bash
git add frontend/src/composables/
git commit -m "style: optimize ECharts tooltips, animations, and responsive resize"
```

---

### Task 17: 错误处理完善

**Files:**
- Modify: `frontend/src/views/ReportsView.vue`
- Modify: `frontend/src/components/reports/AdvancedDashboard.vue`
- Test: 所有错误场景有友好提示

- [ ] **Step 1: 实现分级错误提示**

| 错误类型 | 提示方式 |
|---------|---------|
| 网络断开 | `ElMessage.error('网络连接失败，请检查网络')` |
| 服务器 500 | `ElMessage.error('服务器错误，请稍后重试')` |
| 数据格式异常 | `ElMessage.error('数据格式异常，请联系管理员')` |
| 无凭证数据 | 显示空状态插图 + "暂无凭证数据，当前显示演示数据" |
| 日期范围无效 | `ElMessage.warning('结束期间不能小于起始期间')` |

- [ ] **Step 2: 添加加载骨架屏**

使用 Element Plus `<el-skeleton>` 在数据加载时展示

- [ ] **Step 3: 添加空状态插图**

数据为空时显示 SVG 插图和提示文字

- [ ] **Step 4: 提交**

```bash
git add frontend/src/
git commit -m "feat: implement comprehensive error handling and loading states"
```

---

### Task 18: 编写单元测试

**Files:**
- Create: `frontend/src/__tests__/useKPICalculator.spec.ts`
- Create: `frontend/src/__tests__/reports.spec.ts`
- Test: 所有测试通过

- [ ] **Step 1: 测试 KPI 计算函数**

```typescript
test('calculateDebtAssetRatio', () => {
  expect(calculateDebtAssetRatio(800000, 2000000)).toBe(40)
})
test('calculateCurrentRatio', () => {
  expect(calculateCurrentRatio(1000000, 600000)).toBeCloseTo(1.67, 2)
})
test('calculateWorkingCapital', () => {
  expect(calculateWorkingCapital(1000000, 600000)).toBe(400000)
})
```

- [ ] **Step 2: 测试数据恒等式验证**

```typescript
test('validateBalanceEquation passes with balanced data', () => {
  expect(validateBalanceEquation(2000000, 800000, 1200000)).toBe(true)
})
test('validateBalanceEquation fails with unbalanced data', () => {
  expect(validateBalanceEquation(2000000, 800000, 1100000)).toBe(false)
})
```

- [ ] **Step 3: 测试日期校验**

```typescript
test('endPeriod before startPeriod should be rejected', () => {
  expect(() => validate('2026-06', '2026-01')).toThrow()
})
```

- [ ] **Step 4: 运行测试并提交**

```bash
npx vitest run
git add frontend/src/__tests__/
git commit -m "test: add unit tests for KPI calculator and validation"
```

---

### Task 19: 编写组件测试

**Files:**
- Create: `frontend/src/__tests__/ReportsView.spec.ts`
- Create: `frontend/src/__tests__/AssetTreemap.spec.ts`
- Test: 所有组件测试通过

- [ ] **Step 1: 测试 ReportsView Tab 切换**

```typescript
test('Tab switching works', async () => {
  const wrapper = mount(ReportsView)
  expect(wrapper.text()).toContain('表格明细')
  await wrapper.findAll('.el-tabs__item')[1].trigger('click')
  expect(wrapper.text()).toContain('可视化看板')
})
```

- [ ] **Step 2: 测试 AssetTreemap 钻取交互**

```typescript
test('Treemap drill down updates level and breadcrumb', async () => {
  const wrapper = mount(AssetTreemap, { props: { accountDetails: mockDetails } })
  wrapper.vm.handleDrillDown('1002')
  expect(wrapper.vm.currentLevel).toBe(2)
  expect(wrapper.vm.breadcrumb).toContain('银行存款')
})
```

- [ ] **Step 3: 运行测试并提交**

```bash
npx vitest run
git add frontend/src/__tests__/
git commit -m "test: add component tests for ReportsView and AssetTreemap"
```

---

### Task 20: 响应式适配测试

**Files:**
- Test: 响应式适配
- 无需修改文件

**Interfaces:**
- Consumes: 所有前端组件
- Produces: 响应式验收结果

- [ ] **Step 1: 测试桌面端（≥1024px）**

验证项：
- KPI 卡片 4 列排列
- 第二层图表 2 列排列
- 图表高度固定 400px

- [ ] **Step 2: 测试平板端（≥768px）**

验证项：
- KPI 卡片 2 列排列
- 图表 1 列排列
- 图表高度固定 350px

- [ ] **Step 3: 测试移动端（<768px）**

验证项：
- 所有内容 1 列 Stack 排列
- KPI 卡片简化（隐藏趋势箭头）
- 图表高度固定 300px

---

### Task 21: 最终集成测试与验收

**Files:**
- Test: 完整功能测试
- 无需修改文件

**Interfaces:**
- Consumes: 所有功能
- Produces: 验收结果

- [ ] **Step 1: 测试完整用户流程**

1. 访问 `/reports` 路由 → 表格明细视图默认显示
2. 选择起始期间 → 选择结束期间 → 数据自动刷新
3. 尝试选择结束期间 < 起始期间 → 校验提示
4. 切换到"可视化看板" Tab → 5 种图表渲染完成
5. 点击 Treemap 科目块 → 钻取到二级科目
6. 点击 Gear Icon → 修改阈值 → KPI 卡片预警状态同步更新
7. 切换回"表格明细" Tab → 数据保持

- [ ] **Step 2: 测试 Mock 数据回退**

停止后端服务器 → 刷新页面 → 显示演示数据水印

- [ ] **Step 3: 测试数据恒等式**

确认所有场景下 `资产 = 负债 + 所有者权益`（误差 < 0.01）

- [ ] **Step 4: 验收确认**

---

## 关键里程碑

### 里程碑 1：基础架构完成
- Task 1-6 完成
- `/reports` 路由可访问
- 表格明细视图功能完整
- 后端 API 扩展完成
- Mock 数据可用

### 里程碑 2：核心图表完成
- Task 7-13 完成
- 5 种图表全部渲染成功
- Treemap 钻取交互流畅
- 三层 Grid 布局和响应式完成

### 里程碑 3：配置与集成完成
- Task 14-15 完成
- 阈值配置可用
- 真实/演示数据切换正确

### 里程碑 4：系统验收
- Task 16-21 完成
- 所有测试通过
- 三种屏幕尺寸适配正常
- 所有错误场景有友好提示

---

## 风险和应对

### 风险 1：ECharts 钻取交互复杂度高
- 应对：先实现两层钻取（一级→二级），后续扩展多层级

### 风险 2：双向柱状图左右对齐困难
- 应对：使用 CSS Grid 强制等高一倍，X 轴镜像对称

### 风险 3：瀑布图数据计算逻辑复杂
- 应对：先在 useWaterfallChart 中独立计算验证，再渲染图表

### 风险 4：Mock 数据与真实数据切换不流畅
- 应对：统一 API 响应格式，Mock 数据结构与真实 API 完全一致

### 风险 5：旧版 HTML 前端与新 Vue 应用共存维护
- 应对：会计报表功能优先迁移，科目管理和凭证管理逐步迁移

---

## 依赖关系

```
Task 1（路由+容器）
├── Task 2（类型定义）
├── Task 3（表格明细视图）
├── Task 4（后端 API 扩展）
│   └── Task 15（前后端集成）
├── Task 5（阈值 Store）
│   └── Task 14（阈值配置弹窗）
└── Task 6（Mock 数据）
        │
Task 7（KPI 计算）
└── Task 8（KPI 卡片）
        │
Task 9（Treemap）
Task 10（平衡图）
Task 11（瀑布图）
Task 12（趋势图）
└── Task 13（看板容器）
        │
Task 16（样式优化）
Task 17（错误处理）
Task 18（单元测试）
Task 19（组件测试）
Task 20（响应式测试）
└── Task 21（集成验收）
```
