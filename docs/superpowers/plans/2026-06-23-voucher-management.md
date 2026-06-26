# 会计凭证管理模块实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现会计凭证管理模块，包括凭证录入、审核、记账流程，并与科目模块建立安全联动机制。

**Architecture:** 基于 FastAPI + SQLite + Vue 3 的单页应用架构。凭证数据通过 vouchers 和 voucher_entries 两张表存储，状态机控制凭证流转，科目导入时检查凭证数据防止覆盖。

**Tech Stack:** FastAPI, SQLite, Pydantic, Vue 3 (CDN), Tailwind CSS

## Global Constraints

- Python 环境：vibe_code (Python 3.12.8)
- 数据库：SQLite (accounting.db)
- 前端：Vue 3 CDN + Tailwind CSS
- 凭证号格式：YYYY-MM-NNN（按月重置）
- 凭证字：固定"记"
- 状态流转：draft → audited → posted（posted 为终端状态）
- 借贷平衡：总借方 = 总贷方 且不为 0
- 科目限定：只能选择末级科目
- 金额互斥：同一行借方和贷方不能同时有值

---

## File Structure

```
account_system/
├── database.py          # 修改：新增 vouchers/voucher_entries 表、VoucherRepository
├── schemas.py           # 修改：新增凭证相关 Pydantic 模型
├── app.py               # 修改：新增凭证 API、修改科目导入 API
├── static/
│   └── index.html       # 修改：新增凭证管理前端模块
└── accounting.db        # 自动更新：新增两张表
```

---

### Task 1: 数据库表结构更新

**Files:**
- Modify: `account_system/database.py`

**Interfaces:**
- Produces: `init_db()` 函数新增 vouchers、voucher_entries 表创建逻辑

- [ ] **Step 1: 修改 init_db 函数，添加 vouchers 表**

在 `init_db()` 函数中添加 vouchers 表创建代码：

```python
cursor.execute("""
    CREATE TABLE IF NOT EXISTS vouchers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        voucher_date DATE NOT NULL,
        voucher_word TEXT NOT NULL DEFAULT '记',
        voucher_number TEXT NOT NULL,
        attachment_count INTEGER DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'draft',
        creator TEXT,
        auditor TEXT,
        poster TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
""")
```

- [ ] **Step 2: 添加 voucher_entries 表**

继续添加 voucher_entries 表：

```python
cursor.execute("""
    CREATE TABLE IF NOT EXISTS voucher_entries (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        voucher_id INTEGER NOT NULL,
        summary TEXT,
        account_id INTEGER NOT NULL,
        debit_amount DECIMAL(18,2) DEFAULT 0,
        credit_amount DECIMAL(18,2) DEFAULT 0,
        FOREIGN KEY (voucher_id) REFERENCES vouchers(id),
        FOREIGN KEY (account_id) REFERENCES accounts(id)
    )
""")
```

- [ ] **Step 3: 添加索引**

添加必要的索引：

```python
cursor.execute("CREATE INDEX IF NOT EXISTS idx_voucher_number ON vouchers(voucher_number)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_voucher_date ON vouchers(voucher_date)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_voucher_status ON vouchers(status)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_entry_voucher_id ON voucher_entries(voucher_id)")
cursor.execute("CREATE INDEX IF NOT EXISTS idx_entry_account_id ON voucher_entries(account_id)")
```

- [ ] **Step 4: 验证数据库初始化**

重启服务器，检查表是否创建成功：

```bash
sqlite3 account_system/accounting.db ".tables"
```

Expected: 显示 accounts, vouchers, voucher_entries

- [ ] **Step 5: Commit**

```bash
git add account_system/database.py
git commit -m "feat: add vouchers and voucher_entries tables"
```

---

### Task 2: VoucherRepository 类实现

**Files:**
- Modify: `account_system/database.py`

**Interfaces:**
- Consumes: vouchers、voucher_entries 表结构
- Produces: VoucherRepository 类，包含 CRUD 和状态切换方法

- [ ] **Step 1: 添加 VoucherRepository 类框架**

在 database.py 文件末尾添加：

