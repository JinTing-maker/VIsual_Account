# 会计报表模块实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现会计报表模块，包括科目余额表、资产负债表、利润表三大核心报表，以及完整的数据穿透功能。

**Architecture:** 采用模块化分层架构，后端包含科目余额计算引擎、报表生成器、数据穿透服务；前端集成到现有 Vue 3 应用，使用树形表格展示科目余额表，左右分栏展示资产负债表。

**Tech Stack:** FastAPI + SQLite + Vue 3 + Tailwind CSS

## Global Constraints

- 所有报表数据来源必须且只能是状态为 'posted' 的凭证记录
- 资产负债表必须进行恒等校验：资产 = 负债 + 所有者权益
- 科目余额表必须进行试算平衡校验：期初借方 = 期初贷方，本期借方 = 本期贷方，期末借方 = 期末贷方
- 所有金额字段必须右对齐，千分位格式化，保留两位小数
- 负数金额使用红色字体并带括号展示
- 金额为 0 时显示为 '-'

---

## 文件结构

### 后端新增文件

```
account_system/
├── reports/
│   ├── __init__.py              # 模块初始化
│   ├── engine.py                # 科目余额计算引擎
│   ├── generators.py            # 报表生成器（资产负债表、利润表）
│   ├── mappings.py              # 报表项目映射配置
│   └── drill_down.py            # 数据穿透服务
│   └── exceptions.py            # 自定义异常类
├── data/
│   ├── balance_sheet_mappings.json    # 资产负债表默认配置
│   └── income_statement_mappings.json # 利润表默认配置
```

### 后端修改文件

```
account_system/
├── database.py                  # 新增报表相关表和 Repository
├── app.py                       # 新增报表 API 端点
├── schemas.py                   # 新增报表相关 Pydantic 模型
```

### 前端修改文件

```
account_system/
└── static/
    └── index.html               # 新增报表模块 Vue 代码
```

---

## 第一阶段：核心报表功能（后端）

### Task 1: 创建数据库表和索引

**Files:**
- Modify: `account_system/database.py`
- Test: 手动验证表创建成功

**Interfaces:**
- Consumes: 无
- Produces: `report_items` 表、`report_item_mappings` 表、索引

- [ ] **Step 1: 在 database.py 的 init_db() 函数中添加报表表创建 SQL**

在现有表创建代码后添加：

```python
# 创建报表项目表
cursor.execute("""
    CREATE TABLE IF NOT EXISTS report_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        report_type VARCHAR(20) NOT NULL,
        item_code VARCHAR(20) NOT NULL,
        item_name VARCHAR(100) NOT NULL,
        parent_code VARCHAR(20),
        display_order INTEGER NOT NULL,
        row_type VARCHAR(20) NOT NULL,
        indent_level INTEGER DEFAULT 0,
        is_custom BOOLEAN DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")

# 创建报表项目科目映射表
cursor.execute("""
    CREATE TABLE IF NOT EXISTS report_item_mappings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        item_id INTEGER NOT NULL,
        account_code VARCHAR(50) NOT NULL,
        operation VARCHAR(10) DEFAULT 'ADD',
        is_active BOOLEAN DEFAULT 1,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (item_id) REFERENCES report_items(id)
    )
""")

# 创建索引
cursor.execute("CREATE INDEX IF NOT EXISTS idx_report_items_type ON report_items(report_type)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_report_items_parent ON report_items(parent_code)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_report_mappings_item ON report_item_mappings(item_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_report_mappings_account ON report_item_mappings(account_code)")

# 查询优化索引
cursor.execute("CREATE INDEX IF NOT EXISTS idx_voucher_entries_account ON voucher_entries(account_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_vouchers_status_date ON vouchers(status, voucher_date)")
```

- [ ] **Step 2: 运行数据库初始化**

运行: `cd account_system && python -c "from database import init_db; init_db()"`

预期: 无错误输出

- [ ] **Step 3: 验证表创建成功**

运行: `sqlite3 account_system/accounting.db ".tables"`

预期: 输出包含 `report_items` 和 `report_item_mappings`

- [ ] **Step 4: 提交**

```bash
git add account_system/database.py
git commit -m "feat: add report_items and report_item_mappings tables with indexes"
```

---

### Task 2: 创建报表模块基础结构

