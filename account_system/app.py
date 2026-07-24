"""
会计核算系统 API
"""
import json
import os
from pathlib import Path
from typing import List, Optional
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse

from database import init_db, AccountRepository, VoucherRepository
from schemas import (
    AccountCreate, AccountUpdate, AccountResponse,
    CodeValidationResponse, ImportRequest, ImportResponse, ErrorResponse,
    VoucherCreate, VoucherUpdate, VoucherResponse, VoucherEntryResponse,
    StatusChangeRequest, NextNumberResponse,
    TrialBalanceResponse, BalanceSheetResponse, IncomeStatementResponse, LedgerResponse,
    DashboardData, AssetStructureItem, LiabilityEquityStructureItem,
    TrendDataItem, DashboardBalanceSheetItem, ThresholdConfig
)

app = FastAPI(title="会计核算系统", version="1.0.0")

# 静态文件服务
STATIC_DIR = Path(__file__).parent / "static"
DATA_DIR = Path(__file__).parent / "data"


@app.on_event("startup")
def startup():
    """应用启动时初始化数据库"""
    init_db()


@app.get("/", response_class=FileResponse)
def index():
    """返回前端页面"""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/accounts", response_model=List[AccountResponse])
def get_accounts():
    """获取所有科目列表"""
    return AccountRepository.get_all()


@app.get("/api/accounts/validate-code/{code}", response_model=CodeValidationResponse)
def validate_code(code: str):
    """验证科目编码并返回父级和级别信息"""
    # 验证编码格式
    if not code.isdigit() or len(code) not in [4, 6, 8]:
        return CodeValidationResponse(
            valid=False,
            error="科目编号必须为4位、6位或8位数字"
        )
    
    # 计算级别和父级编码
    level = len(code) // 2 - 1  # 4位->1级, 6位->2级, 8位->3级
    
    if level == 1:
        parent_code = None
        parent_name = None
    else:
        parent_code = code[:len(code)-2]
        parent = AccountRepository.get_by_code(parent_code)
        if not parent:
            return CodeValidationResponse(
                valid=False,
                level=level,
                parent_code=parent_code,
                error=f"上级科目 {parent_code} 不存在"
            )
        parent_name = parent['name']
    
    return CodeValidationResponse(
        valid=True,
        level=level,
        parent_code=parent_code,
        parent_name=parent_name
    )


@app.post("/api/accounts", response_model=AccountResponse, responses={400: {"model": ErrorResponse}})
def create_account(account: AccountCreate):
    """创建科目"""
    # 验证编码格式
    if not account.code.isdigit() or len(account.code) not in [4, 6, 8]:
        raise HTTPException(status_code=400, detail="科目编号必须为4位、6位或8位数字")
    
    # 检查编码是否已存在
    existing = AccountRepository.get_by_code(account.code)
    if existing:
        raise HTTPException(status_code=400, detail=f"科目编号 {account.code} 已存在")
    
    # 计算级别和父级编码
    level = len(account.code) // 2 - 1
    parent_code = account.code[:len(account.code)-2] if level > 1 else None
    
    # 验证父级科目
    if parent_code:
        parent = AccountRepository.get_by_code(parent_code)
        if not parent:
            raise HTTPException(status_code=400, detail=f"上级科目 {parent_code} 不存在")
        # 验证大类一致性
        if parent['category'] != account.category:
            raise HTTPException(status_code=400, detail="科目大类必须与上级科目一致")
    
    # 创建科目
    account_data = account.model_dump()
    account_data['level'] = level
    account_data['parent_code'] = parent_code
    
    account_id = AccountRepository.create(account_data)
    account_data['id'] = account_id
    
    return account_data