```python
class VoucherRepository:
    """凭证数据访问层"""
    
    @staticmethod
    def get_all(status: str = None, date_from: str = None, date_to: str = None) -> List[Dict[str, Any]]:
        """获取凭证列表"""
        pass
    
    @staticmethod
    def get_by_id(voucher_id: int) -> Optional[Dict[str, Any]]:
        """获取凭证详情（含分录）"""
        pass
    
    @staticmethod
    def get_next_number(date: str) -> str:
        """获取指定月份的下一个凭证号"""
        pass
    
    @staticmethod
    def create(voucher: Dict[str, Any], entries: List[Dict[str, Any]]) -> int:
        """创建凭证（含分录），返回凭证ID"""
        pass
    
    @staticmethod
    def update(voucher_id: int, voucher: Dict[str, Any], entries: List[Dict[str, Any]]) -> bool:
        """更新凭证（仅 draft 状态）"""
        pass
    
    @staticmethod
    def delete(voucher_id: int) -> bool:
        """删除凭证（仅 draft 状态）"""
        pass
    
    @staticmethod
    def audit(voucher_id: int, auditor: str) -> bool:
        """审核凭证"""
        pass
    
    @staticmethod
    def unaudit(voucher_id: int) -> bool:
        """反审核凭证"""
        pass
    
    @staticmethod
    def post(voucher_id: int, poster: str) -> bool:
        """记账凭证"""
        pass
    
    @staticmethod
    def has_entries() -> bool:
        """检查是否存在凭证分录"""
        pass
```

- [ ] **Step 2: 实现 get_all 方法**

```python
@staticmethod
def get_all(status: str = None, date_from: str = None, date_to: str = None) -> List[Dict[str, Any]]:
    """获取凭证列表"""
    with get_db() as conn:
        cursor = conn.cursor()
        query = "SELECT * FROM vouchers WHERE 1=1"
        params = []
        
        if status:
            query += " AND status = ?"
            params.append(status)
        if date_from:
            query += " AND voucher_date >= ?"
            params.append(date_from)
        if date_to:
            query += " AND voucher_date <= ?"
            params.append(date_to)
        
        query += " ORDER BY voucher_date DESC, voucher_number DESC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
```

- [ ] **Step 3: 实现 get_by_id 方法**

```python
@staticmethod
def get_by_id(voucher_id: int) -> Optional[Dict[str, Any]]:
    """获取凭证详情（含分录）"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM vouchers WHERE id = ?", (voucher_id,))
        voucher = cursor.fetchone()
        if not voucher:
            return None
        
        result = dict(voucher)
        cursor.execute("""
            SELECT e.*, a.code as account_code, a.name as account_name
            FROM voucher_entries e
            LEFT JOIN accounts a ON e.account_id = a.id
            WHERE e.voucher_id = ?
            ORDER BY e.id
        """, (voucher_id,))
        entries = cursor.fetchall()
        result['entries'] = [dict(e) for e in entries]
        return result
```

- [ ] **Step 4: 实现 get_next_number 方法**

```python
@staticmethod
def get_next_number(date: str) -> str:
    """获取指定月份的下一个凭证号，格式 YYYY-MM-NNN"""
    with get_db() as conn:
        cursor = conn.cursor()
        # 解析日期获取年月
        year_month = date[:7]  # YYYY-MM
        cursor.execute("""
            SELECT voucher_number FROM vouchers
            WHERE voucher_number LIKE ?
            ORDER BY voucher_number DESC LIMIT 1
        """, (f"{year_month}-%",))
        row = cursor.fetchone()
        
        if row:
            last_num = int(row['voucher_number'].split('-')[-1])
            next_num = last_num + 1
        else:
            next_num = 1
        
        return f"{year_month}-{next_num:03d}"
```

- [ ] **Step 5: 实现 create 方法**

```python
@staticmethod
def create(voucher: Dict[str, Any], entries: List[Dict[str, Any]]) -> int:
    """创建凭证（含分录），返回凭证ID"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO vouchers (voucher_date, voucher_word, voucher_number, 
                                  attachment_count, status, creator)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (voucher['voucher_date'], voucher.get('voucher_word', '记'),
              voucher['voucher_number'], voucher.get('attachment_count', 0),
              'draft', voucher.get('creator')))
        
        voucher_id = cursor.lastrowid
        
        for entry in entries:
            cursor.execute("""
                INSERT INTO voucher_entries (voucher_id, summary, account_id, 
                                            debit_amount, credit_amount)
                VALUES (?, ?, ?, ?, ?)
            """, (voucher_id, entry.get('summary'), entry['account_id'],
                  entry.get('debit_amount', 0), entry.get('credit_amount', 0)))
        
        conn.commit()
        return voucher_id
```

- [ ] **Step 6: 实现 update 方法**

```python
@staticmethod
def update(voucher_id: int, voucher: Dict[str, Any], entries: List[Dict[str, Any]]) -> bool:
    """更新凭证（仅 draft 状态）"""
    with get_db() as conn:
        cursor = conn.cursor()
        # 检查状态
        cursor.execute("SELECT status FROM vouchers WHERE id = ?", (voucher_id,))
        row = cursor.fetchone()
        if not row or row['status'] != 'draft':
            return False
        
        # 更新凭证头
        cursor.execute("""
            UPDATE vouchers SET voucher_date = ?, attachment_count = ?, 
                                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (voucher['voucher_date'], voucher.get('attachment_count', 0), voucher_id))
        
        # 删除旧分录
        cursor.execute("DELETE FROM voucher_entries WHERE voucher_id = ?", (voucher_id,))
        
        # 插入新分录
        for entry in entries:
            cursor.execute("""
                INSERT INTO voucher_entries (voucher_id, summary, account_id, 
                                            debit_amount, credit_amount)
                VALUES (?, ?, ?, ?, ?)
            """, (voucher_id, entry.get('summary'), entry['account_id'],
                  entry.get('debit_amount', 0), entry.get('credit_amount', 0)))
        
        conn.commit()
        return True
```

