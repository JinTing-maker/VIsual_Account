# 会计报表模块设计文档

## 概述

本文档描述了会计报表模块的完整设计方案，包括科目余额表、资产负债表、利润表三大核心财务报表，以及完整的数据穿透功能。

## 设计决策

### 1. 报表数据计算时机
**决策：实时计算方案**
- 每次打开报表页面时，从凭证数据实时计算
- 优点：数据始终最新，无需维护中间表
- 适用场景：当前系统规模较小，凭证数量不多

### 2. 报表项目映射配置方式
**决策：内置默认配置 + 可选覆盖方案**
- 系统内置标准企业会计准则的默认映射
- 支持通过数据库表覆盖特定项目
- 优点：开箱即用，兼顾灵活性

### 3. 数据穿透实现层级
**决策：完整四层穿透方案**
- 层级 1：资产负债表/利润表项目 → 科目余额表
- 层级 2：科目余额表科目 → 明细账
- 层级 3：明细账分录 → 原始凭证详情
- 优点：完整的审计追溯链，符合财务审计要求

### 4. 科目余额表层级展示方式
**决策：按需加载方案**
- 默认只加载一级科目数据
- 点击展开时，动态加载下级科目
- 优点：初始加载快，适合科目数量多的场景

### 5. 导出功能优先级
**决策：分阶段实现方案**
- 第一阶段：核心报表功能
- 第二阶段：导出 Excel 功能
- 第三阶段：导出 PDF 和打印功能
- 优点：快速交付核心功能，逐步完善

### 6. 整体架构方案
**决策：模块化分层架构**
- 后端：数据访问层、业务逻辑层、配置管理层、API 层
- 前端：页面组件、公共组件、工具函数
- 优点：职责清晰，易于测试和维护

## 数据库设计

### 报表项目映射配置表

```sql
-- 报表项目表
CREATE TABLE report_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    report_type VARCHAR(20) NOT NULL,           -- 'balance_sheet' 或 'income_statement'
    item_code VARCHAR(20) NOT NULL,              -- 项目编码（如 'A001', 'B001'）
    item_name VARCHAR(100) NOT NULL,             -- 项目名称（如 '货币资金', '应收账款'）
    parent_code VARCHAR(20),                      -- 父项目编码（用于层级关系）
    display_order INTEGER NOT NULL,               -- 显示顺序
    row_type VARCHAR(20) NOT NULL,               -- 'header'（标题行）, 'item'（数据行）, 'total'（合计行）
    indent_level INTEGER DEFAULT 0,               -- 缩进层级（用于显示）
    is_custom BOOLEAN DEFAULT 0,                  -- 是否自定义项目（用于覆盖默认配置）
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 报表项目科目映射表
CREATE TABLE report_item_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    item_id INTEGER NOT NULL,                     -- 关联 report_items.id
    account_code VARCHAR(50) NOT NULL,           -- 科目代码（支持前缀匹配）
    operation VARCHAR(10) DEFAULT 'ADD',          -- 运算规则：'ADD'（加）, 'SUBTRACT'（减）
    is_active BOOLEAN DEFAULT 1,                  -- 是否启用
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (item_id) REFERENCES report_items(id)
);

-- 创建索引
CREATE INDEX idx_report_items_type ON report_items(report_type);
CREATE INDEX idx_report_items_parent ON report_items(parent_code);
CREATE INDEX idx_report_mappings_item ON report_item_mappings(item_id);
CREATE INDEX idx_report_mappings_account ON report_item_mappings(account_code);

-- 查询优化索引
CREATE INDEX idx_voucher_entries_account ON voucher_entries(account_id);
CREATE INDEX idx_vouchers_status_date ON vouchers(status, voucher_date);
```

### 内置默认配置数据

系统启动时，会自动初始化标准企业会计准则的报表项目映射配置：

**资产负债表项目示例**：
- 货币资金 = 1001（现金）+ 1002（银行存款）+ 1012（其他货币资金）
- 应收账款 = 1122（应收账款）- 1231（坏账准备）
- 存货 = 1401（材料采购）+ 1402（在途物资）+ 1403（原材料）+ ...