@app.put("/api/accounts/{account_id}", response_model=AccountResponse, responses={404: {"model": ErrorResponse}})
def update_account(account_id: int, account: AccountUpdate):
    """更新科目"""
    existing = AccountRepository.get_by_id(account_id)
    if not existing:
        raise HTTPException(status_code=404, detail="科目不存在")
    
    # 如果有父级，验证大类一致性
    if existing['parent_code']:
        parent = AccountRepository.get_by_code(existing['parent_code'])
        if parent and parent['category'] != account.category:
            raise HTTPException(status_code=400, detail="科目大类必须与上级科目一致")
    
    account_data = account.model_dump()
    AccountRepository.update(account_id, account_data)
    
    result = AccountRepository.get_by_id(account_id)
    return result


@app.delete("/api/accounts/{account_id}", responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
def delete_account(account_id: int):
    """删除科目"""
    existing = AccountRepository.get_by_id(account_id)
    if not existing:
        raise HTTPException(status_code=404, detail="科目不存在")
    
    # 检查是否有子科目
    children = AccountRepository.get_children(existing['code'])
    if children:
        raise HTTPException(status_code=400, detail="该科目下存在子科目，无法删除")
    
    AccountRepository.delete(account_id)
    return {"message": "删除成功"}


@app.get("/api/accounts/leaf", response_model=List[AccountResponse])
def get_leaf_accounts(response: Response):
    """获取末级科目列表（没有子科目的科目）
    
    注意：此接口不缓存，每次都返回最新数据
    """
    # 禁用浏览器缓存
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    
    all_accounts = AccountRepository.get_all()
    # 找出所有父级编码
    parent_codes = set(a['parent_code'] for a in all_accounts if a['parent_code'])
    # 过滤出末级科目（编码不在 parent_codes 中）
    leaf_accounts = [a for a in all_accounts if a['code'] not in parent_codes]
    return leaf_accounts


@app.get("/api/accounts/standard")
def get_accounting_standard():
    """获取当前使用的准则类型（根据科目大类自动识别）"""
    standard = AccountRepository.detect_accounting_standard()
    return {"standard": standard}


@app.post("/api/accounts/import", response_model=ImportResponse, responses={400: {"model": ErrorResponse}})
def import_accounts(request: ImportRequest):
    """导入准则科目"""
    # 检查是否存在凭证分录
    if VoucherRepository.has_entries():
        raise HTTPException(
            status_code=400, 
            detail="当前系统已存在凭证数据，为保证财务数据一致性，严禁覆盖重建会计科目体系！"
        )
    
    # 确定文件名
    file_map = {
        "enterprise": "enterprise.json",
        "small_enterprise": "small_enterprise.json",
        "nonprofit": "nonprofit.json"
    }
    
    filename = file_map.get(request.standard)
    if not filename:
        raise HTTPException(status_code=400, detail="无效的准则类型")
    
    # 读取 JSON 文件
    file_path = DATA_DIR / filename
    if not file_path.exists():
        raise HTTPException(status_code=400, detail="准则数据文件不存在")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # 清空现有数据并导入新数据
    AccountRepository.delete_all()
    count = AccountRepository.bulk_insert(data['accounts'])
    
    # 记录准则类型
    AccountRepository.set_config('accounting_standard', request.standard)
    
    return ImportResponse(
        success=True,
        message=f"成功导入 {data['standard']} 准则科目",
        count=count
    )


# ==================== 凭证管理 API ====================

@app.get("/api/vouchers/next-number", response_model=NextNumberResponse)
def get_next_voucher_number(date: str = Query(..., description="日期 YYYY-MM-DD")):
    """获取指定日期的下一个凭证号"""
    next_num = VoucherRepository.get_next_number(date)
    return NextNumberResponse(voucher_number=next_num)


@app.get("/api/vouchers", response_model=List[VoucherResponse])
def get_vouchers(status: Optional[str] = None, date_from: Optional[str] = None,
                 date_to: Optional[str] = None, search: Optional[str] = None):
    """获取凭证列表，支持按摘要和凭证号搜索"""
    # 校验：结束日期不能小于起始日期
    if date_from and date_to and date_to < date_from:
        raise HTTPException(status_code=400, detail="结束日期不能小于起始日期")
    vouchers = VoucherRepository.get_all(status, date_from, date_to, search)
    # 为每个凭证加载分录
    result = []
    for v in vouchers:
        full_voucher = VoucherRepository.get_by_id(v['id'])
        if full_voucher:
            result.append(full_voucher)
    return result


@app.get("/api/vouchers/{voucher_id}", response_model=VoucherResponse, 
         responses={404: {"model": ErrorResponse}})
def get_voucher(voucher_id: int):
    """获取凭证详情"""
    voucher = VoucherRepository.get_by_id(voucher_id)
    if not voucher:
        raise HTTPException(status_code=404, detail="凭证不存在")
    return voucher


@app.post("/api/vouchers", response_model=VoucherResponse, 
          responses={400: {"model": ErrorResponse}})
def create_voucher(voucher: VoucherCreate):
    """创建凭证（使用并发安全的凭证号生成机制）"""
    # 校验借贷平衡
    total_debit = sum(e.debit_amount for e in voucher.entries)
    total_credit = sum(e.credit_amount for e in voucher.entries)
    
    if total_debit != total_credit:
        raise HTTPException(status_code=400, detail="借贷不平衡，请检查金额")
    if total_debit == 0 and total_credit == 0:
        raise HTTPException(status_code=400, detail="金额不能全为0")
    
    # 校验科目是否存在且为末级
    all_accounts = AccountRepository.get_all()
    parent_codes = set(a['parent_code'] for a in all_accounts if a['parent_code'])
    leaf_codes = set(a['code'] for a in all_accounts if a['code'] not in parent_codes)
    account_map = {a['id']: a for a in all_accounts}
    
    for entry in voucher.entries:
        account = account_map.get(entry.account_id)
        if not account:
            raise HTTPException(status_code=400, detail=f"科目ID {entry.account_id} 不存在")
        if account['code'] not in leaf_codes:
            raise HTTPException(status_code=400, detail=f"科目 {account['name']} 不是末级科目")
    
    # 使用并发安全的方法创建凭证（凭证号在事务锁内生成）
    voucher_data = voucher.model_dump()
    entries_data = [e.model_dump() for e in voucher.entries]
    
    voucher_id = VoucherRepository.create_with_lock(voucher_data, entries_data)
    return VoucherRepository.get_by_id(voucher_id)


@app.put("/api/vouchers/{voucher_id}", response_model=VoucherResponse,
         responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
def update_voucher(voucher_id: int, voucher: VoucherUpdate):
    """更新凭证（仅 draft 状态）"""
    existing = VoucherRepository.get_by_id(voucher_id)
    if not existing:
        raise HTTPException(status_code=404, detail="凭证不存在")
    if existing['status'] != 'draft':
        raise HTTPException(status_code=400, detail="只有编制状态的凭证可以修改")
    
    # 校验借贷平衡
    total_debit = sum(e.debit_amount for e in voucher.entries)
    total_credit = sum(e.credit_amount for e in voucher.entries)
    
    if total_debit != total_credit:
        raise HTTPException(status_code=400, detail="借贷不平衡，请检查金额")
    if total_debit == 0 and total_credit == 0:
        raise HTTPException(status_code=400, detail="金额不能全为0")
    
    # 校验科目
    all_accounts = AccountRepository.get_all()
    parent_codes = set(a['parent_code'] for a in all_accounts if a['parent_code'])
    leaf_codes = set(a['code'] for a in all_accounts if a['code'] not in parent_codes)
    account_map = {a['id']: a for a in all_accounts}
    
    for entry in voucher.entries:
        account = account_map.get(entry.account_id)
        if not account:
            raise HTTPException(status_code=400, detail=f"科目ID {entry.account_id} 不存在")
        if account['code'] not in leaf_codes:
            raise HTTPException(status_code=400, detail=f"科目 {account['name']} 不是末级科目")
    
    voucher_data = voucher.model_dump()
    entries_data = [e.model_dump() for e in voucher.entries]
    
    success = VoucherRepository.update(voucher_id, voucher_data, entries_data)
    if not success:
        raise HTTPException(status_code=400, detail="更新失败")
    
    return VoucherRepository.get_by_id(voucher_id)


@app.delete("/api/vouchers/{voucher_id}",
            responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
def delete_voucher(voucher_id: int):
    """删除凭证（仅 draft 状态）"""
    existing = VoucherRepository.get_by_id(voucher_id)
    if not existing:
        raise HTTPException(status_code=404, detail="凭证不存在")
    if existing['status'] != 'draft':
        raise HTTPException(status_code=400, detail="只有编制状态的凭证可以删除")
    
    success = VoucherRepository.delete(voucher_id)
    if not success:
        raise HTTPException(status_code=400, detail="删除失败")
    
    return {"message": "删除成功"}


@app.post("/api/vouchers/{voucher_id}/audit",
          responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
def audit_voucher(voucher_id: int, request: StatusChangeRequest):
    """审核凭证
    
    验证规则：审核人不能与编制人相同
    """
    existing = VoucherRepository.get_by_id(voucher_id)
    if not existing:
        raise HTTPException(status_code=404, detail="凭证不存在")
    if existing['status'] != 'draft':
        raise HTTPException(status_code=400, detail="只有编制状态的凭证可以审核")
    
    # 验证审核人不能与编制人相同
    if existing['creator'] == request.person:
        raise HTTPException(status_code=400, detail="审核人不能与编制人相同，请更换审核人员")
    
    success = VoucherRepository.audit(voucher_id, request.person)
    if not success:
        raise HTTPException(status_code=400, detail="审核失败")
    
    return {"message": "审核成功"}


@app.post("/api/vouchers/{voucher_id}/unaudit",
          responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
def unaudit_voucher(voucher_id: int):
    """反审核凭证"""
    existing = VoucherRepository.get_by_id(voucher_id)
    if not existing:
        raise HTTPException(status_code=404, detail="凭证不存在")
    if existing['status'] != 'audited':
        raise HTTPException(status_code=400, detail="只有已审核状态的凭证可以反审核")
    
    success = VoucherRepository.unaudit(voucher_id)
    if not success:
        raise HTTPException(status_code=400, detail="反审核失败")
    
    return {"message": "反审核成功"}


@app.post("/api/vouchers/{voucher_id}/post",
          responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
def post_voucher(voucher_id: int, request: StatusChangeRequest):
    """记账凭证
    
    验证规则：记账人不能与编制人或审核人相同
    """
    existing = VoucherRepository.get_by_id(voucher_id)
    if not existing:
        raise HTTPException(status_code=404, detail="凭证不存在")
    if existing['status'] != 'audited':
        raise HTTPException(status_code=400, detail="只有已审核状态的凭证可以记账")
    
    # 验证记账人不能与编制人或审核人相同
    if existing['creator'] == request.person:
        raise HTTPException(status_code=400, detail="记账人不能与编制人相同，请更换记账人员")
    if existing['auditor'] == request.person:
        raise HTTPException(status_code=400, detail="记账人不能与审核人相同，请更换记账人员")
    
    success = VoucherRepository.post(voucher_id, request.person)
    if not success:
        raise HTTPException(status_code=400, detail="记账失败")
    
    return {"message": "记账成功"}


# ==================== 报表管理 API ====================

@app.get("/api/reports/trial-balance", response_model=TrialBalanceResponse)
def get_trial_balance(period: str = Query(default="2026-06", description="期间 YYYY-MM")):
    """获取科目余额表"""
    from reports import AccountBalanceEngine, TrialBalanceError
    
    try:
        engine = AccountBalanceEngine()
        data = engine.calculate_period_balance(period)
        return data
    except TrialBalanceError as e:
        raise HTTPException(status_code=400, detail=e.to_dict())


@app.get("/api/reports/trial-balance/children")
def get_trial_balance_children(
    parent_code: str = Query(..., description="父科目代码"),
    period: str = Query(default="2026-06", description="期间 YYYY-MM")
):
    """获取科目余额表子科目"""
    from reports import AccountBalanceEngine, TrialBalanceError
    
    try:
        engine = AccountBalanceEngine()
        children = engine.get_children_balance(parent_code, period)
        return children
    except TrialBalanceError as e:
        raise HTTPException(status_code=400, detail=e.to_dict())


@app.get("/api/reports/balance-sheet", response_model=BalanceSheetResponse)
def get_balance_sheet(period: str = Query(default="2026-06", description="期间 YYYY-MM")):
    """获取资产负债表"""
    from reports import BalanceSheetGenerator, BalanceSheetError
    
    try:
        generator = BalanceSheetGenerator()
        data = generator.generate(period)
        return data
    except BalanceSheetError as e:
        raise HTTPException(status_code=400, detail=e.to_dict())


@app.get("/api/reports/income-statement", response_model=IncomeStatementResponse)
def get_income_statement(period: str = Query(default="2026-06", description="期间 YYYY-MM")):
    """获取利润表"""
    from reports import IncomeStatementGenerator
    
    try:
        generator = IncomeStatementGenerator()
        data = generator.generate(period)
        return data
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/reports/ledger", response_model=LedgerResponse)
def get_ledger(
    account_id: int = Query(..., description="科目ID"),
    period: str = Query(default="2026-06", description="期间 YYYY-MM")
):
    """获取明细账"""
    from reports import DrillDownService
    
    try:
        service = DrillDownService()
        data = service.get_ledger(account_id, period)
        return data
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== Dashboard 可视化看板 API ====================

@app.get("/api/dashboard", response_model=DashboardData)
def get_dashboard(
    start_period: str = Query(default="2026-01", description="开始期间 YYYY-MM"),
    end_period: str = Query(default="2026-06", description="结束期间 YYYY-MM")
):
    """获取可视化分析看板数据"""
    # 校验：结束期间不能小于起始期间
    if end_period < start_period:
        raise HTTPException(status_code=400, detail="结束期间不能小于起始期间")
    from reports import BalanceSheetGenerator
    
    try:
        # 使用结束期间生成资产负债表
        generator = BalanceSheetGenerator()
        balance_sheet = generator.generate(end_period)
        
        # 获取准则类型,根据准则决定权益类别名称
        standard_type = AccountRepository.detect_accounting_standard()
        
        # 根据准则类型设置权益类别名称
        equity_category_name = '净资产' if standard_type == 'nonprofit' else '所有者权益'
        
        # 提取资产结构数据
        # 流动资产:货币资金、应收账款、存货等(期初+期末)
        # 非流动资产:固定资产、无形资产等
        current_assets_amount = 0
        current_assets_opening = 0
        non_current_assets_amount = 0
        non_current_assets_opening = 0
        
        # 从资产负债表资产部分提取流动和非流动资产
        for item in balance_sheet['assets']:
            if item['row_type'] == 'subtotal':
                if '流动' in item['item_name'] and '非流动' not in item['item_name']:
                    current_assets_amount = item['amount']
                    current_assets_opening = item['opening_amount']
                elif '非流动' in item['item_name']:
                    non_current_assets_amount = item['amount']
                    non_current_assets_opening = item['opening_amount']
        
        # 如果未从 subtotal 提取到非流动资产，则用总资产减流动资产
        total_assets = balance_sheet['total_assets']
        if non_current_assets_amount == 0:
            non_current_assets_amount = total_assets - current_assets_amount
        if non_current_assets_opening == 0:
            non_current_assets_opening = balance_sheet['total_assets_opening'] - current_assets_opening
        
        # 提取负债权益结构数据
        current_liabilities_amount = 0
        current_liabilities_opening = 0
        non_current_liabilities_amount = 0
        non_current_liabilities_opening = 0
        owners_equity_amount = 0
        owners_equity_opening = 0
        
        for item in balance_sheet['liabilities']:
            if item['row_type'] == 'subtotal':
                if '非流动' in item['item_name']:
                    non_current_liabilities_amount = item['amount']
                    non_current_liabilities_opening = item['opening_amount']
                elif '流动' in item['item_name']:
                    current_liabilities_amount = item['amount']
                    current_liabilities_opening = item['opening_amount']
        
        # 根据准则类型匹配权益项(支持"所有者权益"和"净资产"两种情况)
        for item in balance_sheet['equity']:
            if item['row_type'] == 'subtotal' or item['row_type'] == 'total':
                # 非盈利组织准则匹配"净资产",其他准则匹配"所有者权益"
                if (standard_type == 'nonprofit' and ('净资产' in item['item_name'] or '权益' in item['item_name'])) or \
                   (standard_type != 'nonprofit' and ('所有者' in item['item_name'] or '权益' in item['item_name'])):
                    owners_equity_amount = item['amount']
                    owners_equity_opening = item['opening_amount']
        
        # 计算百分比
        total_liabilities_equity = total_assets  # 会计恒等式
        
        # 构建资产结构数据
        asset_structure = [
            AssetStructureItem(
                category='流动资产',
                amount=current_assets_amount,
                percentage=round(current_assets_amount / total_assets * 100, 2) if total_assets > 0 else 0
            ),
            AssetStructureItem(
                category='非流动资产',
                amount=non_current_assets_amount,
                percentage=round(non_current_assets_amount / total_assets * 100, 2) if total_assets > 0 else 0
            )
        ]
        
        # 构建负债权益结构数据(根据准则类型动态设置权益类别名称)
        liability_equity_structure = [
            LiabilityEquityStructureItem(
                category='流动负债',
                amount=current_liabilities_amount,
                percentage=round(current_liabilities_amount / total_liabilities_equity * 100, 2) if total_liabilities_equity > 0 else 0
            ),
            LiabilityEquityStructureItem(
                category='非流动负债',
                amount=non_current_liabilities_amount,
                percentage=round(non_current_liabilities_amount / total_liabilities_equity * 100, 2) if total_liabilities_equity > 0 else 0
            ),
            LiabilityEquityStructureItem(
                category=equity_category_name,  # 动态使用"净资产"或"所有者权益"
                amount=owners_equity_amount,
                percentage=round(owners_equity_amount / total_liabilities_equity * 100, 2) if total_liabilities_equity > 0 else 0
            )
        ]
        
        # 构建趋势数据(根据准则类型动态设置权益类别名称)
        trend_data = [
            TrendDataItem(
                category='流动资产',
                openingAmount=current_assets_opening,
                closingAmount=current_assets_amount,
                change=current_assets_amount - current_assets_opening
            ),
            TrendDataItem(
                category='非流动资产',
                openingAmount=non_current_assets_opening,
                closingAmount=non_current_assets_amount,
                change=non_current_assets_amount - non_current_assets_opening
            ),
            TrendDataItem(
                category='流动负债',
                openingAmount=current_liabilities_opening,
                closingAmount=current_liabilities_amount,
                change=current_liabilities_amount - current_liabilities_opening
            ),
            TrendDataItem(
                category='非流动负债',
                openingAmount=non_current_liabilities_opening,
                closingAmount=non_current_liabilities_amount,
                change=non_current_liabilities_amount - non_current_liabilities_opening
            ),
            TrendDataItem(
                category=equity_category_name,  # 动态使用"净资产"或"所有者权益"
                openingAmount=owners_equity_opening,
                closingAmount=owners_equity_amount,
                change=owners_equity_amount - owners_equity_opening
            )
        ]
        
        # 构建明细项目数据(简化版本,从资产负债表提取主要项目)
        asset_items = []
        liability_equity_items = []
        
        # 添加资产明细
        for item in balance_sheet['assets']:
            if item['row_type'] == 'item':
                asset_items.append(DashboardBalanceSheetItem(
                    accountCode=item['item_code'],
                    accountName=item['item_name'],
                    openingAmount=item['opening_amount'],
                    closingAmount=item['amount'],
                    level=item['indent_level']
                ))
        
        # 添加负债权益明细
        for item in balance_sheet['liabilities']:
            if item['row_type'] == 'item':
                liability_equity_items.append(DashboardBalanceSheetItem(
                    accountCode=item['item_code'],
                    accountName=item['item_name'],
                    openingAmount=item['opening_amount'],
                    closingAmount=item['amount'],
                    level=item['indent_level']
                ))
        
        for item in balance_sheet['equity']:
            if item['row_type'] == 'item':
                liability_equity_items.append(DashboardBalanceSheetItem(
                    accountCode=item['item_code'],
                    accountName=item['item_name'],
                    openingAmount=item['opening_amount'],
                    closingAmount=item['amount'],
                    level=item['indent_level']
                ))
        
        # 获取二级科目明细（用于Treemap钻取）
        from reports import AccountBalanceEngine
        engine = AccountBalanceEngine()
        account_details = {}
        try:
            trial_balance = engine.calculate_period_balance(end_period)
            for account in trial_balance.get('accounts', []):
                code = account.get('account_code', '')
                name = account.get('account_name', '')
                # Determine amount based on direction and balance
                direction = account.get('direction', '借')
                if direction == '借':
                    amount = account.get('closing_debit', 0)
                else:
                    amount = account.get('closing_credit', 0)

                children_list = []
                # Get children if the account has them
                if account.get('has_children'):
                    try:
                        children_data = engine.get_children_balance(account.get('account_code'), end_period)
                        for child in children_data:
                            child_direction = child.get('direction', '借')
                            if child_direction == '借':
                                child_amount = child.get('closing_debit', 0)
                            else:
                                child_amount = child.get('closing_credit', 0)
                            children_list.append({
                                'code': child.get('account_code', ''),
                                'name': child.get('account_name', ''),
                                'amount': child_amount,
                                'children': []
                            })
                    except:
                        pass

                account_details[code] = {
                    'code': code,
                    'name': name,
                    'amount': amount,
                    'children': children_list
                }
        except Exception as e:
            # If trial balance fails, account_details stays empty
            pass

        return DashboardData(
            period=end_period,
            assetStructure=asset_structure,
            liabilityEquityStructure=liability_equity_structure,
            trendData=trend_data,
            assetItems=asset_items,
            liabilityEquityItems=liability_equity_items,
            accountDetails=account_details
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取 Dashboard 数据失败: {str(e)}")


# ==================== 可视化分析看板路由 ====================

DASHBOARD_DIR = STATIC_DIR / "dashboard"


@app.get("/dashboard", response_class=FileResponse)
@app.get("/dashboard/", response_class=FileResponse)
def dashboard():
    """返回可视化分析看板页面"""
    return FileResponse(DASHBOARD_DIR / "index.html")


# ==================== 预警阈值配置 API ====================

@app.get("/api/config/thresholds")
def get_thresholds():
    """获取预警阈值配置"""
    import json, os
    config_path = os.path.join(os.path.dirname(__file__), 'data', 'thresholds.json')
    default_config = {
        "currentRatioWarning": 1.5,
        "currentRatioDanger": 1.0,
        "debtAssetRatioWarning": 70,
        "debtAssetRatioDanger": 85,
        "roeWarning": 5,
        "roeDanger": 0
    }
    try:
        if os.path.exists(config_path):
            with open(config_path, 'r', encoding='utf-8') as f:
                saved = json.load(f)
                # Merge with defaults to handle missing keys
                return {**default_config, **saved}
    except Exception:
        pass
    return default_config


@app.post("/api/config/thresholds")
def save_thresholds(config: ThresholdConfig):
    """保存预警阈值配置"""
    import json, os
    config_path = os.path.join(os.path.dirname(__file__), 'data', 'thresholds.json')
    os.makedirs(os.path.dirname(config_path), exist_ok=True)
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config.dict(), f, ensure_ascii=False, indent=2)
    return {"message": "保存成功", "config": config.dict()}


# 挂载静态文件目录
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
app.mount("/dashboard/assets", StaticFiles(directory=str(DASHBOARD_DIR / "assets")), name="dashboard-assets")