- [ ] **Step 7: 实现 delete 方法**

```python
@staticmethod
def delete(voucher_id: int) -> bool:
    """删除凭证（仅 draft 状态）"""
    with get_db() as conn:
        cursor = conn.cursor()
        # 检查状态
        cursor.execute("SELECT status FROM vouchers WHERE id = ?", (voucher_id,))
        row = cursor.fetchone()
        if not row or row['status'] != 'draft':
            return False
        
        # 删除分录
        cursor.execute("DELETE FROM voucher_entries WHERE voucher_id = ?", (voucher_id,))
        # 删除凭证
        cursor.execute("DELETE FROM vouchers WHERE id = ?", (voucher_id,))
        conn.commit()
        return True
```

- [ ] **Step 8: 实现 audit 方法**

```python
@staticmethod
def audit(voucher_id: int, auditor: str) -> bool:
    """审核凭证（draft → audited）"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM vouchers WHERE id = ?", (voucher_id,))
        row = cursor.fetchone()
        if not row or row['status'] != 'draft':
            return False
        
        cursor.execute("""
            UPDATE vouchers SET status = 'audited', auditor = ?, 
                                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (auditor, voucher_id))
        conn.commit()
        return True
```

- [ ] **Step 9: 实现 unaudit 方法**

```python
@staticmethod
def unaudit(voucher_id: int) -> bool:
    """反审核凭证（audited → draft）"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM vouchers WHERE id = ?", (voucher_id,))
        row = cursor.fetchone()
        if not row or row['status'] != 'audited':
            return False
        
        cursor.execute("""
            UPDATE vouchers SET status = 'draft', auditor = NULL, 
                                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (voucher_id,))
        conn.commit()
        return True
```

- [ ] **Step 10: 实现 post 方法**

```python
@staticmethod
def post(voucher_id: int, poster: str) -> bool:
    """记账凭证（audited → posted）"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT status FROM vouchers WHERE id = ?", (voucher_id,))
        row = cursor.fetchone()
        if not row or row['status'] != 'audited':
            return False
        
        cursor.execute("""
            UPDATE vouchers SET status = 'posted', poster = ?, 
                                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (poster, voucher_id))
        conn.commit()
        return True
```

- [ ] **Step 11: 实现 has_entries 方法**

```python
@staticmethod
def has_entries() -> bool:
    """检查是否存在凭证分录"""
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM voucher_entries")
        count = cursor.fetchone()[0]
        return count > 0
```

- [ ] **Step 12: Commit**

```bash
git add account_system/database.py
git commit -m "feat: implement VoucherRepository class"
```

---

### Task 3: Pydantic 数据模型

**Files:**
- Modify: `account_system/schemas.py`

**Interfaces:**
- Produces: VoucherCreate, VoucherUpdate, VoucherResponse, VoucherEntry, StatusChangeRequest

- [ ] **Step 1: 添加凭证相关数据模型**

在 schemas.py 文件末尾添加：

```python
from typing import List, Optional
from datetime import date

# 凭证分录模型
class VoucherEntryBase(BaseModel):
    summary: Optional[str] = None
    account_id: int
    debit_amount: float = 0
    credit_amount: float = 0

class VoucherEntryCreate(VoucherEntryBase):
    pass

class VoucherEntryResponse(VoucherEntryBase):
    id: int
    voucher_id: int
    account_code: Optional[str] = None
    account_name: Optional[str] = None

# 凭证模型
class VoucherBase(BaseModel):
    voucher_date: str
    attachment_count: int = 0
    creator: Optional[str] = None

class VoucherCreate(VoucherBase):
    entries: List[VoucherEntryCreate]

class VoucherUpdate(VoucherBase):
    entries: List[VoucherEntryCreate]

class VoucherResponse(BaseModel):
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
    person: str  # 审核人或记账人

# 凭证号响应
class NextNumberResponse(BaseModel):
    voucher_number: str
```

- [ ] **Step 2: Commit**

```bash
git add account_system/schemas.py
git commit -m "feat: add voucher Pydantic models"
```

---

### Task 4: 凭证 API 实现

**Files:**
- Modify: `account_system/app.py`

**Interfaces:**
- Consumes: VoucherRepository, VoucherCreate, VoucherUpdate, VoucherResponse
- Produces: 凭证 CRUD 和状态切换 API