**Files:**
- Create: `account_system/reports/__init__.py`
- Create: `account_system/reports/exceptions.py`
- Test: 无需测试（基础结构）

**Interfaces:**
- Consumes: 无
- Produces: `TrialBalanceError`, `BalanceSheetError`, `NoVoucherDataError` 异常类

- [ ] **Step 1: 创建 reports 模块目录**

运行: `mkdir -p account_system/reports`

- [ ] **Step 2: 创建 __init__.py**

```python
"""
会计报表模块

包含科目余额表、资产负债表、利润表的生成和计算逻辑
"""

from .engine import AccountBalanceEngine
from .generators import BalanceSheetGenerator, IncomeStatementGenerator
from .drill_down import DrillDownService
from .exceptions import (
    TrialBalanceError,
    BalanceSheetError,
    NoVoucherDataError
)

__all__ = [
    'AccountBalanceEngine',
    'BalanceSheetGenerator',
    'IncomeStatementGenerator',
    'DrillDownService',
    'TrialBalanceError',
    'BalanceSheetError',
    'NoVoucherDataError'
]
```

- [ ] **Step 3: 创建 exceptions.py**

```python
"""
报表模块自定义异常类
"""


class TrialBalanceError(Exception):
    """试算平衡错误"""
    
    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)
    
    def to_dict(self):
        return {
            'error': 'trial_balance_error',
            'message': self.message,
            'details': self.details,
            'suggestion': '请检查凭证数据是否存在借贷不平衡的情况'
        }


class BalanceSheetError(Exception):
    """资产负债表不平衡错误"""
    
    def __init__(self, message: str, assets: float, liab_equity: float):
        self.message = message
        self.assets = assets
        self.liab_equity = liab_equity
        self.difference = abs(assets - liab_equity)
        super().__init__(self.message)
    
    def to_dict(self):
        return {
            'error': 'balance_sheet_error',
            'message': self.message,
            'assets': self.assets,
            'liab_equity': self.liab_equity,
            'difference': self.difference,
            'suggestion': '请检查科目余额表是否平衡，或报表项目映射是否正确'
        }


class NoVoucherDataError(Exception):
    """无凭证数据错误"""
    
    def __init__(self, period: str):
        self.period = period
        self.message = f"期间 {period} 无已记账凭证数据"
        super().__init__(self.message)
    
    def to_dict(self):
        return {
            'error': 'no_voucher_data',
            'message': self.message,
            'period': self.period,
            'suggestion': '请先录入并记账凭证数据'
        }
```

- [ ] **Step 4: 提交**

```bash
git add account_system/reports/
git commit -m "feat: create reports module structure with custom exceptions"
```

---

### Task 3: 实现科目余额计算引擎

**Files:**
- Create: `account_system/reports/engine.py`
- Test: API 测试在后续任务

**Interfaces:**
- Consumes: `get_db()` from database.py, `TrialBalanceError` from exceptions.py
- Produces: `AccountBalanceEngine` 类，包含完整的计算方法

- [ ] **Step 1: 创建 engine.py 文件，实现完整的科目余额计算引擎**

文件包含以下核心方法：
- `_get_all_accounts()`: 获取所有科目（包含 id, code, name, direction, parent_id, level, is_leaf）
- `_get_posted_entries_in_period()`: 获取已记账凭证分录（account_id, debit_amount, credit_amount）
- `_calculate_opening_balance()`: 计算期初余额（根据科目方向计算借方/贷方余额）
- `_calculate_closing_balance()`: 计算期末余额（期初 + 本期发生额）
- `_build_hierarchy()`: 构建层级汇总（父科目余额 = 子科目余额之和）
- `_validate_trial_balance()`: 试算平衡校验（期初、本期、期末借贷平衡）
- `calculate_period_balance()`: 主计算方法（返回一级科目、合计、平衡状态）
- `get_children_balance()`: 获取子科目余额（按需加载）

代码实现参考设计文档第二部分"核心业务逻辑设计"中的完整代码。

- [ ] **Step 2: 提交**

```bash
git add account_system/reports/engine.py
git commit -m "feat: implement AccountBalanceEngine with all calculation methods"
```

---

### Task 4: 创建报表项目映射配置文件

