# 会计科目管理模块实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个完整的会计科目管理模块，支持树形展示、智能编码推演、准则科目一键导入。

**Architecture:** FastAPI 后端提供 RESTful API，SQLite 存储数据，单页面 HTML + Vue 3 前端实现树形交互。

**Tech Stack:** FastAPI, SQLite, Python sqlite3, Pydantic, Vue 3 (CDN), Tailwind CSS

## Global Constraints

- 编码规则：一级4位、二级6位、三级8位数字
- 三种准则大类差异必须严格区分
- 删除科目时必须检查子科目
- 前端树形默认展开至二级科目
- 新建科目时上级科目和级别字段必须锁定只读

---

## File Structure

```
account_system/
├── app.py                 # FastAPI 主应用，所有 API 端点
├── database.py            # 数据库连接、表创建、基础操作
├── schemas.py             # Pydantic 请求/响应模型
├── data/
│   ├── enterprise.json    # 企业会计准则科目数据
│   ├── small_enterprise.json  # 小企业会计准则科目数据
│   └── nonprofit.json      # 民间非营利组织会计准则科目数据
├── static/
│   └── index.html         # 单页面前端（Vue 3 + Tailwind）
└── requirements.txt       # Python 依赖
```

---

### Task 1: 项目初始化与依赖配置

**Files:**
- Create: `requirements.txt`
- Create: `account_system/` 目录结构

**Interfaces:**
- Produces: 项目基础结构，供后续任务使用

- [ ] **Step 1: 创建项目目录结构**

```bash
mkdir -p account_system/data account_system/static
```

- [ ] **Step 2: 创建 requirements.txt**

```txt
fastapi==0.109.0
uvicorn==0.27.0
pydantic==2.5.3
```

- [ ] **Step 3: 验证目录结构**

Run: `ls -la account_system/`
Expected: 显示 `app.py`, `database.py`, `schemas.py`, `data/`, `static/` 目录

---

### Task 2: 数据库模块

**Files:**
- Create: `account_system/database.py`

**Interfaces:**
- Produces: `init_db()`, `get_db()`, `AccountRepository` 类

- [ ] **Step 1: 编写数据库初始化代码**

```python
"""
数据库模块 - SQLite 连接与操作
"""
import sqlite3
from contextlib import contextmanager
from typing import Optional, List, Dict, Any

DB_PATH = "account_system/accounting.db"


def init_db():
    """初始化数据库，创建 accounts 表"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            level INTEGER NOT NULL,
            parent_code TEXT,
            direction TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # 创建索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_code ON accounts(code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_parent_code ON accounts(parent_code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON accounts(category)")
    conn.commit()
    conn.close()


@contextmanager
def get_db():
    """获取数据库连接的上下文管理器"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()


class AccountRepository:
    """科目数据访问层"""
    
    @staticmethod
    def get_all() -> List[Dict[str, Any]]:
        """获取所有科目"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM accounts ORDER BY code")
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    @staticmethod
    def get_by_id(account_id: int) -> Optional[Dict[str, Any]]:
        """根据ID获取科目"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM accounts WHERE id = ?", (account_id,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    @staticmethod
    def get_by_code(code: str) -> Optional[Dict[str, Any]]:
        """根据编码获取科目"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM accounts WHERE code = ?", (code,))
            row = cursor.fetchone()
            return dict(row) if row else None
    
    @staticmethod
    def get_children(parent_code: str) -> List[Dict[str, Any]]:
        """获取子科目列表"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM accounts WHERE parent_code = ?", (parent_code,))
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
    
    @staticmethod
    def create(account: Dict[str, Any]) -> int:
        """创建科目，返回ID"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO accounts (code, name, category, level, parent_code, direction)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (account['code'], account['name'], account['category'],
                 account['level'], account.get('parent_code'), account['direction'])
            )
            conn.commit()
            return cursor.lastrowid
    
    @staticmethod
    def update(account_id: int, account: Dict[str, Any]) -> bool:
        """更新科目"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """UPDATE accounts SET name = ?, category = ?, direction = ?
                   WHERE id = ?""",
                (account['name'], account['category'], account['direction'], account_id)
            )
            conn.commit()
            return cursor.rowcount > 0
    
    @staticmethod
    def delete(account_id: int) -> bool:
        """删除科目"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
            conn.commit()
            return cursor.rowcount > 0
    
    @staticmethod
    def delete_all() -> int:
        """清空所有科目，返回删除数量"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM accounts")
            count = cursor.fetchone()[0]
            cursor.execute("DELETE FROM accounts")
            conn.commit()
            return count
    
    @staticmethod
    def bulk_insert(accounts: List[Dict[str, Any]]) -> int:
        """批量插入科目"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.executemany(
                """INSERT INTO accounts (code, name, category, level, parent_code, direction)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                [(a['code'], a['name'], a['category'], a['level'], 
                  a.get('parent_code'), a['direction']) for a in accounts]
            )
            conn.commit()
            return cursor.rowcount
```