- [ ] **Step 1: 导入新模块**

在 app.py 顶部添加导入：

```python
from database import init_db, AccountRepository, VoucherRepository
from schemas import (
    AccountCreate, AccountUpdate, AccountResponse,
    CodeValidationResponse, ImportRequest, ImportResponse, ErrorResponse,
    VoucherCreate, VoucherUpdate, VoucherResponse, VoucherEntryResponse,
    StatusChangeRequest, NextNumberResponse
)
```

- [ ] **Step 2: 添加获取末级科目 API**

```python
@app.get("/api/accounts/leaf", response_model=List[AccountResponse])
def get_leaf_accounts():
    """获取末级科目列表（没有子科目的科目）"""
    all_accounts = AccountRepository.get_all()
    # 找出所有父级编码
    parent_codes = set(a['parent_code'] for a in all_accounts if a['parent_code'])
    # 过滤出末级科目（编码不在 parent_codes 中）
    leaf_accounts = [a for a in all_accounts if a['code'] not in parent_codes]
    return leaf_accounts
```

- [ ] **Step 3: 添加获取下一个凭证号 API**

```python
@app.get("/api/vouchers/next-number", response_model=NextNumberResponse)
def get_next_voucher_number(date: str):
    """获取指定日期的下一个凭证号"""
    next_num = VoucherRepository.get_next_number(date)
    return NextNumberResponse(voucher_number=next_num)
```

- [ ] **Step 4: 添加凭证列表 API**

```python
@app.get("/api/vouchers", response_model=List[VoucherResponse])
def get_vouchers(status: str = None, date_from: str = None, date_to: str = None):
    """获取凭证列表"""
    vouchers = VoucherRepository.get_all(status, date_from, date_to)
    # 为每个凭证加载分录
    result = []
    for v in vouchers:
        full_voucher = VoucherRepository.get_by_id(v['id'])
        if full_voucher:
            result.append(full_voucher)
    return result
```

- [ ] **Step 5: 添加凭证详情 API**

```python
@app.get("/api/vouchers/{voucher_id}", response_model=VoucherResponse, 
         responses={404: {"model": ErrorResponse}})
def get_voucher(voucher_id: int):
    """获取凭证详情"""
    voucher = VoucherRepository.get_by_id(voucher_id)
    if not voucher:
        raise HTTPException(status_code=404, detail="凭证不存在")
    return voucher
```

- [ ] **Step 6: 添加创建凭证 API**

```python
@app.post("/api/vouchers", response_model=VoucherResponse, 
          responses={400: {"model": ErrorResponse}})
def create_voucher(voucher: VoucherCreate):
    """创建凭证"""
    # 校验借贷平衡
    total_debit = sum(e.debit_amount for e in voucher.entries)
    total_credit = sum(e.credit_amount for e in voucher.entries)
    
    if total_debit != total_credit:
        raise HTTPException(status_code=400, detail="借贷不平衡，请检查金额")
    if total_debit == 0 and total_credit == 0:
        raise HTTPException(status_code=400, detail="金额不能全为0")
    
    # 校验科目是否存在且为末级
    leaf_accounts = AccountRepository.get_all()
    parent_codes = set(a['parent_code'] for a in leaf_accounts if a['parent_code'])
    leaf_codes = set(a['code'] for a in leaf_accounts if a['code'] not in parent_codes)
    
    for entry in voucher.entries:
        account = AccountRepository.get_by_id(entry.account_id)
        if not account:
            raise HTTPException(status_code=400, detail=f"科目ID {entry.account_id} 不存在")
        if account['code'] not in leaf_codes:
            raise HTTPException(status_code=400, detail=f"科目 {account['name']} 不是末级科目")
    
    # 获取下一个凭证号
    next_number = VoucherRepository.get_next_number(voucher.voucher_date)
    
    # 创建凭证
    voucher_data = voucher.model_dump()
    voucher_data['voucher_number'] = next_number
    entries_data = [e.model_dump() for e in voucher.entries]
    
    voucher_id = VoucherRepository.create(voucher_data, entries_data)
    return VoucherRepository.get_by_id(voucher_id)
```

- [ ] **Step 7: 添加更新凭证 API**

```python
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
    leaf_accounts = AccountRepository.get_all()
    parent_codes = set(a['parent_code'] for a in leaf_accounts if a['parent_code'])
    leaf_codes = set(a['code'] for a in leaf_accounts if a['code'] not in parent_codes)
    
    for entry in voucher.entries:
        account = AccountRepository.get_by_id(entry.account_id)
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
```

- [ ] **Step 8: 添加删除凭证 API**

```python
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
```

- [ ] **Step 9: 添加审核 API**