**利润表项目示例**：
- 营业收入 = 6001（主营业务收入）+ 6051（其他业务收入）
- 营业成本 = 6401（主营业务成本）+ 6402（其他业务成本）
- ...

## 核心业务逻辑

### 科目余额计算引擎

**核心算法**：

```python
class AccountBalanceEngine:
    """科目余额计算引擎"""
    
    def calculate_period_balance(self, period: str) -> List[Dict]:
        """
        计算指定期间的科目余额表
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            科目余额列表，包含期初、本期发生额、期末余额
        """
        # 1. 获取所有科目（构建科目树）
        accounts = self._get_all_accounts()
        
        # 2. 计算期初余额（该期间之前的累计）
        opening_balances = self._calculate_opening_balance(period)
        
        # 3. 计算本期发生额（该期间内已记账凭证）
        current_period_entries = self._get_posted_entries_in_period(period)
        
        # 4. 计算期末余额
        closing_balances = self._calculate_closing_balance(
            accounts, opening_balances, current_period_entries
        )
        
        # 5. 构建层级汇总（父科目余额 = 子科目余额之和）
        trial_balance = self._build_hierarchy(accounts, closing_balances)
        
        # 6. 试算平衡校验
        self._validate_trial_balance(trial_balance)
        
        return trial_balance
    
    def _calculate_opening_balance(self, period: str) -> Dict[int, Dict]:
        """
        计算期初余额
        
        逻辑：汇总该期间之前所有已记账凭证的发生额
        """
        period_start = f"{period}-01"
        
        # 查询该期间之前的所有已记账凭证分录
        query = """
            SELECT 
                ve.account_id,
                a.direction,
                SUM(ve.debit_amount) as total_debit,
                SUM(ve.credit_amount) as total_credit
            FROM voucher_entries ve
            JOIN vouchers v ON ve.voucher_id = v.id
            JOIN accounts a ON ve.account_id = a.id
            WHERE v.status = 'posted' 
              AND v.voucher_date < ?
            GROUP BY ve.account_id
        """
        
        balances = {}
        for row in self.db.execute(query, (period_start,)):
            account_id, direction, total_debit, total_credit = row
            
            # 根据科目方向计算余额
            if direction == 'debit':  # 借方科目
                balance = total_debit - total_credit
                balances[account_id] = {
                    'debit': balance if balance > 0 else 0,
                    'credit': abs(balance) if balance < 0 else 0
                }
            else:  # 贷方科目
                balance = total_credit - total_debit
                balances[account_id] = {
                    'debit': abs(balance) if balance < 0 else 0,
                    'credit': balance if balance > 0 else 0
                }
        
        return balances
    
    def _calculate_closing_balance(
        self, 
        accounts: List, 
        opening: Dict, 
        current_entries: List
    ) -> Dict[int, Dict]:
        """
        计算期末余额
        
        公式：
        - 借方科目：期末 = 期初借 - 期初贷 + 本期借 - 本期贷
        - 贷方科目：期末 = 期初贷 - 期初借 + 本期贷 - 本期借
        """
        closing = {}
        
        for account in accounts:
            account_id = account['id']
            direction = account['direction']
            
            # 期初
            opening_debit = opening.get(account_id, {}).get('debit', 0)
            opening_credit = opening.get(account_id, {}).get('credit', 0)
            
            # 本期发生额
            current_debit = sum(e['debit_amount'] for e in current_entries 
                              if e['account_id'] == account_id)
            current_credit = sum(e['credit_amount'] for e in current_entries 
                                if e['account_id'] == account_id)
            
            # 计算期末
            if direction == 'debit':
                closing_balance = (opening_debit - opening_credit + 
                                  current_debit - current_credit)
            else:
                closing_balance = (opening_credit - opening_debit + 
                                  current_credit - current_debit)
            
            closing[account_id] = {
                'opening_debit': opening_debit,
                'opening_credit': opening_credit,
                'current_debit': current_debit,
                'current_credit': current_credit,
                'closing_debit': closing_balance if closing_balance > 0 else 0,
                'closing_credit': abs(closing_balance) if closing_balance < 0 else 0
            }
        
        return closing
    
    def _validate_trial_balance(self, trial_balance: List) -> None:
        """
        试算平衡校验
        
        必须满足：
        1. 期初借方合计 = 期初贷方合计
        2. 本期借方发生额合计 = 本期贷方发生额合计
        3. 期末借方合计 = 期末贷方合计
        """
        totals = {
            'opening_debit': 0,
            'opening_credit': 0,
            'current_debit': 0,
            'current_credit': 0,
            'closing_debit': 0,
            'closing_credit': 0
        }
        
        for item in trial_balance:
            if item['is_leaf']:  # 只汇总末级科目
                totals['opening_debit'] += item['opening_debit']
                totals['opening_credit'] += item['opening_credit']
                totals['current_debit'] += item['current_debit']
                totals['current_credit'] += item['current_credit']
                totals['closing_debit'] += item['closing_debit']
                totals['closing_credit'] += item['closing_credit']
        
        # 校验
        errors = []
        if abs(totals['opening_debit'] - totals['opening_credit']) > 0.01:
            errors.append(f"期初不平衡：借方 {totals['opening_debit']:.2f}，贷方 {totals['opening_credit']:.2f}")
        if abs(totals['current_debit'] - totals['current_credit']) > 0.01:
            errors.append(f"本期发生额不平衡：借方 {totals['current_debit']:.2f}，贷方 {totals['current_credit']:.2f}")
        if abs(totals['closing_debit'] - totals['closing_credit']) > 0.01:
            errors.append(f"期末不平衡：借方 {totals['closing_debit']:.2f}，贷方 {totals['closing_credit']:.2f}")
        
        if errors:
            raise TrialBalanceError("\n".join(errors))
```

