"""
数据穿透服务

负责实现报表数据的穿透查询功能
"""

from typing import List, Dict, Any
from database import get_db


class DrillDownService:
    """数据穿透服务"""
    
    def get_ledger(self, account_id: int, period: str) -> Dict[str, Any]:
        """
        获取明细账
        
        Args:
            account_id: 科目 ID
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            明细账数据，包含科目信息、分录列表、合计
        """
        period_start = f"{period}-01"
        year, month = int(period[:4]), int(period[5:7])
        if month == 12:
            period_end = f"{year + 1}-01-01"
        else:
            period_end = f"{year}-{month + 1:02d}-01"
        
        with get_db() as conn:
            cursor = conn.cursor()
            
            # 获取科目信息
            cursor.execute("""
                SELECT id, code, name, direction
                FROM accounts
                WHERE id = ?
            """, (account_id,))
            account_row = cursor.fetchone()
            if not account_row:
                raise ValueError(f"科目 ID {account_id} 不存在")
            
            account = {
                'id': account_row[0],
                'code': account_row[1],
                'name': account_row[2],
                'direction': account_row[3]
            }
            
            # 获取期初余额
            cursor.execute("""
                SELECT 
                    SUM(ve.debit_amount) as total_debit,
                    SUM(ve.credit_amount) as total_credit
                FROM voucher_entries ve
                JOIN vouchers v ON ve.voucher_id = v.id
                WHERE v.status = 'posted'
                  AND ve.account_id = ?
                  AND v.voucher_date < ?
            """, (account_id, period_start))
            
            opening_row = cursor.fetchone()
            opening_debit = opening_row[0] or 0
            opening_credit = opening_row[1] or 0
            
            # 计算期初余额
            if account['direction'] == 'debit':
                opening_balance = opening_debit - opening_credit
            else:
                opening_balance = opening_credit - opening_debit
            
            # 获取本期分录
            cursor.execute("""
                SELECT 
                    v.id as voucher_id,
                    v.voucher_date,
                    v.voucher_number,
                    ve.summary,
                    ve.debit_amount,
                    ve.credit_amount
                FROM voucher_entries ve
                JOIN vouchers v ON ve.voucher_id = v.id
                WHERE v.status = 'posted'
                  AND ve.account_id = ?
                  AND v.voucher_date >= ?
                  AND v.voucher_date < ?
                ORDER BY v.voucher_date, v.voucher_number
            """, (account_id, period_start, period_end))
            
            entries = []
            current_balance = opening_balance
            
            for row in cursor.fetchall():
                debit = row[4] or 0
                credit = row[5] or 0
                
                # 计算余额变化
                if account['direction'] == 'debit':
                    current_balance += debit - credit
                else:
                    current_balance += credit - debit
                
                entries.append({
                    'voucher_id': row[0],
                    'voucher_date': row[1],
                    'voucher_number': row[2],
                    'summary': row[3],
                    'debit': debit,
                    'credit': credit,
                    'balance': current_balance
                })
            
            # 计算本期合计
            total_debit = sum(e['debit'] for e in entries)
            total_credit = sum(e['credit'] for e in entries)
            
            return {
                'account': account,
                'period': period,
                'opening_balance': opening_balance,
                'entries': entries,
                'total_debit': total_debit,
                'total_credit': total_credit,
                'closing_balance': current_balance
            }
    
    def get_voucher(self, voucher_id: int) -> Dict[str, Any]:
        """
        获取凭证详情
        
        Args:
            voucher_id: 凭证 ID
        
        Returns:
            凭证详情，包含凭证头和分录列表
        """
        with get_db() as conn:
            cursor = conn.cursor()
            
            # 获取凭证头
            cursor.execute("""
                SELECT 
                    id, voucher_date, voucher_word, voucher_number,
                    attachment_count, status, creator, auditor, poster,
                    created_at, updated_at
                FROM vouchers
                WHERE id = ?
            """, (voucher_id,))
            
            voucher_row = cursor.fetchone()
            if not voucher_row:
                raise ValueError(f"凭证 ID {voucher_id} 不存在")
            
            voucher = {
                'id': voucher_row[0],
                'voucher_date': voucher_row[1],
                'voucher_word': voucher_row[2],
                'voucher_number': voucher_row[3],
                'attachment_count': voucher_row[4],
                'status': voucher_row[5],
                'creator': voucher_row[6],
                'auditor': voucher_row[7],
                'poster': voucher_row[8],
                'created_at': voucher_row[9],
                'updated_at': voucher_row[10]
            }
            
            # 获取分录
            cursor.execute("""
                SELECT 
                    e.id, e.summary, e.debit_amount, e.credit_amount,
                    a.id as account_id, a.code as account_code, a.name as account_name
                FROM voucher_entries e
                LEFT JOIN accounts a ON e.account_id = a.id
                WHERE e.voucher_id = ?
                ORDER BY e.id
            """, (voucher_id,))
            
            entries = []
            for row in cursor.fetchall():
                entries.append({
                    'id': row[0],
                    'summary': row[1],
                    'debit_amount': row[2] or 0,
                    'credit_amount': row[3] or 0,
                    'account_id': row[4],
                    'account_code': row[5],
                    'account_name': row[6]
                })
            
            voucher['entries'] = entries
            return voucher