```python
@app.post("/api/vouchers/{voucher_id}/audit",
          responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
def audit_voucher(voucher_id: int, request: StatusChangeRequest):
    """审核凭证"""
    existing = VoucherRepository.get_by_id(voucher_id)
    if not existing:
        raise HTTPException(status_code=404, detail="凭证不存在")
    if existing['status'] != 'draft':
        raise HTTPException(status_code=400, detail="只有编制状态的凭证可以审核")
    
    success = VoucherRepository.audit(voucher_id, request.person)
    if not success:
        raise HTTPException(status_code=400, detail="审核失败")
    
    return {"message": "审核成功"}
```

- [ ] **Step 10: 添加反审核 API**

```python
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
```

- [ ] **Step 11: 添加记账 API**

```python
@app.post("/api/vouchers/{voucher_id}/post",
          responses={400: {"model": ErrorResponse}, 404: {"model": ErrorResponse}})
def post_voucher(voucher_id: int, request: StatusChangeRequest):
    """记账凭证"""
    existing = VoucherRepository.get_by_id(voucher_id)
    if not existing:
        raise HTTPException(status_code=404, detail="凭证不存在")
    if existing['status'] != 'audited':
        raise HTTPException(status_code=400, detail="只有已审核状态的凭证可以记账")
    
    success = VoucherRepository.post(voucher_id, request.person)
    if not success:
        raise HTTPException(status_code=400, detail="记账失败")
    
    return {"message": "记账成功"}
```

- [ ] **Step 12: 修改科目导入 API**

修改现有的 `import_accounts` 函数：

```python
@app.post("/api/accounts/import", response_model=ImportResponse, 
          responses={400: {"model": ErrorResponse}})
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
    
    return ImportResponse(
        success=True,
        message=f"成功导入 {data['standard']} 准则科目",
        count=count
    )
```

- [ ] **Step 13: Commit**

```bash
git add account_system/app.py
git commit -m "feat: implement voucher APIs and import protection"
```

---

### Task 5: 前端凭证管理模块

**Files:**
- Modify: `account_system/static/index.html`

**Interfaces:**
- Consumes: 凭证 API
- Produces: 凭证列表、录入、详情前端界面

- [ ] **Step 1: 添加凭证管理导航项**

在现有导航栏中添加凭证管理按钮（已存在，需确认激活状态切换）。

- [ ] **Step 2: 添加凭证列表区域**

在 `v-if="currentModule === 'vouchers'"` 区域添加：

```html
<!-- 凭证管理模块 -->
<div v-if="currentModule === 'vouchers'">
    <!-- 工具栏 -->
    <div class="mb-6 flex space-x-4">
        <button @click="openVoucherCreateModal" 
                class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium">
            新建凭证
        </button>
        <select v-model="voucherFilter.status" @change="loadVouchers"
                class="border rounded px-3 py-2">
            <option value="">全部状态</option>
            <option value="draft">编制</option>
            <option value="audited">已审核</option>
            <option value="posted">已记账</option>
        </select>
    </div>
    
    <!-- 凭证列表 -->
    <div class="bg-white rounded-lg shadow">
        <table class="w-full">
            <thead class="bg-gray-50">
                <tr>
                    <th class="px-4 py-3 text-left">凭证号</th>
                    <th class="px-4 py-3 text-left">日期</th>
                    <th class="px-4 py-3 text-left">摘要</th>
                    <th class="px-4 py-3 text-right">借方</th>
                    <th class="px-4 py-3 text-right">贷方</th>
                    <th class="px-4 py-3 text-left">状态</th>
                    <th class="px-4 py-3 text-left">操作</th>
                </tr>
            </thead>
            <tbody>
                <tr v-for="v in vouchers" :key="v.id" class="border-t hover:bg-gray-50">
                    <td class="px-4 py-3">{{ v.voucher_number }}</td>
                    <td class="px-4 py-3">{{ v.voucher_date }}</td>
                    <td class="px-4 py-3">{{ v.entries[0]?.summary || '-' }}</td>
                    <td class="px-4 py-3 text-right">
                        {{ v.entries.reduce((sum, e) => sum + e.debit_amount, 0).toFixed(2) }}
                    </td>
                    <td class="px-4 py-3 text-right">
                        {{ v.entries.reduce((sum, e) => sum + e.credit_amount, 0).toFixed(2) }}
                    </td>
                    <td class="px-4 py-3">
                        <span :class="{
                            'bg-gray-200 text-gray-700': v.status === 'draft',
                            'bg-blue-100 text-blue-700': v.status === 'audited',
                            'bg-green-100 text-green-700': v.status === 'posted'
                        }" class="px-2 py-1 rounded text-sm">
                            {{ v.status === 'draft' ? '编制' : v.status === 'audited' ? '已审核' : '已记账' }}
                        </span>
                    </td>
                    <td class="px-4 py-3">
                        <button v-if="v.status === 'draft'" @click="editVoucher(v)"
                                class="text-blue-600 hover:text-blue-800 mr-2">编辑</button>
                        <button v-if="v.status === 'draft'" @click="auditVoucher(v)"
                                class="text-green-600 hover:text-green-800 mr-2">审核</button>
                        <button v-if="v.status === 'draft'" @click="deleteVoucher(v.id)"
                                class="text-red-600 hover:text-red-800 mr-2">删除</button>
                        <button v-if="v.status === 'audited'" @click="postVoucher(v)"
                                class="text-green-600 hover:text-green-800 mr-2">记账</button>
                        <button v-if="v.status === 'audited'" @click="unauditVoucher(v)"
                                class="text-orange-600 hover:text-orange-800">反审核</button>
                    </td>
                </tr>
            </tbody>
        </table>
    </div>
</div>
```