**Files:**
- Create: `account_system/data/balance_sheet_mappings.json`
- Create: `account_system/data/income_statement_mappings.json`
- Test: 无需测试（配置文件）

**Interfaces:**
- Consumes: 无
- Produces: 资产负债表和利润表的默认映射配置

- [ ] **Step 1: 创建资产负债表映射配置文件**

创建 `balance_sheet_mappings.json`，包含以下内容：
- 资产项目：货币资金（1001+1002+1012）、应收账款（1122-1231）、存货（1401-1411系列）
- 负债项目：短期借款（2001）、应付账款（2202）
- 权益项目：实收资本（4001）、未分配利润（4104）
- 合计项目：资产总计、负债合计、所有者权益合计

每个项目包含：item_code, item_name, parent_code, display_order, row_type, indent_level, mappings

- [ ] **Step 2: 创建利润表映射配置文件**

创建 `income_statement_mappings.json`，包含以下内容：
- 营业收入（6001+6051）
- 营业成本（6401+6402）
- 税金及附加（6403）
- 销售费用（6601）、管理费用（6602）、财务费用（6603）
- 营业外收入（6301）、营业外支出（6711）
- 所得税费用（6801）

- [ ] **Step 3: 提交**

```bash
git add account_system/data/balance_sheet_mappings.json
git add account_system/data/income_statement_mappings.json
git commit -m "feat: add default report item mappings for balance sheet and income statement"
```

---

### Task 5: 实现报表项目映射配置加载器

**Files:**
- Create: `account_system/reports/mappings.py`
- Test: 无需单独测试

**Interfaces:**
- Consumes: JSON 配置文件
- Produces: `ReportMappingConfig` 类，提供 `get_balance_sheet_mappings()`, `get_income_statement_mappings()` 方法

- [ ] **Step 1: 创建 mappings.py 文件**

实现 `ReportMappingConfig` 类，包含：
- `_load_json_file(filename)`: 加载 JSON 配置文件
- `get_balance_sheet_mappings()`: 返回分类后的资产负债表配置（assets, liabilities, equity）
- `get_income_statement_mappings()`: 返回利润表配置列表

- [ ] **Step 2: 提交**

```bash
git add account_system/reports/mappings.py
git commit -m "feat: implement ReportMappingConfig loader"
```

---

### Task 6: 实现资产负债表和利润表生成器

**Files:**
- Create: `account_system/reports/generators.py`
- Test: API 测试在后续任务

**Interfaces:**
- Consumes: `AccountBalanceEngine`, `ReportMappingConfig`, `BalanceSheetError`
- Produces: `BalanceSheetGenerator` 类（`generate()` 方法），`IncomeStatementGenerator` 类（`generate()` 方法）

- [ ] **Step 1: 创建 generators.py 文件**

实现两个生成器类：

**BalanceSheetGenerator**:
- `generate(period)`: 生成资产负债表
- `_calculate_items()`: 计算报表项目金额（根据科目映射汇总）
- `_find_account_amount()`: 查找科目金额（支持前缀匹配）
- 恒等校验：资产 = 负债 + 权益

**IncomeStatementGenerator**:
- `generate(period)`: 生成利润表（本期 + 本年累计）
- `_get_ytd_entries()`: 获取本年累计发生额
- `_calculate_items()`: 计算报表项目金额
- `_calculate_profit_steps()`: 阶梯式利润计算（毛利 → 营业利润 → 利润总额 → 净利润）

- [ ] **Step 2: 提交**

```bash
git add account_system/reports/generators.py
git commit -m "feat: implement BalanceSheetGenerator and IncomeStatementGenerator"
```

---

### Task 7: 实现数据穿透服务

**Files:**
- Create: `account_system/reports/drill_down.py`
- Test: API 测试在后续任务

**Interfaces:**
- Consumes: `get_db()`, `AccountBalanceEngine`
- Produces: `DrillDownService` 类，提供 `get_ledger(account_id, period)` 方法

- [ ] **Step 1: 创建 drill_down.py 文件**

实现 `DrillDownService` 类，包含：
- `get_ledger(account_id, period)`: 获取明细账
- `_get_account_info(account_id)`: 获取科目信息（code, name, direction）
- `_calculate_opening_balance_for_account()`: 计算科目期初余额
- `_get_period_entries_for_account()`: 获取科目本期分录（包含日期、凭证号、摘要、借贷金额）
- `_calculate_closing_balance_for_account()`: 计算科目期末余额

