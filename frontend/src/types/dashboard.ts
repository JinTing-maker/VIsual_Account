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