- [ ] **Step 3: 添加凭证录入/编辑模态框**

```html
<!-- 凭证模态框 -->
<div v-if="showVoucherModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
    <div class="bg-white rounded-lg shadow-xl w-full max-w-4xl mx-4">
        <div class="p-6">
            <h2 class="text-xl font-bold mb-4">{{ editingVoucher ? '编辑凭证' : '新建凭证' }}</h2>
            
            <!-- 表头 -->
            <div class="grid grid-cols-3 gap-4 mb-4">
                <div>
                    <label class="block text-sm mb-1">日期</label>
                    <input type="date" v-model="voucherForm.voucher_date" 
                           class="w-full border rounded px-3 py-2">
                </div>
                <div>
                    <label class="block text-sm mb-1">附单据数</label>
                    <input type="number" v-model="voucherForm.attachment_count" 
                           class="w-full border rounded px-3 py-2" min="0">
                </div>
                <div>
                    <label class="block text-sm mb-1">编制人</label>
                    <input type="text" v-model="voucherForm.creator" 
                           class="w-full border rounded px-3 py-2">
                </div>
            </div>
            
            <!-- 分录表格 -->
            <table class="w-full border mb-4">
                <thead class="bg-gray-50">
                    <tr>
                        <th class="px-3 py-2 text-left border">摘要</th>
                        <th class="px-3 py-2 text-left border">科目</th>
                        <th class="px-3 py-2 text-right border">借方金额</th>
                        <th class="px-3 py-2 text-right border">贷方金额</th>
                        <th class="px-3 py-2 border">操作</th>
                    </tr>
                </thead>
                <tbody>
                    <tr v-for="(entry, idx) in voucherForm.entries" :key="idx">
                        <td class="px-3 py-2 border">
                            <input type="text" v-model="entry.summary" 
                                   class="w-full border rounded px-2 py-1">
                        </td>
                        <td class="px-3 py-2 border">
                            <select v-model="entry.account_id" 
                                    class="w-full border rounded px-2 py-1">
                                <option v-for="acc in leafAccounts" :key="acc.id" :value="acc.id">
                                    {{ acc.code }} {{ acc.name }}
                                </option>
                            </select>
                        </td>
                        <td class="px-3 py-2 border">
                            <input type="number" v-model="entry.debit_amount" 
                                   @input="entry.credit_amount = 0"
                                   class="w-full border rounded px-2 py-1 text-right" 
                                   min="0" step="0.01">
                        </td>
                        <td class="px-3 py-2 border">
                            <input type="number" v-model="entry.credit_amount" 
                                   @input="entry.debit_amount = 0"
                                   class="w-full border rounded px-2 py-1 text-right" 
                                   min="0" step="0.01">
                        </td>
                        <td class="px-3 py-2 border text-center">
                            <button @click="removeEntry(idx)" 
                                    class="text-red-600 hover:text-red-800">删除</button>
                        </td>
                    </tr>
                </tbody>
                <tfoot class="bg-gray-100">
                    <tr>
                        <td colspan="2" class="px-3 py-2 border font-bold">合计</td>
                        <td class="px-3 py-2 border text-right font-bold">
                            {{ totalDebit.toFixed(2) }}
                        </td>
                        <td class="px-3 py-2 border text-right font-bold">
                            {{ totalCredit.toFixed(2) }}
                        </td>
                        <td class="px-3 py-2 border"></td>
                    </tr>
                </tfoot>
            </table>
            
            <!-- 差额提示 -->
            <div v-if="balanceDiff !== 0" class="mb-4 text-red-600">
                借贷差额: {{ balanceDiff.toFixed(2) }}（需平衡）
            </div>
            
            <!-- 操作按钮 -->
            <div class="flex justify-between">
                <button @click="addEntry" 
                        class="bg-gray-200 hover:bg-gray-300 px-4 py-2 rounded">
                    添加分录
                </button>
                <div class="space-x-2">
                    <button @click="closeVoucherModal" 
                            class="bg-gray-200 hover:bg-gray-300 px-4 py-2 rounded">
                        取消
                    </button>
                    <button @click="saveVoucher" 
                            :disabled="balanceDiff !== 0"
                            :class="balanceDiff !== 0 ? 'bg-gray-400' : 'bg-blue-600 hover:bg-blue-700'"
                            class="text-white px-4 py-2 rounded">
                        保存
                    </button>
                </div>
            </div>
        </div>
    </div>
</div>
```