返回数据包含：account_id, account_code, account_name, period, opening_balance, entries, closing_balance, totals

- [ ] **Step 2: 提交**

```bash
git add account_system/reports/drill_down.py
git commit -m "feat: implement DrillDownService for ledger detail"
```

---

### Task 8: 添加报表相关 Pydantic 模型

**Files:**
- Modify: `account_system/schemas.py`
- Test: 无需单独测试

**Interfaces:**
- Consumes: 无
- Produces: 报表响应模型（用于 API 响应格式验证）

- [ ] **Step 1: 在 schemas.py 中添加报表响应模型**

添加以下 Pydantic 模型：

**科目余额表**:
- `TrialBalanceAccount`: 科目余额数据（account_id, account_code, account_name, level, direction, is_leaf, has_children, opening_debit/credit, current_debit/credit, closing_debit/credit, expanded, children）
- `TrialBalanceTotals`: 合计数据（opening_debit/credit, current_debit/credit, closing_debit/credit）
- `TrialBalanceResponse`: 响应模型（period, accounts, totals, is_balanced）

**资产负债表**:
- `BalanceSheetItem`: 报表项目（item_code, item_name, row_type, indent_level, amount, mappings）
- `BalanceSheetResponse`: 响应模型（period, period_end_date, assets, liabilities, equity, total_assets, total_liabilities, total_equity, total_liab_equity, is_balanced）

**利润表**:
- `IncomeStatementItem`: 报表项目（item_code, item_name, row_type, indent_level, current_amount, ytd_amount, mappings）
- `IncomeStatementResponse`: 响应模型（period, period_start_date, period_end_date, ytd_start_date, items, current_period_net_profit, ytd_net_profit）

**明细账**:
- `LedgerEntry`: 分录（date, voucher_number, voucher_id, summary, debit, credit, balance）
- `LedgerBalance`: 余额（debit, credit）
- `LedgerTotals`: 合计（debit, credit）
- `LedgerResponse`: 响应模型（account_id, account_code, account_name, period, opening_balance, entries, closing_balance, totals）

- [ ] **Step 2: 提交**

```bash
git add account_system/schemas.py
git commit -m "feat: add report-related Pydantic models"
```

---

### Task 9: 添加报表 API 端点

**Files:**
- Modify: `account_system/app.py`
- Test: API 测试在后续任务

**Interfaces:**
- Consumes: 报表生成器、穿透服务、Pydantic 模型
- Produces: `/api/reports/*` API 端点

- [ ] **Step 1: 在 app.py 中导入报表模块**

```python
from .reports import (
    AccountBalanceEngine,
    BalanceSheetGenerator,
    IncomeStatementGenerator,
    DrillDownService,
    TrialBalanceError,
    BalanceSheetError,
    NoVoucherDataError
)
from .schemas import (
    TrialBalanceResponse,
    BalanceSheetResponse,
    IncomeStatementResponse,
    LedgerResponse,
    ErrorResponse
)
```

- [ ] **Step 2: 添加科目余额表 API**

```python
@app.get("/api/reports/trial-balance", response_model=TrialBalanceResponse)
def get_trial_balance(period: str = "2026-06"):
    """获取科目余额表"""
    try:
        engine = AccountBalanceEngine()
        data = engine.calculate_period_balance(period)
        return data
    except TrialBalanceError as e:
        raise HTTPException(status_code=400, detail=e.to_dict())

@app.get("/api/reports/trial-balance/children")
def get_trial_balance_children(parent_id: int, period: str = "2026-06"):
    """获取科目余额表子科目"""
    try:
        engine = AccountBalanceEngine()
        children = engine.get_children_balance(parent_id, period)
        return children
    except TrialBalanceError as e:
        raise HTTPException(status_code=400, detail=e.to_dict())
```

- [ ] **Step 3: 添加资产负债表 API**

```python
@app.get("/api/reports/balance-sheet", response_model=BalanceSheetResponse)
def get_balance_sheet(period: str = "2026-06"):
    """获取资产负债表"""
    try:
        generator = BalanceSheetGenerator()
        data = generator.generate(period)
        return data
    except BalanceSheetError as e:
        raise HTTPException(status_code=400, detail=e.to_dict())
    except NoVoucherDataError as e:
        raise HTTPException(status_code=400, detail=e.to_dict())
```

