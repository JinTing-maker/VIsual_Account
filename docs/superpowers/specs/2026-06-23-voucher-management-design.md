# 会计凭证管理模块设计文档

## 1. 概述

在已完成的"会计科目管理"模块基础上，开发"会计凭证管理"模块，实现完整的借贷记账法凭证录入、审核、记账流程，并与科目模块建立安全联动机制。

## 2. 数据库设计

### 2.1 vouchers 表（凭证头）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| voucher_date | DATE | 记账日期 |
| voucher_word | TEXT | 凭证字，固定为"记" |
| voucher_number | TEXT | 凭证号，格式 YYYY-MM-NNN（如 2024-01-001） |
| attachment_count | INTEGER | 附单据数，默认 0 |
| status | TEXT | 状态：draft（编制）、audited（已审核）、posted（已记账） |
| creator | TEXT | 编制人（创建时填写） |
| auditor | TEXT | 审核人（审核时填写） |
| poster | TEXT | 记账人（记账时填写） |
| created_at | TIMESTAMP | 创建时间 |
| updated_at | TIMESTAMP | 更新时间 |

**索引**：
- `idx_voucher_number` on (voucher_number)
- `idx_voucher_date` on (voucher_date)
- `idx_status` on (status)

### 2.2 voucher_entries 表（凭证分录）

| 字段 | 类型 | 说明 |
|------|------|------|
| id | INTEGER | 主键，自增 |
| voucher_id | INTEGER | 外键，关联 vouchers.id |
| summary | TEXT | 摘要 |
| account_id | INTEGER | 外键，关联 accounts.id（必须存在） |
| debit_amount | DECIMAL(18,2) | 借方金额，默认 0 |
| credit_amount | DECIMAL(18,2) | 贷方金额，默认 0 |

**索引**：
- `idx_voucher_id` on (voucher_id)
- `idx_account_id` on (account_id)

**约束**：
- 同一行中，debit_amount 和 credit_amount 不能同时有值（互斥）
- account_id 必须关联 accounts 表中已存在的末级科目

## 3. 状态机设计

### 3.1 状态流转

```
编制(draft) ──[审核]──> 已审核(audited) ──[记账]──> 已记账(posted)
      ↑                    │
      └──[反审核]──────────┘
```

### 3.2 状态权限矩阵

| 状态 | 可修改 | 可删除 | 可审核 | 可反审核 | 可记账 |
|------|--------|--------|--------|----------|--------|
| draft | ✓ | ✓ | ✓ | - | - |
| audited | - | - | - | ✓ | ✓ |
| posted | - | - | - | - | - |

**说明**：
- `posted` 状态为终端状态，不可逆，不允许任何修改操作
- 状态切换通过专用 API 实现，不通过通用更新接口

## 4. API 设计

### 4.1 凭证管理 API

| 方法 | 路径 | 说明 | 状态限制 |
|------|------|------|----------|
| GET | /api/vouchers | 凭证列表（支持按日期、状态筛选） | - |
| POST | /api/vouchers | 创建凭证 | - |
| GET | /api/vouchers/{id} | 凭证详情（含分录） | - |
| PUT | /api/vouchers/{id} | 更新凭证（含分录） | draft |
| DELETE | /api/vouchers/{id} | 删除凭证 | draft |
| POST | /api/vouchers/{id}/audit | 审核（需传入 auditor 参数） | draft |
| POST | /api/vouchers/{id}/unaudit | 反审核（清空 auditor） | audited |
| POST | /api/vouchers/{id}/post | 记账（需传入 poster 参数） | audited |

### 4.2 辅助 API

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/accounts/leaf | 获取末级科目列表（用于分录选择） |
| GET | /api/vouchers/next-number?date=YYYY-MM | 获取指定月份的下一个凭证号 |

### 4.3 科目导入安全联动

修改现有 `POST /api/accounts/import` API：
- 执行前检查 `voucher_entries` 表是否有记录
- 若有记录，返回 400 错误：`"当前系统已存在凭证数据，为保证财务数据一致性，严禁覆盖重建会计科目体系！"`

## 5. 业务规则

### 5.1 凭证号生成规则

- 按月重置，格式：`YYYY-MM-NNN`
- 每月从 001 开始递增
- 示例：2024-01-001, 2024-01-002, ..., 2024-02-001

### 5.2 分录校验规则

1. **末级科目限定**：只能选择没有子科目的科目（末级科目）
2. **借贷平衡**：保存时必须满足 `总借方 = 总贷方` 且金额不为 0
3. **金额互斥**：同一分录行，借方和贷方金额不能同时有值

### 5.3 摘要处理

- 新增分录行时，自动复制上一行的摘要内容
- 第一行摘要默认为空

## 6. 前端设计

### 6.1 凭证列表页

- 展示所有凭证，按日期倒序排列
- 状态标签：
  - draft：灰色标签"编制"
  - audited：蓝色标签"已审核"
  - posted：绿色标签"已记账"
- 操作按钮（根据状态动态显示）：
  - draft：显示"审核"、"编辑"、"删除"
  - audited：显示"记账"、"反审核"
  - posted：无操作按钮

### 6.2 凭证录入页

- 表头区域：日期选择器、附单据数输入、编制人输入
- 分录区域（动态表格）：
  - 支持增删行
  - 科目选择下拉框（仅显示末级科目）
  - 摘要输入框（新增行自动复制上一行）
  - 借方/贷方金额输入框（互斥逻辑）
- 底部汇总区：实时显示借方合计、贷方合计、差额提示
- 保存按钮：仅在借贷平衡时可用

### 6.3 凭证详情页

- 表头区域显示：编制人、审核人（已审核状态）、记账人（已记账状态）
- posted 状态：所有输入框置灰，无编辑按钮
- audited 状态：只读展示，提供"反审核"、"记账"按钮（记账时需输入记账人）
- draft 状态：可编辑，提供"审核"按钮（审核时需输入审核人）

## 7. 技术实现要点

### 7.1 数据库事务

- 创建/更新凭证时，使用事务同时处理 vouchers 和 voucher_entries 表
- 状态切换操作使用事务，确保状态一致性

### 7.2 外键约束

- voucher_entries.account_id 必须关联 accounts.id
- 删除科目时检查是否被凭证引用，禁止删除

### 7.3 并发处理

- 凭证号生成使用数据库锁，防止并发冲突
- 状态切换使用乐观锁或数据库事务

## 8. 文件结构

```
account_system/
├── database.py          # 新增 VoucherRepository 类
├── schemas.py           # 新增凭证相关 Pydantic 模型
├── app.py               # 新增凭证相关 API
├── static/
│   └── index.html       # 新增凭证管理前端页面
└── accounting.db        # 新增 vouchers、voucher_entries 表
```

## 9. 实现顺序

1. 更新 database.py：新增表结构、VoucherRepository 类
2. 更新 schemas.py：新增凭证相关数据模型
3. 更新 app.py：新增凭证 API、修改科目导入 API
4. 更新 index.html：新增凭证管理前端模块
5. 集成测试：验证完整流程