- [ ] **Step 4: 添加状态切换模态框**

```html
<!-- 审核/记账模态框 -->
<div v-if="showStatusModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
    <div class="bg-white rounded-lg shadow-xl w-full max-w-md mx-4 p-6">
        <h2 class="text-xl font-bold mb-4">{{ statusModalTitle }}</h2>
        <div class="mb-4">
            <label class="block text-sm mb-1">{{ statusModalLabel }}</label>
            <input type="text" v-model="statusForm.person" 
                   class="w-full border rounded px-3 py-2">
        </div>
        <div class="flex justify-end space-x-2">
            <button @click="showStatusModal = false" 
                    class="bg-gray-200 hover:bg-gray-300 px-4 py-2 rounded">
                取消
            </button>
            <button @click="confirmStatusChange" 
                    class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded">
                确认
            </button>
        </div>
    </div>
</div>
```

- [ ] **Step 5: 添加 Vue 数据和方法**

在 Vue setup 函数中添加：

```javascript
// 凭证相关数据
const vouchers = ref([]);
const leafAccounts = ref([]);
const voucherFilter = ref({ status: '' });

// 凭证模态框
const showVoucherModal = ref(false);
const editingVoucher = ref(null);
const voucherForm = ref({
    voucher_date: '',
    attachment_count: 0,
    creator: '',
    entries: [{ summary: '', account_id: null, debit_amount: 0, credit_amount: 0 }]
});

// 状态切换模态框
const showStatusModal = ref(false);
const statusModalTitle = ref('');
const statusModalLabel = ref('');
const statusModalAction = ref('');
const statusForm = ref({ voucher_id: null, person: '' });

// 计算属性
const totalDebit = computed(() => 
    voucherForm.value.entries.reduce((sum, e) => sum + (parseFloat(e.debit_amount) || 0), 0)
);
const totalCredit = computed(() => 
    voucherForm.value.entries.reduce((sum, e) => sum + (parseFloat(e.credit_amount) || 0), 0)
);
const balanceDiff = computed(() => totalDebit.value - totalCredit.value);

// 加载凭证列表
const loadVouchers = async () => {
    const params = new URLSearchParams();
    if (voucherFilter.value.status) {
        params.append('status', voucherFilter.value.status);
    }
    const response = await fetch(`/api/vouchers?${params}`);
    vouchers.value = await response.json();
};

// 加载末级科目
const loadLeafAccounts = async () => {
    const response = await fetch('/api/accounts/leaf');
    leafAccounts.value = await response.json();
};

// 打开新建凭证模态框
const openVoucherCreateModal = async () => {
    editingVoucher.value = null;
    const today = new Date().toISOString().split('T')[0];
    voucherForm.value = {
        voucher_date: today,
        attachment_count: 0,
        creator: '',
        entries: [{ summary: '', account_id: null, debit_amount: 0, credit_amount: 0 }]
    };
    await loadLeafAccounts();
    showVoucherModal.value = true;
};

// 编辑凭证
const editVoucher = async (voucher) => {
    editingVoucher.value = voucher;
    voucherForm.value = {
        voucher_date: voucher.voucher_date,
        attachment_count: voucher.attachment_count,
        creator: voucher.creator,
        entries: voucher.entries.map(e => ({
            summary: e.summary,
            account_id: e.account_id,
            debit_amount: e.debit_amount,
            credit_amount: e.credit_amount
        }))
    };
    await loadLeafAccounts();
    showVoucherModal.value = true;
};

// 添加分录
const addEntry = () => {
    const lastEntry = voucherForm.value.entries[voucherForm.value.entries.length - 1];
    voucherForm.value.entries.push({
        summary: lastEntry.summary || '',
        account_id: null,
        debit_amount: 0,
        credit_amount: 0
    });
};

// 删除分录
const removeEntry = (idx) => {
    if (voucherForm.value.entries.length > 1) {
        voucherForm.value.entries.splice(idx, 1);
    }
};

// 保存凭证
const saveVoucher = async () => {
    if (balanceDiff.value !== 0) return;
    
    try {
        let response;
        if (editingVoucher.value) {
            response = await fetch(`/api/vouchers/${editingVoucher.value.id}`, {
                method: 'PUT',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(voucherForm.value)
            });
        } else {
            response = await fetch('/api/vouchers', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(voucherForm.value)
            });
        }
        
        if (!response.ok) {
            const error = await response.json();
            alert(error.detail);
            return;
        }
        
        showVoucherModal.value = false;
        loadVouchers();
    } catch (error) {
        alert('保存失败');
    }
};

// 删除凭证
const deleteVoucher = async (voucherId) => {
    if (!confirm('确定删除此凭证？')) return;
    
    try {
        const response = await fetch(`/api/vouchers/${voucherId}`, { method: 'DELETE' });
        if (!response.ok) {
            const error = await response.json();
            alert(error.detail);
            return;
        }
        loadVouchers();
    } catch (error) {
        alert('删除失败');
    }
};

// 审核凭证
const auditVoucher = (voucher) => {
    statusModalTitle.value = '审核凭证';
    statusModalLabel.value = '审核人';
    statusModalAction.value = 'audit';
    statusForm.value = { voucher_id: voucher.id, person: '' };
    showStatusModal.value = true;
};

// 反审核凭证
const unauditVoucher = async (voucher) => {
    if (!confirm('确定反审核此凭证？')) return;
    
    try {
        const response = await fetch(`/api/vouchers/${voucher.id}/unaudit`, { method: 'POST' });
        if (!response.ok) {
            const error = await response.json();
            alert(error.detail);
            return;
        }
        loadVouchers();
    } catch (error) {
        alert('反审核失败');
    }
};

// 记账凭证
const postVoucher = (voucher) => {
    statusModalTitle.value = '记账凭证';
    statusModalLabel.value = '记账人';
    statusModalAction.value = 'post';
    statusForm.value = { voucher_id: voucher.id, person: '' };
    showStatusModal.value = true;
};

// 确认状态切换
const confirmStatusChange = async () => {
    if (!statusForm.value.person) {
        alert('请填写' + statusModalLabel.value);
        return;
    }
    
    try {
        const response = await fetch(
            `/api/vouchers/${statusForm.value.voucher_id}/${statusModalAction.value}`,
            {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ person: statusForm.value.person })
            }
        );
        
        if (!response.ok) {
            const error = await response.json();
            alert(error.detail);
            return;
        }
        
        showStatusModal.value = false;
        loadVouchers();
    } catch (error) {
        alert('操作失败');
    }
};

// 关闭凭证模态框
const closeVoucherModal = () => {
    showVoucherModal.value = false;
};

// 初始化加载
onMounted(() => {
    loadVouchers();
});
```