- [ ] **Step 4: 添加利润表 API**

```python
@app.get("/api/reports/income-statement", response_model=IncomeStatementResponse)
def get_income_statement(period: str = "2026-06"):
    """获取利润表"""
    try:
        generator = IncomeStatementGenerator()
        data = generator.generate(period)
        return data
    except NoVoucherDataError as e:
        raise HTTPException(status_code=400, detail=e.to_dict())
```

- [ ] **Step 5: 添加明细账 API**

```python
@app.get("/api/reports/ledger", response_model=LedgerResponse)
def get_ledger(account_id: int, period: str = "2026-06"):
    """获取明细账"""
    try:
        service = DrillDownService()
        data = service.get_ledger(account_id, period)
        return data
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
```

- [ ] **Step 6: 提交**

```bash
git add account_system/app.py
git commit -m "feat: add report API endpoints"
```

---

### Task 10: 测试后端报表 API

**Files:**
- Test: API 测试
- 无需修改文件

**Interfaces:**
- Consumes: 报表 API 端点
- Produces: 测试验证结果

- [ ] **Step 1: 启动服务器**

运行: `cd account_system && python app.py`

- [ ] **Step 2: 测试科目余额表 API**

运行: `curl "http://localhost:8000/api/reports/trial-balance?period=2026-06"`

- [ ] **Step 3: 测试资产负债表 API**

运行: `curl "http://localhost:8000/api/reports/balance-sheet?period=2026-06"`

- [ ] **Step 4: 测试利润表 API**

运行: `curl "http://localhost:8000/api/reports/income-statement?period=2026-06"`

- [ ] **Step 5: 测试明细账 API**

运行: `curl "http://localhost:8000/api/reports/ledger?account_id=1&period=2026-06"`

---

## 第二阶段：前端报表界面

### Task 11: 添加报表模块导航和期间选择器

**Files:**
- Modify: `account_system/static/index.html`
- Test: 前端测试

**Interfaces:**
- Consumes: 无
- Produces: 报表模块导航、期间选择器

- [ ] **Step 1: 在导航菜单中添加报表模块选项**

- [ ] **Step 2: 在 Vue data 中添加报表相关数据**

- [ ] **Step 3: 添加期间选择器组件**

- [ ] **Step 4: 提交**

```bash
git add account_system/static/index.html
git commit -m "feat: add report module navigation and period selector"
```

---

### Task 12: 实现科目余额表前端界面

**Files:**
- Modify: `account_system/static/index.html`
- Test: 前端测试

**Interfaces:**
- Consumes: 科目余额表 API
- Produces: 科目余额表树形表格界面

- [ ] **Step 1: 添加科目余额表 HTML 结构**

- [ ] **Step 2: 实现 loadTrialBalance 方法**

- [ ] **Step 3: 实现树形表格展开/折叠逻辑**

- [ ] **Step 4: 实现金额格式化函数**

- [ ] **Step 5: 提交**

```bash
git add account_system/static/index.html
git commit -m "feat: implement trial balance frontend with tree table"
```

---

### Task 13: 实现资产负债表前端界面

**Files:**
- Modify: `account_system/static/index.html`
- Test: 前端测试

**Interfaces:**
- Consumes: 资产负债表 API
- Produces: 资产负债表左右分栏界面

- [ ] **Step 1: 添加资产负债表 HTML 结构（左右分栏）**

- [ ] **Step 2: 实现 loadBalanceSheet 方法**

- [ ] **Step 3: 实现穿透链接组件**

- [ ] **Step 4: 提交**

```bash
git add account_system/static/index.html
git commit -m "feat: implement balance sheet frontend with left-right layout"
```

---

### Task 14: 实现利润表前端界面

**Files:**
- Modify: `account_system/static/index.html`
- Test: 前端测试

**Interfaces:**
- Consumes: 利润表 API
- Produces: 利润表阶梯式界面

- [ ] **Step 1: 添加利润表 HTML 结构**

- [ ] **Step 2: 实现 loadIncomeStatement 方法**