- [ ] **Step 2: 测试数据库初始化**

Run: `cd account_system && python -c "from database import init_db; init_db(); print('Database initialized')"`
Expected: 输出 "Database initialized"

- [ ] **Step 3: 验证数据库文件创建**

Run: `ls -la account_system/accounting.db`
Expected: 显示数据库文件

---

### Task 3: Pydantic 数据模型

**Files:**
- Create: `account_system/schemas.py`

**Interfaces:**
- Produces: `AccountCreate`, `AccountUpdate`, `AccountResponse`, `AccountTree`, `ImportRequest` 模型

- [ ] **Step 1: 编写 Pydantic 模型**

```python
"""
Pydantic 数据模型
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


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
```

- [ ] **Step 2: 验证模型导入**

Run: `cd account_system && python -c "from schemas import AccountCreate, AccountResponse; print('Schemas loaded')"`
Expected: 输出 "Schemas loaded"

---

### Task 4: 准则科目数据文件

**Files:**
- Create: `account_system/data/enterprise.json`
- Create: `account_system/data/small_enterprise.json`
- Create: `account_system/data/nonprofit.json`

**Interfaces:**
- Produces: 三种准则的科目数据，供导入 API 使用

- [ ] **Step 1: 创建企业会计准则数据**

```json
{
  "standard": "enterprise",
  "categories": ["资产", "负债", "共同", "所有者权益", "成本", "损益"],
  "accounts": [
    {"code": "1001", "name": "库存现金", "category": "资产", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "100101", "name": "人民币现金", "category": "资产", "level": 2, "parent_code": "1001", "direction": "借"},
    {"code": "100102", "name": "外币现金", "category": "资产", "level": 2, "parent_code": "1001", "direction": "借"},
    {"code": "1002", "name": "银行存款", "category": "资产", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "100201", "name": "人民币存款", "category": "资产", "level": 2, "parent_code": "1002", "direction": "借"},
    {"code": "100202", "name": "外币存款", "category": "资产", "level": 2, "parent_code": "1002", "direction": "借"},
    {"code": "1011", "name": "存放同业", "category": "资产", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "101101", "name": "存放同业款项", "category": "资产", "level": 2, "parent_code": "1011", "direction": "借"},
    {"code": "2001", "name": "短期借款", "category": "负债", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "200101", "name": "信用借款", "category": "负债", "level": 2, "parent_code": "2001", "direction": "贷"},
    {"code": "200102", "name": "抵押借款", "category": "负债", "level": 2, "parent_code": "2001", "direction": "贷"},
    {"code": "2002", "name": "交易性金融负债", "category": "负债", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "3001", "name": "清算资金往来", "category": "共同", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "300101", "name": "清算资金", "category": "共同", "level": 2, "parent_code": "3001", "direction": "借"},
    {"code": "4001", "name": "实收资本", "category": "所有者权益", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "400101", "name": "国家资本", "category": "所有者权益", "level": 2, "parent_code": "4001", "direction": "贷"},
    {"code": "400102", "name": "法人资本", "category": "所有者权益", "level": 2, "parent_code": "4001", "direction": "贷"},
    {"code": "5001", "name": "生产成本", "category": "成本", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "500101", "name": "直接材料", "category": "成本", "level": 2, "parent_code": "5001", "direction": "借"},
    {"code": "500102", "name": "直接人工", "category": "成本", "level": 2, "parent_code": "5001", "direction": "借"},
    {"code": "6001", "name": "主营业务收入", "category": "损益", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "600101", "name": "销售商品收入", "category": "损益", "level": 2, "parent_code": "6001", "direction": "贷"},
    {"code": "6401", "name": "主营业务成本", "category": "损益", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "640101", "name": "商品销售成本", "category": "损益", "level": 2, "parent_code": "6401", "direction": "借"}
  ]
}
```