- [ ] **Step 6: 更新 return 语句**

```javascript
return {
    currentModule,
    // 科目相关
    accounts, loading, treeData, ...
    // 凭证相关
    vouchers, leafAccounts, voucherFilter,
    showVoucherModal, editingVoucher, voucherForm,
    showStatusModal, statusModalTitle, statusModalLabel, statusForm,
    totalDebit, totalCredit, balanceDiff,
    loadVouchers, loadLeafAccounts,
    openVoucherCreateModal, editVoucher,
    addEntry, removeEntry, saveVoucher, deleteVoucher,
    auditVoucher, unauditVoucher, postVoucher,
    confirmStatusChange, closeVoucherModal
};
```

- [ ] **Step 7: Commit**

```bash
git add account_system/static/index.html
git commit -m "feat: implement voucher management frontend"
```

---

### Task 6: 集成测试

**Files:**
- None (manual testing)

- [ ] **Step 1: 启动服务器**

```bash
source /Users/find/miniforge3/etc/profile.d/conda.sh
conda activate vibe_code
cd account_system
uvicorn app:app --reload --port 8000
```

- [ ] **Step 2: 测试科目导入保护**

1. 导入企业会计准则科目
2. 创建一张凭证
3. 再次尝试导入科目，验证是否被拒绝

Expected: 返回错误 "当前系统已存在凭证数据，为保证财务数据一致性，严禁覆盖重建会计科目体系！"

- [ ] **Step 3: 测试凭证完整流程**

1. 创建凭证（借贷不平衡时无法保存）
2. 保存凭证
3. 审核凭证（填写审核人）
4. 反审核凭证
5. 再次审核凭证
6. 记账凭证（填写记账人）
7. 验证已记账凭证无法修改/删除

- [ ] **Step 4: 测试末级科目限制**

创建凭证时，验证科目下拉框只显示末级科目。

- [ ] **Step 5: 测试凭证号自动生成**

创建多张凭证，验证凭证号按月递增（YYYY-MM-NNN 格式）。

---

## Self-Review Checklist

1. **Spec coverage**: 所有设计文档要求都已覆盖
   - 数据库表结构 ✓
   - VoucherRepository 类 ✓
   - Pydantic 模型 ✓
   - 凭证 API ✓
   - 科目导入保护 ✓
   - 前端界面 ✓

2. **Placeholder scan**: 无 TBD/TODO

3. **Type consistency**: 类型和方法签名一致