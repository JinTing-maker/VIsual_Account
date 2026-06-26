"""
Pydantic 数据模型
"""
from pydantic import BaseModel, Field
from typing import Optional, List


class AccountBase(BaseModel):
    """科目基础模型"""
    code: str = Field(..., pattern=r"^\d{4}(\d{2}(\d{2})?)?$", description="科目编号：4/6/8位数字")
    name: str = Field(..., min_length=1, max_length=100, description="科目名称")
    category: str = Field(..., description="科目大类")
    direction: str = Field(..., pattern=r"^(借|贷)$", description="余额方向")


class AccountCreate(AccountBase):
    """创建科目请求模型"""
    pass


class AccountUpdate(BaseModel):
    """更新科目请求模型"""
    name: str = Field(..., min_length=1, max_length=100, description="科目名称")
    category: str = Field(..., description="科目大类")
    direction: str = Field(..., pattern=r"^(借|贷)$", description="余额方向")


class AccountResponse(AccountBase):
    """科目响应模型"""
    id: int
    level: int
    parent_code: Optional[str] = None
    created_at: Optional[str] = None
    
    class Config:
        from_attributes = True


class AccountTree(AccountResponse):
    """科目树形结构模型"""
    children: List["AccountTree"] = []


class CodeValidationResponse(BaseModel):
    """编码验证响应模型"""
    valid: bool
    level: Optional[int] = None
    parent_code: Optional[str] = None
    parent_name: Optional[str] = None
    error: Optional[str] = None


class ImportRequest(BaseModel):
    """导入准则科目请求模型"""
    standard: str = Field(..., pattern=r"^(enterprise|small_enterprise|nonprofit)$")


class ImportResponse(BaseModel):
    """导入响应模型"""
    success: bool
    message: str
    count: int


class ErrorResponse(BaseModel):
    """错误响应模型"""
    error: str
    detail: Optional[str] = None


# 凭证分录模型
class VoucherEntryBase(BaseModel):
    """凭证分录基础模型"""
    summary: Optional[str] = None
    account_id: int
    debit_amount: float = 0
    credit_amount: float = 0


class VoucherEntryCreate(VoucherEntryBase):
    """创建凭证分录请求模型"""
    pass


class VoucherEntryResponse(VoucherEntryBase):
    """凭证分录响应模型"""
    id: int
    voucher_id: int
    account_code: Optional[str] = None
    account_name: Optional[str] = None


# 凭证模型
class VoucherBase(BaseModel):
    """凭证基础模型"""
    voucher_date: str
    attachment_count: int = 0
    creator: str  # 编制人为必填字段


class VoucherCreate(VoucherBase):
    """创建凭证请求模型"""
    entries: List[VoucherEntryCreate]


class VoucherUpdate(VoucherBase):
    """更新凭证请求模型"""
    entries: List[VoucherEntryCreate]


class VoucherResponse(BaseModel):
    """凭证响应模型"""
    id: int
    voucher_date: str
    voucher_word: str
    voucher_number: str
    attachment_count: int
    status: str
    creator: Optional[str] = None
    auditor: Optional[str] = None
    poster: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    entries: List[VoucherEntryResponse] = []


# 状态切换请求
class StatusChangeRequest(BaseModel):
    """状态切换请求模型"""
    person: str  # 审核人或记账人


# 凭证号响应
class NextNumberResponse(BaseModel):
    """下一个凭证号响应模型"""
    voucher_number: str


# 报表相关模型
class TrialBalanceItem(BaseModel):
    """科目余额表项目"""
    account_id: int
    account_code: str
    account_name: str
    level: int
    parent_code: Optional[str] = None
    direction: str
    is_leaf: bool
    has_children: bool
    opening_debit: float
    opening_credit: float
    current_debit: float
    current_credit: float
    closing_debit: float
    closing_credit: float
    expanded: bool = False
    children: List["TrialBalanceItem"] = []


class TrialBalanceTotals(BaseModel):
    """科目余额表合计"""
    opening_debit: float
    opening_credit: float
    current_debit: float
    current_credit: float
    closing_debit: float
    closing_credit: float


class TrialBalanceResponse(BaseModel):
    """科目余额表响应"""
    period: str
    accounts: List[TrialBalanceItem]
    totals: TrialBalanceTotals
    is_balanced: bool


class BalanceSheetItem(BaseModel):
    """资产负债表项目"""
    item_code: str
    item_name: str
    row_type: str
    indent_level: int
    amount: float
    opening_amount: float


class BalanceSheetResponse(BaseModel):
    """资产负债表响应"""
    period: str
    assets: List[BalanceSheetItem]
    liabilities: List[BalanceSheetItem]
    equity: List[BalanceSheetItem]
    total_assets: float
    total_assets_opening: float
    total_liabilities: float
    total_liabilities_opening: float
    total_equity: float
    total_equity_opening: float
    is_balanced: bool


class IncomeStatementItem(BaseModel):
    """利润表项目"""
    item_code: str
    item_name: str
    row_type: str
    indent_level: int
    amount: float
    prev_amount: float


class IncomeStatementResponse(BaseModel):
    """利润表/业务活动表响应"""
    period: str
    items: List[IncomeStatementItem]
    # 企业和小企业准则字段（可选）
    operating_revenue: Optional[float] = None
    operating_cost: Optional[float] = None
    operating_profit: Optional[float] = None
    operating_investment_profit: Optional[float] = None
    total_profit: Optional[float] = None
    net_profit: Optional[float] = None
    # 非盈利组织字段（可选）
    total_revenue: Optional[float] = None
    total_expense: Optional[float] = None
    net_asset_change: Optional[float] = None


class LedgerEntry(BaseModel):
    """明细账分录"""
    voucher_id: int
    voucher_date: str
    voucher_number: str
    summary: Optional[str] = None
    debit: float
    credit: float
    balance: float


class LedgerAccount(BaseModel):
    """明细账科目信息"""
    id: int
    code: str
    name: str
    direction: str


class LedgerResponse(BaseModel):
    """明细账响应"""
    account: LedgerAccount
    period: str
    opening_balance: float
    entries: List[LedgerEntry]
    total_debit: float
    total_credit: float
    closing_balance: float


# Dashboard 可视化看板模型
class AssetStructureItem(BaseModel):
    """资产结构项目"""
    category: str  # 流动资产/非流动资产
    amount: float
    percentage: float


class LiabilityEquityStructureItem(BaseModel):
    """负债权益结构项目"""
    category: str  # 流动负债/非流动负债/所有者权益
    amount: float
    percentage: float


class TrendDataItem(BaseModel):
    """趋势数据项目"""
    category: str
    openingAmount: float
    closingAmount: float
    change: float  # 变动差额


class DashboardBalanceSheetItem(BaseModel):
    """Dashboard 明细项目"""
    accountCode: str
    accountName: str
    openingAmount: float
    closingAmount: float
    level: int  # 层级(1-大类,2-明细)


class DashboardData(BaseModel):
    """Dashboard 完整数据"""
    period: str  # 期间 YYYY-MM
    assetStructure: List[AssetStructureItem]
    liabilityEquityStructure: List[LiabilityEquityStructureItem]
    trendData: List[TrendDataItem]
    assetItems: List[DashboardBalanceSheetItem]
    liabilityEquityItems: List[DashboardBalanceSheetItem]
    accountDetails: dict = {}  # 二级科目明细（用于Treemap钻取）


class ThresholdConfig(BaseModel):
    """预警阈值配置"""
    currentRatioWarning: float
    currentRatioDanger: float
    debtAssetRatioWarning: float
    debtAssetRatioDanger: float
    roeWarning: float
    roeDanger: float