- [ ] **Step 2: 创建小企业会计准则数据**

```json
{
  "standard": "small_enterprise",
  "categories": ["资产", "负债", "所有者权益", "成本", "损益"],
  "accounts": [
    {"code": "1001", "name": "库存现金", "category": "资产", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "100101", "name": "人民币现金", "category": "资产", "level": 2, "parent_code": "1001", "direction": "借"},
    {"code": "1002", "name": "银行存款", "category": "资产", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "100201", "name": "基本存款账户", "category": "资产", "level": 2, "parent_code": "1002", "direction": "借"},
    {"code": "1121", "name": "应收票据", "category": "资产", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "112101", "name": "商业承兑汇票", "category": "资产", "level": 2, "parent_code": "1121", "direction": "借"},
    {"code": "2001", "name": "短期借款", "category": "负债", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "200101", "name": "银行借款", "category": "负债", "level": 2, "parent_code": "2001", "direction": "贷"},
    {"code": "2201", "name": "应付账款", "category": "负债", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "220101", "name": "应付货款", "category": "负债", "level": 2, "parent_code": "2201", "direction": "贷"},
    {"code": "3001", "name": "实收资本", "category": "所有者权益", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "300101", "name": "个人资本", "category": "所有者权益", "level": 2, "parent_code": "3001", "direction": "贷"},
    {"code": "4001", "name": "生产成本", "category": "成本", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "400101", "name": "直接材料", "category": "成本", "level": 2, "parent_code": "4001", "direction": "借"},
    {"code": "5001", "name": "主营业务收入", "category": "损益", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "500101", "name": "商品销售收入", "category": "损益", "level": 2, "parent_code": "5001", "direction": "贷"}
  ]
}
```

- [ ] **Step 3: 创建民间非营利组织会计准则数据**

```json
{
  "standard": "nonprofit",
  "categories": ["资产", "负债", "净资产", "收入", "费用"],
  "accounts": [
    {"code": "1001", "name": "现金", "category": "资产", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "100101", "name": "人民币现金", "category": "资产", "level": 2, "parent_code": "1001", "direction": "借"},
    {"code": "1002", "name": "银行存款", "category": "资产", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "100201", "name": "基本户存款", "category": "资产", "level": 2, "parent_code": "1002", "direction": "借"},
    {"code": "1101", "name": "短期投资", "category": "资产", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "110101", "name": "债券投资", "category": "资产", "level": 2, "parent_code": "1101", "direction": "借"},
    {"code": "2101", "name": "短期借款", "category": "负债", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "210101", "name": "银行借款", "category": "负债", "level": 2, "parent_code": "2101", "direction": "贷"},
    {"code": "2201", "name": "应付账款", "category": "负债", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "220101", "name": "应付货款", "category": "负债", "level": 2, "parent_code": "2201", "direction": "贷"},
    {"code": "3101", "name": "非限定性净资产", "category": "净资产", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "310101", "name": "一般基金", "category": "净资产", "level": 2, "parent_code": "3101", "direction": "贷"},
    {"code": "3201", "name": "限定性净资产", "category": "净资产", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "320101", "name": "专项基金", "category": "净资产", "level": 2, "parent_code": "3201", "direction": "贷"},
    {"code": "4101", "name": "捐赠收入", "category": "收入", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "410101", "name": "现金捐赠", "category": "收入", "level": 2, "parent_code": "4101", "direction": "贷"},
    {"code": "4201", "name": "会费收入", "category": "收入", "level": 1, "parent_code": null, "direction": "贷"},
    {"code": "420101", "name": "个人会费", "category": "收入", "level": 2, "parent_code": "4201", "direction": "贷"},
    {"code": "5101", "name": "业务活动成本", "category": "费用", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "510101", "name": "项目成本", "category": "费用", "level": 2, "parent_code": "5101", "direction": "借"},
    {"code": "5201", "name": "管理费用", "category": "费用", "level": 1, "parent_code": null, "direction": "借"},
    {"code": "520101", "name": "人员费用", "category": "费用", "level": 2, "parent_code": "5201", "direction": "借"}
  ]
}
```