- [ ] **Step 3: 提交**

```bash
git add account_system/static/index.html
git commit -m "feat: implement income statement frontend"
```

---

### Task 15: 实现明细账前端界面

**Files:**
- Modify: `account_system/static/index.html`
- Test: 前端测试

**Interfaces:**
- Consumes: 明细账 API
- Produces: 明细账界面

- [ ] **Step 1: 添加明细账 HTML 结构**

- [ ] **Step 2: 实现 loadLedger 方法**

- [ ] **Step 3: 实现穿透到凭证详情的逻辑**

- [ ] **Step 4: 提交**

```bash
git add account_system/static/index.html
git commit -m "feat: implement ledger detail frontend"
```

---

### Task 16: 实现数据穿透逻辑

**Files:**
- Modify: `account_system/static/index.html`
- Test: 前端测试

**Interfaces:**
- Consumes: 所有报表 API
- Produces: 完整的数据穿透功能

- [ ] **Step 1: 实现资产负债表穿透到科目余额表**

- [ ] **Step 2: 实现科目余额表穿透到明细账**

- [ ] **Step 3: 实现明细账穿透到凭证详情**

- [ ] **Step 4: 提交**

```bash
git add account_system/static/index.html
git commit -m "feat: implement drill-down logic for all reports"
```

---

### Task 17: 最终测试和验收

**Files:**
- Test: 完整功能测试
- 无需修改文件

**Interfaces:**
- Consumes: 所有报表功能
- Produces: 验收结果

- [ ] **Step 1: 测试科目余额表完整功能**

- [ ] **Step 2: 测试资产负债表完整功能**

- [ ] **Step 3: 测试利润表完整功能**

- [ ] **Step 4: 测试数据穿透完整流程**

- [ ] **Step 5: 验收确认**

---

## 第三阶段：报表配置功能（预留）

### Task 18: 报表项目映射配置管理 API（预留）

**Files:**
- Modify: `account_system/app.py`
- Test: API 测试

**Interfaces:**
- Consumes: 报表项目映射配置
- Produces: 配置管理 API

- [ ] **Step 1: 添加获取配置 API**

- [ ] **Step 2: 添加更新配置 API**

- [ ] **Step 3: 提交**

---

### Task 19: 报表项目映射配置管理前端（预留）

**Files:**
- Modify: `account_system/static/index.html`
- Test: 前端测试

**Interfaces:**
- Consumes: 配置管理 API
- Produces: 配置管理界面

- [ ] **Step 1: 添加配置管理界面**

- [ ] **Step 2: 提交**

---

## 第四阶段：导出和打印功能（预留）

### Task 20: 导出 Excel 功能（预留）

**Files:**
- Modify: `account_system/app.py`
- Modify: `account_system/static/index.html`
- Test: 功能测试

**Interfaces:**
- Consumes: 报表数据
- Produces: Excel 导出功能

- [ ] **Step 1: 添加 Excel 导出 API**

- [ ] **Step 2: 添加前端导出按钮**

- [ ] **Step 3: 提交**

---

### Task 21: 导出 PDF 和打印功能（预留）

**Files:**
- Modify: `account_system/static/index.html`
- Test: 功能测试

**Interfaces:**
- Consumes: 报表数据
- Produces: PDF 导出和打印功能

- [ ] **Step 1: 添加 PDF 导出功能**

- [ ] **Step 2: 添加打印功能**

- [ ] **Step 3: 提交**

---

## 关键里程碑

### 里程碑 1：后端报表功能完成
- Task 1-10 完成
- 所有报表 API 可用
- 试算平衡和恒等校验通过

### 里程碑 2：前端报表界面完成
- Task 11-16 完成
- 所有报表界面可展示
- 数据穿透功能可用

### 里程碑 3：系统验收
- Task 17 完成
- 所有功能正常
- 穿透逻辑完整

---

## 风险和应对

### 风险 1：科目余额计算复杂
- 应对：先实现简单版本，逐步优化

### 风险 2：报表项目映射配置复杂
- 应对：先使用内置默认配置，预留扩展接口

### 风险 3：穿透逻辑实现复杂
- 应对：先实现两层穿透，逐步完善

### 风险 4：前端树形表格实现复杂
- 应对：使用简单的递归组件，避免引入新库