### 资产负债表生成器

**核心逻辑**：

```python
class BalanceSheetGenerator:
    """资产负债表生成器"""
    
    def generate(self, period: str) -> Dict:
        """
        生成资产负债表
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            资产负债表数据（左侧资产，右侧负债+权益）
        """
        # 1. 获取科目余额数据
        trial_balance = self.balance_engine.calculate_period_balance(period)
        
        # 2. 获取报表项目映射配置
        mappings = self._get_report_mappings('balance_sheet')
        
        # 3. 计算每个报表项目的金额
        assets = self._calculate_items(mappings['assets'], trial_balance)
        liabilities = self._calculate_items(mappings['liabilities'], trial_balance)
        equity = self._calculate_items(mappings['equity'], trial_balance)
        
        # 4. 特殊处理：未分配利润
        # 未分配利润 = 科目余额 + 本年累计净利润
        equity = self._adjust_retained_earnings(equity, trial_balance, period)
        
        # 5. 恒等校验：资产 = 负债 + 所有者权益
        total_assets = sum(item['amount'] for item in assets if item['row_type'] == 'total')
        total_liab_equity = (sum(item['amount'] for item in liabilities if item['row_type'] == 'total') +
                            sum(item['amount'] for item in equity if item['row_type'] == 'total'))
        
        if abs(total_assets - total_liab_equity) > 0.01:
            raise BalanceSheetError(
                f"资产负债表不平衡：资产 {total_assets:.2f}，负债+权益 {total_liab_equity:.2f}"
            )
        
        return {
            'period': period,
            'assets': assets,
            'liabilities': liabilities,
            'equity': equity,
            'total_assets': total_assets,
            'total_liab_equity': total_liab_equity,
            'is_balanced': True
        }
    
    def _calculate_items(self, items_config: List, trial_balance: List) -> List:
        """
        计算报表项目金额
        
        根据映射配置，从科目余额中提取对应科目的金额
        """
        results = []
        
        for item in items_config:
            amount = 0
            
            # 遍历该项目的科目映射
            for mapping in item['mappings']:
                account_code = mapping['account_code']
                operation = mapping['operation']
                
                # 查找匹配的科目（支持前缀匹配）
                matched_accounts = self._find_accounts_by_prefix(
                    account_code, trial_balance
                )
                
                # 汇总金额
                for account in matched_accounts:
                    # 资产负债表取期末余额
                    if account['direction'] == 'debit':
                        account_amount = account['closing_debit']
                    else:
                        account_amount = account['closing_credit']
                    
                    if operation == 'ADD':
                        amount += account_amount
                    else:  # SUBTRACT
                        amount -= account_amount
            
            results.append({
                'item_code': item['item_code'],
                'item_name': item['item_name'],
                'amount': amount,
                'row_type': item['row_type'],
                'indent_level': item['indent_level'],
                'mappings': item['mappings']  # 保留映射信息，用于穿透
            })
        
        return results
```