- [ ] **Step 4: 验证 JSON 文件格式**

Run: `cd account_system/data && python -c "import json; json.load(open('enterprise.json')); json.load(open('small_enterprise.json')); json.load(open('nonprofit.json')); print('All JSON files valid')"`
Expected: 输出 "All JSON files valid"

---

### Task 5: FastAPI 主应用

**Files:**
- Create: `account_system/app.py`

**Interfaces:**
- Consumes: `database.py`, `schemas.py`, `data/*.json`
- Produces: RESTful API 端点

- [ ] **Step 1: 编写 FastAPI 应用代码**

```python
"""
会计科目管理 API
"""
import json
import os
from pathlib import Path
from typing import List
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from database import init_db, AccountRepository
from schemas import (
    AccountCreate, AccountUpdate, AccountResponse,
    CodeValidationResponse, ImportRequest, ImportResponse, ErrorResponse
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


@app.post("/api/accounts/import", response_model=ImportResponse, responses={400: {"model": ErrorResponse}})
def import_accounts(request: ImportRequest):
    """导入准则科目"""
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


# 挂载静态文件目录
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
```

- [ ] **Step 2: 启动服务器测试**

Run: `cd account_system && python -c "from app import app; print('App loaded successfully')"`
Expected: 输出 "App loaded successfully"

---

### Task 6: 前端页面

**Files:**
- Create: `account_system/static/index.html`

**Interfaces:**
- Consumes: 所有 API 端点
- Produces: 完整的用户界面

