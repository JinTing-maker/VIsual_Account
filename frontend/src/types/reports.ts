// 科目明细（二级科目）
export interface AccountDetail {
  code: string
  name: string
  amount: number
  children?: AccountDetail[]
}

// 资产/负债结构数据
export interface StructureItem {
  category: string
  amount: number
  percentage: number
}

// 期初期末趋势数据点
export interface TrendDataPoint {
  period: string
  openingBalance: number
  closingBalance: number
}

// KPI 指标
export interface KPIData {
  debtAssetRatio: number        // 资产负债率（%）
  currentRatio: number           // 流动比率
  roe: number                    // 净资产收益率（%）
  workingCapital: number         // 营运资金
}

// Dashboard 完整数据（扩展版，包含二级科目）
export interface DashboardDataV2 {
  period: string
  assetStructure: StructureItem[]
  liabilityEquityStructure: StructureItem[]
  trendData: TrendDataPoint[]
  accountDetails: Record<string, AccountDetail>
  totalAssets: number
  totalLiabilities: number
  totalEquity: number
}