### 利润表生成器

**核心逻辑**：

```python
class IncomeStatementGenerator:
    """利润表生成器"""
    
    def generate(self, period: str) -> Dict:
        """
        生成利润表
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            利润表数据（本期金额 + 本年累计金额）
        """
        # 1. 获取本期发生额
        current_period = self._get_period_entries(period)
        
        # 2. 获取本年累计发生额（年初至本期）
        ytd_period = self._get_ytd_entries(period)
        
        # 3. 获取报表项目映射配置
        mappings = self._get_report_mappings('income_statement')
        
        # 4. 计算每个报表项目
        items = self._calculate_items(mappings, current_period, ytd_period)
        
        # 5. 计算阶梯式利润
        items = self._calculate_profit_steps(items)
        
        return {
            'period': period,
            'items': items,
            'current_period_net_profit': items[-1]['current_amount'],
            'ytd_net_profit': items[-1]['ytd_amount']
        }
    
    def _calculate_profit_steps(self, items: List) -> List:
        """
        阶梯式利润计算
        
        营业收入 - 营业成本 = 毛利
        毛利 - 税金及附加 - 期间费用 = 营业利润
        营业利润 + 营业外收入 - 营业外支出 = 利润总额
        利润总额 - 所得税费用 = 净利润
        """
        # 提取各项金额并计算阶梯
        # ... 详细实现见代码
```

## 前端架构

### 组件树结构

```
App.vue
└── 会计报表模块
    ├── PeriodSelector.vue          # 期间选择器
    ├── TrialBalance.vue            # 科目余额表
    │   ├── TrialBalanceTable.vue   # 树形表格组件
    │   └── TrialBalanceRow.vue     # 表格行组件
    ├── BalanceSheet.vue            # 资产负债表
    │   ├── BalanceSheetLeft.vue    # 左侧资产栏
    │   └── BalanceSheetRight.vue   # 右侧负债+权益栏
    ├── IncomeStatement.vue         # 利润表
    │   └── IncomeStatementTable.vue # 利润表表格
    ├── LedgerDetail.vue            # 明细账
    │   ├── AccountSelector.vue     # 科目选择器
    │   └── LedgerTable.vue         # 明细账表格
    └── 公共组件
        ├── ReportTable.vue         # 通用报表表格
        ├── DrillDownLink.vue       # 穿透链接组件
        ├── AmountCell.vue          # 金额单元格
        └── ExportButton.vue        # 导出按钮（预留）
```

### API 调用流程

**科目余额表流程**：
```javascript
// 1. 用户选择期间
selectPeriod(period: '2026-06')

// 2. 调用 API 获取科目余额数据
GET /api/reports/trial-balance?period=2026-06

// 3. 响应数据结构
{
  "period": "2026-06",
  "accounts": [
    {
      "account_id": 1,
      "account_code": "1001",
      "account_name": "库存现金",
      "level": 1,
      "parent_id": null,
      "has_children": true,
      "opening_debit": 10000.00,
      "opening_credit": 0,
      "current_debit": 5000.00,
      "current_credit": 3000.00,
      "closing_debit": 12000.00,
      "closing_credit": 0,
      "is_leaf": false
    }
  ],
  "totals": {
    "opening_debit": 100000.00,
    "opening_credit": 100000.00,
    "current_debit": 50000.00,
    "current_credit": 50000.00,
    "closing_debit": 120000.00,
    "closing_credit": 120000.00
  },
  "is_balanced": true
}

// 4. 用户点击科目展开下级
GET /api/reports/trial-balance/children?parent_id=1&period=2026-06

// 5. 用户点击科目穿透到明细账
GET /api/reports/ledger?account_id=1&period=2026-06
```

