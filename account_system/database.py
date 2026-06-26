"""
数据库模块 - SQLite 连接与操作
"""
import sqlite3
from contextlib import contextmanager
from typing import Optional, List, Dict, Any

DB_PATH = "accounting.db"


def init_db():
    """初始化数据库，创建 accounts、vouchers、voucher_entries 表"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 创建准则类型记录表
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS system_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            config_key TEXT UNIQUE NOT NULL,
            config_value TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 创建 accounts 表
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
    
    # 创建 vouchers 表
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
    
    # 创建 voucher_entries 表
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
    
    # 创建索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_code ON accounts(code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_parent_code ON accounts(parent_code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_category ON accounts(category)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_voucher_number ON vouchers(voucher_number)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_voucher_date ON vouchers(voucher_date)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_voucher_status ON vouchers(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_entry_voucher_id ON voucher_entries(voucher_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_entry_account_id ON voucher_entries(account_id)")
    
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
    
    # 创建报表相关索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_report_items_type ON report_items(report_type)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_report_items_parent ON report_items(parent_code)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_report_mappings_item ON report_item_mappings(item_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_report_mappings_account ON report_item_mappings(account_code)")
    
    # 查询优化索引
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_voucher_entries_account ON voucher_entries(account_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_vouchers_status_date ON vouchers(status, voucher_date)")
    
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
    def set_config(key: str, value: str) -> bool:
        """设置系统配置"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT OR REPLACE INTO system_config (config_key, config_value, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            """, (key, value))
            conn.commit()
            return True
    
    @staticmethod
    def get_config(key: str) -> Optional[str]:
        """获取系统配置"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT config_value FROM system_config WHERE config_key = ?", (key,))
            row = cursor.fetchone()
            return row['config_value'] if row else None
    
    @staticmethod
    def detect_accounting_standard() -> str:
        """
        根据科目大类识别会计准则类型
        
        Returns:
            str: 准则类型，'enterprise'（企业会计准则）、'small_enterprise'（小企业会计准则）、'nonprofit'（非盈利组织）
        """
        with get_db() as conn:
            cursor = conn.cursor()
            # 查询所有不同的科目大类
            cursor.execute("SELECT DISTINCT category FROM accounts")
            rows = cursor.fetchall()
            categories = [row['category'] for row in rows]
            
            # 如果没有科目，返回默认值
            if not categories:
                return "enterprise"
            
            # 根据科目大类判断准则类型
            # 非盈利组织：有"净资产"类
            if "净资产" in categories:
                return "nonprofit"
            
            # 企业会计准则：有"共同"类
            if "共同" in categories:
                return "enterprise"
            
            # 小企业会计准则：有"成本"和"损益"类，但没有"共同"类
            if "成本" in categories and "损益" in categories and "共同" not in categories:
                return "small_enterprise"
            
            # 默认返回企业会计准则
            return "enterprise"
    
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


class VoucherRepository:
    """凭证数据访问层"""
    
    @staticmethod
    def get_all(status: str = None, date_from: str = None, date_to: str = None, 
                search: str = None) -> List[Dict[str, Any]]:
        """获取凭证列表，支持按摘要和凭证号搜索"""
        with get_db() as conn:
            cursor = conn.cursor()
            
            if search:
                # 搜索模式：按凭证号或摘要搜索
                query = """
                    SELECT DISTINCT v.* FROM vouchers v
                    LEFT JOIN voucher_entries ve ON v.id = ve.voucher_id
                    WHERE (v.voucher_number LIKE ? OR ve.summary LIKE ?)
                """
                search_pattern = f"%{search}%"
                params = [search_pattern, search_pattern]
                
                if status:
                    query += " AND v.status = ?"
                    params.append(status)
                if date_from:
                    query += " AND v.voucher_date >= ?"
                    params.append(date_from)
                if date_to:
                    query += " AND v.voucher_date <= ?"
                    params.append(date_to)
                
                query += " ORDER BY v.voucher_date DESC, v.voucher_number DESC"
            else:
                # 正常查询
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
    
    @staticmethod
    def get_next_number(date: str) -> str:
        """获取指定月份的下一个凭证号，格式 YYYYMMNNN
        
        注意：此方法仅用于预览，实际创建凭证时会使用事务锁机制保证并发安全
        """
        with get_db() as conn:
            cursor = conn.cursor()
            # 解析日期获取年月（去掉横线）
            year_month = date[:7].replace('-', '')  # YYYYMM
            cursor.execute("""
                SELECT voucher_number FROM vouchers
                WHERE voucher_number LIKE ?
                ORDER BY voucher_number DESC LIMIT 1
            """, (f"{year_month}%",))
            row = cursor.fetchone()
            
            if row:
                # 从凭证号中提取序号部分（最后3位）
                last_num = int(row['voucher_number'][-3:])
                next_num = last_num + 1
            else:
                next_num = 1
            
            return f"{year_month}{next_num:03d}"
    
    @staticmethod
    def create_with_lock(voucher: Dict[str, Any], entries: List[Dict[str, Any]]) -> int:
        """创建凭证（含分录），使用事务锁机制保证凭证号并发安全
        
        流程：
        1. 开启事务并获取排他锁
        2. 在锁内查询当前最大凭证号
        3. 生成新凭证号并插入凭证记录
        4. 提交事务释放锁
        
        这样可以防止并发创建时产生重复凭证号
        """
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        try:
            # 开启事务
            cursor.execute("BEGIN EXCLUSIVE")
            
            # 解析日期获取年月
            year_month = voucher['voucher_date'][:7].replace('-', '')  # YYYYMM
            
            # 在锁内查询当前最大凭证号
            cursor.execute("""
                SELECT voucher_number FROM vouchers
                WHERE voucher_number LIKE ?
                ORDER BY voucher_number DESC LIMIT 1
            """, (f"{year_month}%",))
            row = cursor.fetchone()
            
            if row:
                last_num = int(row['voucher_number'][-3:])
                next_num = last_num + 1
            else:
                next_num = 1
            
            voucher_number = f"{year_month}{next_num:03d}"
            
            # 插入凭证
            cursor.execute("""
                INSERT INTO vouchers (voucher_date, voucher_word, voucher_number, 
                                      attachment_count, status, creator)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (voucher['voucher_date'], voucher.get('voucher_word', '记'),
                  voucher_number, voucher.get('attachment_count', 0),
                  'draft', voucher.get('creator')))
            
            voucher_id = cursor.lastrowid
            
            # 插入分录
            for entry in entries:
                cursor.execute("""
                    INSERT INTO voucher_entries (voucher_id, summary, account_id, 
                                                debit_amount, credit_amount)
                    VALUES (?, ?, ?, ?, ?)
                """, (voucher_id, entry.get('summary'), entry['account_id'],
                      entry.get('debit_amount', 0), entry.get('credit_amount', 0)))
            
            # 提交事务
            conn.commit()
            return voucher_id
            
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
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
    
    @staticmethod
    def has_entries() -> bool:
        """检查是否存在凭证分录"""
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM voucher_entries")
            count = cursor.fetchone()[0]
            return count > 0