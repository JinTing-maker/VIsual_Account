"""
科目余额计算引擎

负责计算指定期间的科目余额表，包括期初余额、本期发生额、期末余额
"""

from typing import List, Dict, Any
from datetime import datetime
from database import get_db
from .exceptions import TrialBalanceError


class AccountBalanceEngine:
    """科目余额计算引擎"""
    
    def __init__(self):
        pass
    
    def _get_all_accounts(self) -> List[Dict[str, Any]]:
        """
        获取所有科目
        
        Returns:
            科目列表，包含 id, code, name, direction, parent_id, level, is_leaf
        """
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    id, code, name, direction, parent_code
                FROM accounts
                ORDER BY code
            """)
            
            accounts = []
            for row in cursor.fetchall():
                accounts.append({
                    'id': row[0],
                    'code': row[1],
                    'name': row[2],
                    'direction': row[3],
                    'parent_code': row[4],
                    'level': 0  # 先设为0，后面根据parent_code计算
                })
            
            # 判断是否为末级科目
            for account in accounts:
                has_children = any(
                    a['parent_code'] == account['code'] for a in accounts
                )
                account['is_leaf'] = not has_children
            
            # 计算层级（根据parent_code递归计算）
            def calculate_level(account):
                if account['level'] > 0:
                    return account['level']
                
                if not account['parent_code']:
                    account['level'] = 1
                    return 1
                
                # 查找父科目
                parent = next((a for a in accounts if a['code'] == account['parent_code']), None)
                if parent:
                    account['level'] = calculate_level(parent) + 1
                else:
                    account['level'] = 1
                
                return account['level']
            
            # 为所有科目计算层级
            for account in accounts:
                calculate_level(account)
            
            return accounts
    
    def _get_posted_entries_in_period(self, period: str) -> List[Dict[str, Any]]:
        """
        获取指定期间内已记账凭证的分录
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            分录列表，包含 account_id, debit_amount, credit_amount
        """
        period_start = f"{period}-01"
        # 计算期间结束日期（下月第一天）
        year, month = int(period[:4]), int(period[5:7])
        if month == 12:
            period_end = f"{year + 1}-01-01"
        else:
            period_end = f"{year}-{month + 1:02d}-01"
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    ve.account_id,
                    ve.debit_amount,
                    ve.credit_amount
                FROM voucher_entries ve
                JOIN vouchers v ON ve.voucher_id = v.id
                WHERE v.status = 'posted'
                  AND v.voucher_date >= ?
                  AND v.voucher_date < ?
            """, (period_start, period_end))
            
            entries = []
            for row in cursor.fetchall():
                entries.append({
                    'account_id': row[0],
                    'debit_amount': row[1] or 0,
                    'credit_amount': row[2] or 0
                })
            
            return entries
    
    def _calculate_opening_balance(self, period: str) -> Dict[int, Dict[str, float]]:
        """
        计算期初余额
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            期初余额字典，key 为 account_id，value 为 {'debit': float, 'credit': float}
        """
        period_start = f"{period}-01"
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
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
            """, (period_start,))
            
            balances = {}
            for row in cursor.fetchall():
                account_id, direction, total_debit, total_credit = row
                total_debit = total_debit or 0
                total_credit = total_credit or 0
                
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
        accounts: List[Dict[str, Any]],
        opening: Dict[int, Dict[str, float]],
        current_entries: List[Dict[str, Any]]
    ) -> Dict[int, Dict[str, float]]:
        """
        计算期末余额
        
        Args:
            accounts: 所有科目列表
            opening: 期初余额字典
            current_entries: 本期分录列表
        
        Returns:
            期末余额字典，包含完整的余额信息
        """
        closing = {}
        
        # 先汇总本期发生额
        current_totals = {}
        for entry in current_entries:
            account_id = entry['account_id']
            if account_id not in current_totals:
                current_totals[account_id] = {'debit': 0, 'credit': 0}
            current_totals[account_id]['debit'] += entry['debit_amount']
            current_totals[account_id]['credit'] += entry['credit_amount']
        
        for account in accounts:
            account_id = account['id']
            direction = account['direction']
            
            # 期初
            opening_debit = opening.get(account_id, {}).get('debit', 0)
            opening_credit = opening.get(account_id, {}).get('credit', 0)
            
            # 本期发生额
            current_debit = current_totals.get(account_id, {}).get('debit', 0)
            current_credit = current_totals.get(account_id, {}).get('credit', 0)
            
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
    
    def _build_hierarchy(
        self,
        accounts: List[Dict[str, Any]],
        balances: Dict[int, Dict[str, float]]
    ) -> List[Dict[str, Any]]:
        """
        构建层级汇总
        
        Args:
            accounts: 所有科目列表
            balances: 余额字典
        
        Returns:
            科目余额列表，父科目余额由子科目汇总
        """
        # 先为末级科目填充余额
        result = []
        for account in accounts:
            balance_data = balances.get(account['id'], {
                'opening_debit': 0,
                'opening_credit': 0,
                'current_debit': 0,
                'current_credit': 0,
                'closing_debit': 0,
                'closing_credit': 0
            })
            
            result.append({
                'account_id': account['id'],
                'account_code': account['code'],
                'account_name': account['name'],
                'level': account['level'],
                'parent_code': account['parent_code'],
                'direction': account['direction'],
                'is_leaf': account['is_leaf'],
                'has_children': not account['is_leaf'],
                'opening_debit': balance_data['opening_debit'],
                'opening_credit': balance_data['opening_credit'],
                'current_debit': balance_data['current_debit'],
                'current_credit': balance_data['current_credit'],
                'closing_debit': balance_data['closing_debit'],
                'closing_credit': balance_data['closing_credit'],
                'expanded': False,
                'children': []
            })
        
        # 计算父科目余额（从末级向上汇总）
        # 先按层级排序（从深到浅）
        result.sort(key=lambda x: x['level'], reverse=True)
        
        for item in result:
            if not item['is_leaf']:
                # 查找子科目
                children = [r for r in result if r['parent_code'] == item['account_code']]
                if children:
                    item['opening_debit'] = sum(c['opening_debit'] for c in children)
                    item['opening_credit'] = sum(c['opening_credit'] for c in children)
                    item['current_debit'] = sum(c['current_debit'] for c in children)
                    item['current_credit'] = sum(c['current_credit'] for c in children)
                    item['closing_debit'] = sum(c['closing_debit'] for c in children)
                    item['closing_credit'] = sum(c['closing_credit'] for c in children)
        
        return result
    
    def _validate_trial_balance(self, trial_balance: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        试算平衡校验
        
        Args:
            trial_balance: 科目余额列表
        
        Returns:
            合计数据字典，包含各项合计
        
        Raises:
            TrialBalanceError: 如果试算不平衡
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
        
        # 校验（允许 0.01 的误差）
        errors = []
        if abs(totals['opening_debit'] - totals['opening_credit']) > 0.01:
            errors.append(
                f"期初不平衡：借方 {totals['opening_debit']:.2f}，"
                f"贷方 {totals['opening_credit']:.2f}"
            )
        if abs(totals['current_debit'] - totals['current_credit']) > 0.01:
            errors.append(
                f"本期发生额不平衡：借方 {totals['current_debit']:.2f}，"
                f"贷方 {totals['current_credit']:.2f}"
            )
        if abs(totals['closing_debit'] - totals['closing_credit']) > 0.01:
            errors.append(
                f"期末不平衡：借方 {totals['closing_debit']:.2f}，"
                f"贷方 {totals['closing_credit']:.2f}"
            )
        
        if errors:
            raise TrialBalanceError(
                "\n".join(errors),
                details={
                    'opening_debit': totals['opening_debit'],
                    'opening_credit': totals['opening_credit'],
                    'current_debit': totals['current_debit'],
                    'current_credit': totals['current_credit'],
                    'closing_debit': totals['closing_debit'],
                    'closing_credit': totals['closing_credit']
                }
            )
        
        return totals
    
    def calculate_period_balance(self, period: str) -> Dict[str, Any]:
        """
        计算指定期间的科目余额表
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            科目余额表数据，包含 accounts（一级科目）、totals、is_balanced
        
        Raises:
            TrialBalanceError: 如果试算不平衡
        """
        # 1. 获取所有科目
        accounts = self._get_all_accounts()
        
        # 2. 计算期初余额
        opening_balances = self._calculate_opening_balance(period)
        
        # 3. 获取本期发生额
        current_entries = self._get_posted_entries_in_period(period)
        
        # 4. 计算期末余额
        closing_balances = self._calculate_closing_balance(
            accounts, opening_balances, current_entries
        )
        
        # 5. 构建层级汇总
        trial_balance = self._build_hierarchy(accounts, closing_balances)
        
        # 6. 试算平衡校验
        totals = self._validate_trial_balance(trial_balance)
        
        # 7. 只返回一级科目
        level_1_accounts = [item for item in trial_balance if item['level'] == 1]
        
        return {
            'period': period,
            'accounts': level_1_accounts,
            'totals': totals,
            'is_balanced': True
        }
    
    def get_children_balance(self, parent_code: str, period: str) -> List[Dict[str, Any]]:
        """
        获取指定科目的子科目余额
        
        Args:
            parent_code: 父科目代码
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            子科目余额列表
        """
        # 获取所有科目
        accounts = self._get_all_accounts()
        
        # 计算余额
        opening_balances = self._calculate_opening_balance(period)
        current_entries = self._get_posted_entries_in_period(period)
        closing_balances = self._calculate_closing_balance(
            accounts, opening_balances, current_entries
        )
        
        # 构建层级
        trial_balance = self._build_hierarchy(accounts, closing_balances)
        
        # 只返回指定科目的直接子科目
        children = [item for item in trial_balance if item['parent_code'] == parent_code]
        
        return children