**资产负债表流程**：
```javascript
// 1. 用户选择期间
selectPeriod(period: '2026-06')

// 2. 调用 API 获取资产负债表数据
GET /api/reports/balance-sheet?period=2026-06

// 3. 响应数据结构
{
  "period": "2026-06",
  "assets": [
    {
      "item_code": "A001",
      "item_name": "流动资产",
      "row_type": "header",
      "indent_level": 0,
      "amount": null,
      "mappings": []
    },
    {
      "item_code": "A002",
      "item_name": "货币资金",
      "row_type": "item",
      "indent_level": 1,
      "amount": 150000.00,
      "mappings": [
        {"account_code": "1001", "account_name": "库存现金", "amount": 10000.00},
        {"account_code": "1002", "account_name": "银行存款", "amount": 140000.00}
      ]
    }
  ],
  "liabilities": [ /* 负债项目 */ ],
  "equity": [ /* 权益项目 */ ],
  "total_assets": 500000.00,
  "total_liab_equity": 500000.00,
  "is_balanced": true
}

// 4. 用户点击"货币资金"穿透到科目余额表
// 跳转到科目余额表，并高亮显示相关科目
```

**利润表流程**：
```javascript
// 1. 用户选择期间
selectPeriod(period: '2026-06')

// 2. 调用 API 获取利润表数据
GET /api/reports/income-statement?period=2026-06

// 3. 响应数据结构
{
  "period": "2026-06",
  "items": [
    {
      "item_code": "I001",
      "item_name": "营业收入",
      "row_type": "item",
      "current_amount": 100000.00,
      "ytd_amount": 600000.00,
      "mappings": [
        {"account_code": "6001", "account_name": "主营业务收入", "current": 90000.00, "ytd": 540000.00},
        {"account_code": "6051", "account_name": "其他业务收入", "current": 10000.00, "ytd": 60000.00}
      ]
    }
  ],
  "current_period_net_profit": 15000.00,
  "ytd_net_profit": 90000.00
}
```

### 关键组件设计

**科目余额表树形表格**：
- 支持按需加载子科目
- 显示期初、本期、期末余额
- 试算平衡校验提示
- 穿透到明细账

**资产负债表左右分栏**：
- 左侧资产栏
- 右侧负债+权益栏
- 恒等校验提示
- 穿透到科目余额表

**利润表阶梯式展示**：
- 本期金额 + 本年累计金额
- 阶梯式利润计算展示
- 穿透到科目余额表

## API 端点设计

### 科目余额表 API

```python
# 获取科目余额表（一级科目）
GET /api/reports/trial-balance?period=2026-06

# 获取子科目余额（按需加载）
GET /api/reports/trial-balance/children?parent_id=1&period=2026-06
```

### 资产负债表 API

```python
# 获取资产负债表
GET /api/reports/balance-sheet?period=2026-06
```

### 利润表 API

```python
# 获取利润表
GET /api/reports/income-statement?period=2026-06
```

### 明细账 API

```python
# 获取明细账
GET /api/reports/ledger?account_id=1&period=2026-06

# 穿透到凭证详情
GET /api/vouchers/{voucher_id}
```

### 报表项目映射配置 API（预留）

```python
# 获取报表项目配置（管理员功能）
GET /api/reports/config/balance-sheet

# 更新报表项目配置（管理员功能）
PUT /api/reports/config/balance-sheet
```

## 错误处理

### 试算平衡错误

```python
class TrialBalanceError(Exception):
    """试算平衡错误"""
    def __init__(self, message: str, details: Dict = None):
        self.message = message
        self.details = details
        super().__init__(self.message)
```

### 资产负债表不平衡错误

```python
class BalanceSheetError(Exception):
    """资产负债表不平衡错误"""
    def __init__(self, message: str, assets: float, liab_equity: float):
        self.message = message
        self.assets = assets
        self.liab_equity = liab_equity
        self.difference = abs(assets - liab_equity)
        super().__init__(self.message)
```