- [ ] **Step 1: 编写前端 HTML 代码**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>会计核算系统</title>
    <script src="https://unpkg.com/vue@3/dist/vue.global.js"></script>
    <script src="https://cdn.tailwindcss.com"></script>
    <style>
        [v-cloak] { display: none; }
        .tree-node { transition: all 0.2s ease; }
        .tree-node:hover { background-color: #f3f4f6; }
        .fade-enter-active, .fade-leave-active { transition: opacity 0.2s ease; }
        .fade-enter-from, .fade-leave-to { opacity: 0; }
    </style>
</head>
<body class="bg-gray-100 min-h-screen">
    <div id="app" v-cloak>
        <!-- 头部 -->
        <header class="bg-gradient-to-r from-blue-600 to-blue-800 text-white shadow-lg">
            <div class="container mx-auto px-6 py-4">
                <h1 class="text-2xl font-bold">会计核算系统</h1>
            </div>
        </header>

        <!-- 导航栏 -->
        <nav class="bg-white shadow">
            <div class="container mx-auto px-6">
                <div class="flex space-x-8">
                    <button @click="currentModule = 'accounts'" 
                            :class="currentModule === 'accounts' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'"
                            class="py-4 px-1 border-b-2 font-medium text-sm">
                        会计科目管理
                    </button>
                    <button @click="currentModule = 'vouchers'" 
                            :class="currentModule === 'vouchers' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'"
                            class="py-4 px-1 border-b-2 font-medium text-sm">
                        会计凭证管理
                    </button>
                    <button @click="currentModule = 'reports'" 
                            :class="currentModule === 'reports' ? 'border-blue-500 text-blue-600' : 'border-transparent text-gray-500 hover:text-gray-700'"
                            class="py-4 px-1 border-b-2 font-medium text-sm">
                        会计报表
                    </button>
                </div>
            </div>
        </nav>

        <!-- 主内容区 -->
        <main class="container mx-auto px-6 py-8">
            <!-- 会计科目管理模块 -->
            <div v-if="currentModule === 'accounts'">
                <!-- 工具栏 -->
                <div class="mb-6 flex space-x-4">
                    <button @click="openCreateModal" 
                            class="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium flex items-center space-x-2">
                        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 4v16m8-8H4"></path>
                        </svg>
                        <span>新建科目</span>
                    </button>
                    <button @click="openImportModal" 
                            class="bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-lg font-medium flex items-center space-x-2">
                        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12"></path>
                        </svg>
                        <span>导入准则科目</span>
                    </button>
                </div>

                <!-- 树形科目列表 -->
                <div class="bg-white rounded-lg shadow">
                    <div v-if="loading" class="p-8 text-center text-gray-500">
                        加载中...
                    </div>
                    <div v-else-if="treeData.length === 0" class="p-8 text-center text-gray-500">
                        暂无科目数据，请点击"导入准则科目"或"新建科目"
                    </div>
                    <div v-else class="p-4">
                        <tree-node 
                            v-for="category in treeData" 
                            :key="category.name"
                            :node="category"
                            :level="0"
                            @edit="editAccount"
                            @delete="deleteAccount">
                        </tree-node>
                    </div>
                </div>
            </div>

            <!-- 其他模块占位 -->
            <div v-else class="bg-white rounded-lg shadow p-8 text-center text-gray-500">
                该模块正在开发中...
            </div>
        </main>

        <!-- 新建/编辑科目弹窗 -->
        <div v-if="showCreateModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div class="bg-white rounded-lg shadow-xl w-full max-w-md mx-4">
                <div class="px-6 py-4 border-b">
                    <h3 class="text-lg font-semibold">{{ editingAccount ? '编辑科目' : '新建科目' }}</h3>
                </div>
                <form @submit.prevent="submitForm" class="p-6 space-y-4">
                    <!-- 科目编号 -->
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">科目编号</label>
                        <input v-model="form.code" 
                               @blur="validateCode"
                               :disabled="!!editingAccount"
                               type="text" 
                               placeholder="如: 1001, 100101"
                               class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-100">
                        <p v-if="codeError" class="mt-1 text-sm text-red-600">{{ codeError }}</p>
                    </div>

                    <!-- 科目名称 -->
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">科目名称</label>
                        <input v-model="form.name" 
                               type="text" 
                               required
                               class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500">
                    </div>

                    <!-- 科目大类 -->
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">科目大类</label>
                        <select v-model="form.category" 
                                :disabled="codeInfo.level > 1"
                                class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500 disabled:bg-gray-100">
                            <option v-for="cat in categories" :key="cat" :value="cat">{{ cat }}</option>
                        </select>
                        <p v-if="codeInfo.level > 1" class="mt-1 text-sm text-gray-500">
                            二级及以下科目大类必须与上级一致
                        </p>
                    </div>

                    <!-- 科目级别（只读） -->
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">科目级别</label>
                        <input v-model="levelText" 
                               disabled
                               class="w-full px-3 py-2 border rounded-lg bg-gray-100 text-gray-600">
                    </div>

                    <!-- 上级科目（只读） -->
                    <div v-if="codeInfo.level > 1">
                        <label class="block text-sm font-medium text-gray-700 mb-1">上级科目</label>
                        <input :value="codeInfo.parent_code + ' - ' + codeInfo.parent_name" 
                               disabled
                               class="w-full px-3 py-2 border rounded-lg bg-gray-100 text-gray-600">
                    </div>

                    <!-- 余额方向 -->
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">余额方向</label>
                        <select v-model="form.direction" 
                                class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500">
                            <option value="借">借</option>
                            <option value="贷">贷</option>
                        </select>
                    </div>

                    <!-- 按钮 -->
                    <div class="flex justify-end space-x-3 pt-4">
                        <button type="button" 
                                @click="closeCreateModal"
                                class="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50">
                            取消
                        </button>
                        <button type="submit" 
                                :disabled="!isFormValid"
                                class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-400 disabled:cursor-not-allowed">
                            {{ editingAccount ? '保存' : '创建' }}
                        </button>
                    </div>
                </form>
            </div>
        </div>

        <!-- 导入准则科目弹窗 -->
        <div v-if="showImportModal" class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div class="bg-white rounded-lg shadow-xl w-full max-w-md mx-4">
                <div class="px-6 py-4 border-b">
                    <h3 class="text-lg font-semibold">导入准则科目</h3>
                </div>
                <div class="p-6 space-y-4">
                    <div>
                        <label class="block text-sm font-medium text-gray-700 mb-1">选择会计准则</label>
                        <select v-model="importStandard" 
                                class="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500">
                            <option value="enterprise">企业会计准则</option>
                            <option value="small_enterprise">小企业会计准则</option>
                            <option value="nonprofit">民间非营利组织会计准则</option>
                        </select>
                    </div>
                    <div class="bg-yellow-50 border border-yellow-200 rounded-lg p-4">
                        <div class="flex">
                            <svg class="w-5 h-5 text-yellow-600 mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"></path>
                            </svg>
                            <p class="text-sm text-yellow-700">此操作将清空当前所有科目并覆盖，是否继续？</p>
                        </div>
                    </div>
                    <div class="flex justify-end space-x-3">
                        <button @click="closeImportModal" 
                                class="px-4 py-2 border rounded-lg text-gray-700 hover:bg-gray-50">
                            取消
                        </button>
                        <button @click="confirmImport" 
                                class="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700">
                            确认导入
                        </button>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script>
        const { createApp, ref, computed, watch, onMounted } = Vue;

        // 树节点组件
        const TreeNode = {
            name: 'TreeNode',
            props: ['node', 'level'],
            emits: ['edit', 'delete'],
            template: `
                <div>
                    <div class="tree-node flex items-center py-2 px-2 rounded cursor-pointer"
                         :style="{ paddingLeft: (level * 24) + 'px' }">
                        <!-- 展开/折叠按钮 -->
                        <span v-if="node.children && node.children.length" 
                              @click="expanded = !expanded"
                              class="w-6 h-6 flex items-center justify-center text-gray-500 hover:text-gray-700">
                            <svg v-if="!expanded" class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 5l7 7-7 7"></path>
                            </svg>
                            <svg v-else class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 9l-7 7-7-7"></path>
                            </svg>
                        </span>
                        <span v-else class="w-6 h-6"></span>
                        
                        <!-- 图标 -->
                        <span class="mr-2" :class="node.isCategory ? 'text-blue-600' : 'text-gray-400'">
                            <svg v-if="node.isCategory" class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 7v10a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-6l-2-2H5a2 2 0 00-2 2z"></path>
                            </svg>
                            <svg v-else class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                            </svg>
                        </span>
                        
                        <!-- 名称 -->
                        <span class="flex-1" :class="node.isCategory ? 'font-semibold text-gray-800' : 'text-gray-700'">
                            {{ node.isCategory ? node.name : node.code + ' ' + node.name }}
                        </span>
                        
                        <!-- 操作按钮 -->
                        <div v-if="!node.isCategory" class="flex space-x-2 opacity-0 group-hover:opacity-100">
                            <button @click.stop="$emit('edit', node)" class="text-blue-600 hover:text-blue-800">
                                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path>
                                </svg>
                            </button>
                            <button @click.stop="$emit('delete', node)" class="text-red-600 hover:text-red-800">
                                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                                </svg>
                            </button>
                        </div>
                    </div>
                    
                    <!-- 子节点 -->
                    <div v-show="expanded" v-if="node.children">
                        <tree-node 
                            v-for="child in node.children" 
                            :key="child.code || child.name"
                            :node="child"
                            :level="level + 1"
                            @edit="$emit('edit', $event)"
                            @delete="$emit('delete', $event)">
                        </tree-node>
                    </div>
                </div>
            `,
            setup(props) {
                const expanded = ref(props.node.isCategory || props.node.level <= 2);
                return { expanded };
            }
        };

        createApp({
            components: { TreeNode },
            setup() {
                const currentModule = ref('accounts');
                const accounts = ref([]);
                const loading = ref(false);
                const showCreateModal = ref(false);
                const showImportModal = ref(false);
                const editingAccount = ref(null);
                const importStandard = ref('enterprise');
                
                const form = ref({
                    code: '',
                    name: '',
                    category: '',
                    direction: '借'
                });
                
                const codeInfo = ref({
                    level: 1,
                    parent_code: null,
                    parent_name: null
                });
                const codeError = ref('');

                // 所有科目大类
                const allCategories = ['资产', '负债', '共同', '所有者权益', '成本', '损益', '净资产', '收入', '费用'];
                
                const categories = computed(() => {
                    if (codeInfo.value.level > 1 && codeInfo.value.parent_code) {
                        // 根据父级科目的大类过滤
                        const parent = accounts.value.find(a => a.code === codeInfo.value.parent_code);
                        return parent ? [parent.category] : allCategories;
                    }
                    return allCategories;
                });

                const levelText = computed(() => {
                    const levels = ['', '一级科目', '二级科目', '三级科目'];
                    return levels[codeInfo.value.level] || '';
                });

                const isFormValid = computed(() => {
                    return form.value.code && 
                           form.value.name && 
                           form.value.category && 
                           form.value.direction &&
                           !codeError.value &&
                           (codeInfo.value.level === 1 || codeInfo.value.parent_code);
                });

                // 构建树形数据
                const treeData = computed(() => {
                    // 按大类分组
                    const categoryMap = {};
                    accounts.value.forEach(acc => {
                        if (!categoryMap[acc.category]) {
                            categoryMap[acc.category] = [];
                        }
                        categoryMap[acc.category].push(acc);
                    });

                    // 构建树
                    const result = [];
                    Object.keys(categoryMap).forEach(cat => {
                        const catAccounts = categoryMap[cat];
                        // 构建层级结构
                        const rootAccounts = catAccounts.filter(a => a.level === 1);
                        const buildTree = (parentCode) => {
                            return catAccounts
                                .filter(a => a.parent_code === parentCode)
                                .map(a => ({
                                    ...a,
                                    children: buildTree(a.code)
                                }));
                        };
                        
                        result.push({
                            isCategory: true,
                            name: cat + '类',
                            children: rootAccounts.map(acc => ({
                                ...acc,
                                children: buildTree(acc.code)
                            }))
                        });
                    });
                    
                    return result;
                });

                // 加载科目数据
                const loadAccounts = async () => {
                    loading.value = true;
                    try {
                        const response = await fetch('/api/accounts');
                        accounts.value = await response.json();
                    } catch (error) {
                        console.error('加载科目失败:', error);
                    } finally {
                        loading.value = false;
                    }
                };

                // 验证编码
                const validateCode = async () => {
                    if (!form.value.code) {
                        codeError.value = '';
                        codeInfo.value = { level: 1, parent_code: null, parent_name: null };
                        return;
                    }
                    
                    try {
                        const response = await fetch(`/api/accounts/validate-code/${form.value.code}`);
                        const data = await response.json();
                        
                        if (!data.valid) {
                            codeError.value = data.error;
                        } else {
                            codeError.value = '';
                            codeInfo.value = data;
                            // 如果有父级，自动设置大类
                            if (data.parent_code) {
                                const parent = accounts.value.find(a => a.code === data.parent_code);
                                if (parent) {
                                    form.value.category = parent.category;
                                }
                            }
                        }
                    } catch (error) {
                        console.error('验证编码失败:', error);
                    }
                };

                // 打开创建弹窗
                const openCreateModal = () => {
                    editingAccount.value = null;
                    form.value = { code: '', name: '', category: '', direction: '借' };
                    codeInfo.value = { level: 1, parent_code: null, parent_name: null };
                    codeError.value = '';
                    showCreateModal.value = true;
                };

                // 关闭创建弹窗
                const closeCreateModal = () => {
                    showCreateModal.value = false;
                    editingAccount.value = null;
                };

                // 编辑科目
                const editAccount = (account) => {
                    editingAccount.value = account;
                    form.value = {
                        code: account.code,
                        name: account.name,
                        category: account.category,
                        direction: account.direction
                    };
                    codeInfo.value = {
                        level: account.level,
                        parent_code: account.parent_code,
                        parent_name: null
                    };
                    // 获取父级名称
                    if (account.parent_code) {
                        const parent = accounts.value.find(a => a.code === account.parent_code);
                        codeInfo.value.parent_name = parent ? parent.name : null;
                    }
                    showCreateModal.value = true;
                };

                // 提交表单
                const submitForm = async () => {
                    try {
                        if (editingAccount.value) {
                            // 更新
                            const response = await fetch(`/api/accounts/${editingAccount.value.id}`, {
                                method: 'PUT',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({
                                    name: form.value.name,
                                    category: form.value.category,
                                    direction: form.value.direction
                                })
                            });
                            if (!response.ok) {
                                const error = await response.json();
                                alert(error.detail || '更新失败');
                                return;
                            }
                        } else {
                            // 创建
                            const response = await fetch('/api/accounts', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify(form.value)
                            });
                            if (!response.ok) {
                                const error = await response.json();
                                alert(error.detail || '创建失败');
                                return;
                            }
                        }
                        closeCreateModal();
                        await loadAccounts();
                    } catch (error) {
                        console.error('提交失败:', error);
                        alert('操作失败');
                    }
                };

                // 删除科目
                const deleteAccount = async (account) => {
                    if (!confirm(`确定要删除科目 "${account.code} ${account.name}" 吗？`)) {
                        return;
                    }
                    
                    try {
                        const response = await fetch(`/api/accounts/${account.id}`, {
                            method: 'DELETE'
                        });
                        if (!response.ok) {
                            const error = await response.json();
                            alert(error.detail || '删除失败');
                            return;
                        }
                        await loadAccounts();
                    } catch (error) {
                        console.error('删除失败:', error);
                        alert('删除失败');
                    }
                };

                // 打开导入弹窗
                const openImportModal = () => {
                    importStandard.value = 'enterprise';
                    showImportModal.value = true;
                };

                // 关闭导入弹窗
                const closeImportModal = () => {
                    showImportModal.value = false;
                };

                // 确认导入
                const confirmImport = async () => {
                    try {
                        const response = await fetch('/api/accounts/import', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ standard: importStandard.value })
                        });
                        if (!response.ok) {
                            const error = await response.json();
                            alert(error.detail || '导入失败');
                            return;
                        }
                        const result = await response.json();
                        alert(result.message);
                        closeImportModal();
                        await loadAccounts();
                    } catch (error) {
                        console.error('导入失败:', error);
                        alert('导入失败');
                    }
                };

                onMounted(() => {
                    loadAccounts();
                });

                return {
                    currentModule,
                    accounts,
                    loading,
                    treeData,
                    showCreateModal,
                    showImportModal,
                    editingAccount,
                    importStandard,
                    form,
                    codeInfo,
                    codeError,
                    categories,
                    levelText,
                    isFormValid,
                    loadAccounts,
                    validateCode,
                    openCreateModal,
                    closeCreateModal,
                    editAccount,
                    submitForm,
                    deleteAccount,
                    openImportModal,
                    closeImportModal,
                    confirmImport
                };
            }
        }).mount('#app');
    </script>