### 无凭证数据错误

```python
class NoVoucherDataError(Exception):
    """无凭证数据错误"""
    def __init__(self, period: str):
        self.period = period
        self.message = f"期间 {period} 无已记账凭证数据"
        super().__init__(self.message)
```

## 测试设计

### 单元测试

- 期初余额计算测试
- 本期发生额计算测试
- 期末余额计算测试
- 试算平衡校验测试
- 层级汇总测试

### 集成测试

- 资产负债表生成测试
- 资产负债表穿透测试
- 未分配利润计算测试

### API 测试

- 科目余额表 API 测试
- 资产负债表 API 测试
- 利润表 API 测试
- 明细账 API 测试

## 性能优化

### SQL 查询优化

- 使用索引优化查询
- 使用批量查询减少数据库访问
- 使用 SQL 聚合函数

### 缓存策略（第二阶段）

- 缓存科目余额数据
- 使用 Redis 或内存缓存
- 记账后清除缓存

## 实施计划

### 第一阶段：核心报表功能（优先级：高）

- 任务 1：数据库表创建和索引优化
- 任务 2：科目余额计算引擎开发
- 任务 3：科目余额表前端实现
- 任务 4：资产负债表生成器开发
- 任务 5：资产负债表前端实现
- 任务 6：利润表生成器开发
- 任务 7：利润表前端实现

### 第二阶段：数据穿透功能（优先级：高）

- 任务 8：明细账 API 开发
- 任务 9：明细账前端实现
- 任务 10：穿透链接组件开发
- 任务 11：穿透逻辑集成

### 第三阶段：报表配置功能（优先级：中）

- 任务 12：报表项目映射配置表初始化
- 任务 13：内置默认配置数据加载
- 任务 14：配置管理 API 开发（预留）
- 任务 15：配置管理前端界面（预留）

### 第四阶段：导出和打印功能（优先级：低）

- 任务 16：导出 Excel 功能
- 任务 17：导出 PDF 功能
- 任务 18：打印功能

## 文件结构

### 后端新增文件

```
account_system/
├── reports/
│   ├── __init__.py
│   ├── engine.py              # 科目余额计算引擎
│   ├── generators.py          # 报表生成器
│   ├── mappings.py            # 报表项目映射配置
│   └── drill_down.py          # 数据穿透服务
├── data/
│   ├── balance_sheet_mappings.json    # 资产负债表默认配置
│   └── income_statement_mappings.json # 利润表默认配置
```

### 前端新增代码

集成到现有 index.html，新增 Vue 模块：
- 科目余额表模块
- 资产负债表模块
- 利润表模块
- 明细账模块

## 关键里程碑

### 里程碑 1：科目余额表完成

- 后端 API 可用
- 前端树形表格可展示
- 试算平衡校验通过

### 里程碑 2：三大报表完成

- 资产负债表恒等校验通过
- 利润表阶梯式计算正确
- 前端展示格式化正确

### 里程碑 3：数据穿透完成

- 报表项目可穿透到科目余额表
- 科目余额表可穿透到明细账
- 明细账可穿透到凭证详情

### 里程碑 4：系统验收

- 所有报表功能正常
- 穿透逻辑完整
- 错误处理完善

## 风险和应对

### 风险 1：科目余额计算复杂

- 应对：先实现简单版本，逐步优化

### 风险 2：报表项目映射配置复杂

- 应对：先使用内置默认配置，预留扩展接口

### 风险 3：穿透逻辑实现复杂

- 应对：先实现两层穿透，逐步完善

### 风险 4：前端树形表格实现复杂

- 应对：使用简单的递归组件，避免引入新库

## 技术栈

### 后端

- FastAPI（现有框架）
- SQLite（现有数据库）
- Python 3.8+（现有环境）

### 前端

- Vue 3（现有框架）
- Tailwind CSS（现有样式框架）
- 无需引入新的 UI 库

### 新增依赖

- 后端：无需新增依赖
- 前端：无需新增依赖