</body>
</html>
```

- [ ] **Step 2: 验证 HTML 文件**

Run: `ls -la account_system/static/index.html`
Expected: 显示文件存在

---

### Task 7: 集成测试与验证

**Files:**
- 无新文件

**Interfaces:**
- 测试所有功能

- [ ] **Step 1: 安装依赖**

Run: `cd account_system && pip install -r ../requirements.txt`
Expected: 成功安装所有依赖

- [ ] **Step 2: 启动服务器**

Run: `cd account_system && uvicorn app:app --reload --port 8000`
Expected: 服务器启动成功，显示 "Uvicorn running on http://127.0.0.1:8000"

- [ ] **Step 3: 测试 API 端点**

Run: `curl http://localhost:8000/api/accounts`
Expected: 返回空数组 `[]`

- [ ] **Step 4: 测试导入功能**

Run: `curl -X POST http://localhost:8000/api/accounts/import -H "Content-Type: application/json" -d '{"standard":"enterprise"}'`
Expected: 返回成功消息和导入数量

- [ ] **Step 5: 验证前端页面**

打开浏览器访问 `http://localhost:8000`，验证：
- 页面正常显示
- 树形结构默认展开至二级
- 新建科目弹窗编码验证正常
- 导入准则科目功能正常

- [ ] **Step 6: 提交代码**

```bash
git add .
git commit -m "feat: 实现会计科目管理模块

- 完成数据库设计与初始化
- 实现科目 CRUD API
- 实现编码智能推演
- 实现准则科目一键导入
- 完成前端树形展示与交互
- 支持三种会计准则数据"
```

---

## 成功标准验证清单

- [ ] 树形科目列表正确展示，默认展开至二级
- [ ] 新建科目时自动推演父级和级别并锁定
- [ ] 编码验证规则严格执行，错误提示清晰
- [ ] 三种准则科目可正确导入并覆盖
- [ ] 删除保护机制有效（有子科目时拒绝删除）