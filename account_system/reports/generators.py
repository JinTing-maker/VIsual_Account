"""
报表生成器

负责生成资产负债表和利润表
"""

from typing import Dict, Any, List
from database import get_db
from .engine import AccountBalanceEngine
from .mappings import ReportMappingConfig
from .exceptions import BalanceSheetError, NoVoucherDataError


class BalanceSheetGenerator:
    """资产负债表生成器"""
    
    def __init__(self):
        self.config = ReportMappingConfig()
        self.engine = AccountBalanceEngine()

        # 根据会计准则确定损益类科目类别和结转目标科目
        standard = self.config._get_standard()
        if standard == 'nonprofit':
            self._profit_loss_categories = ('收入', '费用')
            self._rollover_account_code = '3101'  # 非限定性净资产
        else:
            self._profit_loss_categories = ('损益',)
            self._rollover_account_code = '4104'  # 未分配利润/利润分配
    
    def _get_account_balances(self, period: str) -> Dict[str, float]:
        """
        获取所有科目的期末余额（年初至本期期末的累计发生额）

        Args:
            period: 期间，格式 'YYYY-MM'

        Returns:
            科目余额字典，key 为科目代码，value 为余额（借方科目为正，贷方科目为负）
        """
        year = int(period[:4])
        month = int(period[5:7])
        # 从年初开始累计，而不是仅当月
        year_start = f"{year}-01-01"
        if month == 12:
            period_end = f"{year + 1}-01-01"
        else:
            period_end = f"{year}-{month + 1:02d}-01"

        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT
                    a.code,
                    a.direction,
                    a.category,
                    SUM(ve.debit_amount) as total_debit,
                    SUM(ve.credit_amount) as total_credit
                FROM voucher_entries ve
                JOIN vouchers v ON ve.voucher_id = v.id
                JOIN accounts a ON ve.account_id = a.id
                WHERE v.status = 'posted'
                  AND v.voucher_date >= ?
                  AND v.voucher_date < ?
                GROUP BY a.code
            """, (year_start, period_end))
            
            balances = {}
            profit_loss_balance = 0  # 损益类科目余额合计
            
            for row in cursor.fetchall():
                code, direction, category, total_debit, total_credit = row
                total_debit = total_debit or 0
                total_credit = total_credit or 0
                
                # 根据科目方向计算余额（数据库中存储的是中文'借'/'贷'）
                if direction == '借':
                    balance = total_debit - total_credit
                else:
                    balance = total_credit - total_debit
                
                # 损益类/收入费用类科目：收入类（贷方）余额增加利润，费用类（借方）余额减少利润
                # 净利润 = 收入 - 费用
                if category in self._profit_loss_categories:
                    # 贷方科目（收入类）：余额为正表示收入
                    # 借方科目（费用类）：余额为正表示费用（需要减去）
                    if direction == '贷':
                        profit_loss_balance += balance  # 收入增加利润
                    else:
                        profit_loss_balance -= balance  # 费用减少利润
                else:
                    balances[code] = balance

            # 将损益类/收入费用类科目余额结转到留存科目
            # 企业准则 → 4104（未分配利润）；非盈利组织 → 3101（非限定性净资产）
            if profit_loss_balance != 0:
                balances[self._rollover_account_code] = balances.get(self._rollover_account_code, 0) + profit_loss_balance

            return balances

    def _get_opening_balances(self, period: str) -> Dict[str, float]:
        """
        获取所有科目的年初余额

        Args:
            period: 期间，格式 'YYYY-MM'

        Returns:
            科目余额字典，key 为科目代码，value 为余额
        """
        year = int(period[:4])
        year_start = f"{year}-01-01"
        period_start = f"{period}-01"

        with get_db() as conn:
            cursor = conn.cursor()
            # 获取年初到本期之前的所有发生额
            cursor.execute("""
                SELECT
                    a.code,
                    a.direction,
                    a.category,
                    SUM(ve.debit_amount) as total_debit,
                    SUM(ve.credit_amount) as total_credit
                FROM voucher_entries ve
                JOIN vouchers v ON ve.voucher_id = v.id
                JOIN accounts a ON ve.account_id = a.id
                WHERE v.status = 'posted'
                  AND v.voucher_date >= ?
                  AND v.voucher_date < ?
                GROUP BY a.code
            """, (year_start, period_start))

            balances = {}
            profit_loss_balance = 0  # 损益类/收入费用类科目余额合计

            for row in cursor.fetchall():
                code, direction, category, total_debit, total_credit = row
                total_debit = total_debit or 0
                total_credit = total_credit or 0

                # 根据科目方向计算余额（数据库中存储的是中文'借'/'贷'）
                if direction == '借':
                    balance = total_debit - total_credit
                else:
                    balance = total_credit - total_debit

                # 损益类/收入费用类科目处理
                if category in self._profit_loss_categories:
                    if direction == '贷':
                        profit_loss_balance += balance
                    else:
                        profit_loss_balance -= balance
                else:
                    balances[code] = balance

            # 将损益类/收入费用类科目余额结转到留存科目
            if profit_loss_balance != 0:
                balances[self._rollover_account_code] = balances.get(self._rollover_account_code, 0) + profit_loss_balance

            return balances
    
    def _calculate_item_amount(
        self,
        mappings: List[Dict[str, Any]],
        balances: Dict[str, float]
    ) -> float:
        """
        计算报表项目金额
        
        Args:
            mappings: 科目映射列表
            balances: 科目余额字典
        
        Returns:
            项目金额
        """
        amount = 0
        for mapping in mappings:
            account_code = mapping['account_code']
            operation = mapping['operation']
            
            # 查找科目余额（支持前缀匹配）
            for code, balance in balances.items():
                if code.startswith(account_code):
                    if operation == 'ADD':
                        amount += balance
                    elif operation == 'SUBTRACT':
                        amount -= balance
        
        return amount
    
    def generate(self, period: str) -> Dict[str, Any]:
        """
        生成资产负债表
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            资产负债表数据
        
        Raises:
            BalanceSheetError: 如果资产负债不平衡
        """
        # 检查是否有凭证数据（不再抛出异常，而是返回空数据）
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM vouchers WHERE status = 'posted'
            """)
            count = cursor.fetchone()[0]
        
        # 如果没有凭证数据，返回空报表（所有金额为0）
        if count == 0:
            # 获取映射配置
            mappings = self.config.get_balance_sheet_mappings()
            
            # 生成空资产部分
            assets = []
            for item_config in mappings['assets']:
                assets.append({
                    'item_code': item_config['item_code'],
                    'item_name': item_config['item_name'],
                    'row_type': item_config['row_type'],
                    'indent_level': item_config['indent_level'],
                    'amount': 0,
                    'opening_amount': 0
                })
            assets = self._calculate_asset_subtotals(assets)
            
            # 生成空负债部分
            liabilities = []
            for item_config in mappings['liabilities']:
                liabilities.append({
                    'item_code': item_config['item_code'],
                    'item_name': item_config['item_name'],
                    'row_type': item_config['row_type'],
                    'indent_level': item_config['indent_level'],
                    'amount': 0,
                    'opening_amount': 0
                })
            liabilities = self._calculate_liability_subtotals(liabilities)
            
            # 生成空权益部分
            equity = []
            for item_config in mappings['equity']:
                equity.append({
                    'item_code': item_config['item_code'],
                    'item_name': item_config['item_name'],
                    'row_type': item_config['row_type'],
                    'indent_level': item_config['indent_level'],
                    'amount': 0,
                    'opening_amount': 0
                })
            equity = self._calculate_equity_subtotals(equity)
            
            return {
                'period': period,
                'assets': assets,
                'liabilities': liabilities,
                'equity': equity,
                'total_assets': 0,
                'total_assets_opening': 0,
                'total_liabilities': 0,
                'total_liabilities_opening': 0,
                'total_equity': 0,
                'total_equity_opening': 0,
                'is_balanced': True
            }
        
        # 获取期末余额和年初余额
        balances = self._get_account_balances(period)
        opening_balances = self._get_opening_balances(period)
        
        # 获取映射配置
        mappings = self.config.get_balance_sheet_mappings()
        
        # 生成资产部分
        assets = []
        for item_config in mappings['assets']:
            amount = self._calculate_item_amount(
                item_config.get('mappings', []),
                balances
            )
            opening_amount = self._calculate_item_amount(
                item_config.get('mappings', []),
                opening_balances
            )
            assets.append({
                'item_code': item_config['item_code'],
                'item_name': item_config['item_name'],
                'row_type': item_config['row_type'],
                'indent_level': item_config['indent_level'],
                'amount': amount if item_config['row_type'] == 'item' else 0,
                'opening_amount': opening_amount if item_config['row_type'] == 'item' else 0
            })
        
        # 计算资产小计和总计
        assets = self._calculate_asset_subtotals(assets)
        
        # 生成负债部分
        liabilities = []
        for item_config in mappings['liabilities']:
            amount = self._calculate_item_amount(
                item_config.get('mappings', []),
                balances
            )
            opening_amount = self._calculate_item_amount(
                item_config.get('mappings', []),
                opening_balances
            )
            liabilities.append({
                'item_code': item_config['item_code'],
                'item_name': item_config['item_name'],
                'row_type': item_config['row_type'],
                'indent_level': item_config['indent_level'],
                'amount': amount if item_config['row_type'] == 'item' else 0,
                'opening_amount': opening_amount if item_config['row_type'] == 'item' else 0
            })
        
        # 计算负债小计和总计
        liabilities = self._calculate_liability_subtotals(liabilities)
        
        # 生成所有者权益部分
        equity = []
        for item_config in mappings['equity']:
            amount = self._calculate_item_amount(
                item_config.get('mappings', []),
                balances
            )
            opening_amount = self._calculate_item_amount(
                item_config.get('mappings', []),
                opening_balances
            )
            equity.append({
                'item_code': item_config['item_code'],
                'item_name': item_config['item_name'],
                'row_type': item_config['row_type'],
                'indent_level': item_config['indent_level'],
                'amount': amount if item_config['row_type'] == 'item' else 0,
                'opening_amount': opening_amount if item_config['row_type'] == 'item' else 0
            })
        
        # 计算权益小计和总计
        equity = self._calculate_equity_subtotals(equity)
        
        # 获取总计值（根据准则适配权益合计行的 item_code）
        standard = self.config._get_standard()
        equity_total_code = 'N_TOTAL' if standard == 'nonprofit' else 'E_TOTAL'

        total_assets = next((item['amount'] for item in assets if item['item_code'] == 'A_TOTAL'), 0)
        total_assets_opening = next((item['opening_amount'] for item in assets if item['item_code'] == 'A_TOTAL'), 0)
        total_liabilities = next((item['amount'] for item in liabilities if item['item_code'] == 'L_TOTAL'), 0)
        total_liabilities_opening = next((item['opening_amount'] for item in liabilities if item['item_code'] == 'L_TOTAL'), 0)
        total_equity = next((item['amount'] for item in equity if item['item_code'] == equity_total_code), 0)
        total_equity_opening = next((item['opening_amount'] for item in equity if item['item_code'] == equity_total_code), 0)
        
        # 恒等校验
        liab_equity = total_liabilities + total_equity
        if abs(total_assets - liab_equity) > 0.01:
            raise BalanceSheetError(
                "资产负债不平衡",
                total_assets,
                liab_equity
            )
        
        return {
            'period': period,
            'assets': assets,
            'liabilities': liabilities,
            'equity': equity,
            'total_assets': total_assets,
            'total_assets_opening': total_assets_opening,
            'total_liabilities': total_liabilities,
            'total_liabilities_opening': total_liabilities_opening,
            'total_equity': total_equity,
            'total_equity_opening': total_equity_opening,
            'is_balanced': True
        }
    
    def _calculate_asset_subtotals(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        计算资产小计和总计

        Args:
            items: 资产项目列表

        Returns:
            包含小计和总计的资产项目列表
        """
        standard = self.config._get_standard()

        if standard == 'nonprofit':
            current_item_codes = ['A002', 'A003', 'A004', 'A005', 'A006', 'A007', 'A008']
            current_subtotal_code = 'A009'
            noncurrent_item_codes = ['A011', 'A012', 'A013', 'A014', 'A015']
            noncurrent_subtotal_code = 'A016'
        else:
            current_item_codes = ['A002', 'A003', 'A004', 'A005', 'A006', 'A007', 'A008',
                                  'A009', 'A010', 'A011', 'A012', 'A013', 'A014']
            current_subtotal_code = 'A015'
            noncurrent_item_codes = ['A017', 'A018', 'A019', 'A020', 'A021', 'A022', 'A023',
                                     'A024', 'A025', 'A026', 'A027', 'A028', 'A029', 'A030',
                                     'A031', 'A032', 'A033', 'A034']
            noncurrent_subtotal_code = 'A035'

        # 计算流动资产合计
        current_assets_items = [item for item in items if item['item_code'] in current_item_codes]
        current_assets_total = sum(item['amount'] for item in current_assets_items)
        current_assets_opening = sum(item['opening_amount'] for item in current_assets_items)

        # 更新流动资产合计行
        for item in items:
            if item['item_code'] == current_subtotal_code:
                item['amount'] = current_assets_total
                item['opening_amount'] = current_assets_opening

        # 计算非流动资产合计
        noncurrent_assets_items = [item for item in items if item['item_code'] in noncurrent_item_codes]
        noncurrent_assets_total = sum(item['amount'] for item in noncurrent_assets_items)
        noncurrent_assets_opening = sum(item['opening_amount'] for item in noncurrent_assets_items)

        # 更新非流动资产合计行
        for item in items:
            if item['item_code'] == noncurrent_subtotal_code:
                item['amount'] = noncurrent_assets_total
                item['opening_amount'] = noncurrent_assets_opening

        # 计算资产总计
        total_assets = current_assets_total + noncurrent_assets_total
        total_assets_opening = current_assets_opening + noncurrent_assets_opening

        # 更新资产总计行
        for item in items:
            if item['item_code'] == 'A_TOTAL':
                item['amount'] = total_assets
                item['opening_amount'] = total_assets_opening

        return items
    
    def _calculate_liability_subtotals(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        计算负债小计和总计

        Args:
            items: 负债项目列表

        Returns:
            包含小计和总计的负债项目列表
        """
        standard = self.config._get_standard()

        if standard == 'nonprofit':
            current_item_codes = ['L002', 'L003', 'L004', 'L005', 'L006', 'L007', 'L008', 'L009']
            current_subtotal_code = 'L010'
            noncurrent_item_codes = ['L012', 'L013', 'L014']
            noncurrent_subtotal_code = 'L015'
        else:
            current_item_codes = ['L002', 'L003', 'L004', 'L005', 'L006', 'L007', 'L008',
                                  'L009', 'L010', 'L011', 'L012', 'L013', 'L014']
            current_subtotal_code = 'L015'
            noncurrent_item_codes = ['L017', 'L018', 'L019', 'L020', 'L021', 'L022', 'L023', 'L024']
            noncurrent_subtotal_code = 'L025'

        # 计算流动负债合计
        current_liabilities_items = [item for item in items if item['item_code'] in current_item_codes]
        current_liabilities_total = sum(item['amount'] for item in current_liabilities_items)
        current_liabilities_opening = sum(item['opening_amount'] for item in current_liabilities_items)

        # 更新流动负债合计行
        for item in items:
            if item['item_code'] == current_subtotal_code:
                item['amount'] = current_liabilities_total
                item['opening_amount'] = current_liabilities_opening

        # 计算非流动负债合计
        noncurrent_liabilities_items = [item for item in items if item['item_code'] in noncurrent_item_codes]
        noncurrent_liabilities_total = sum(item['amount'] for item in noncurrent_liabilities_items)
        noncurrent_liabilities_opening = sum(item['opening_amount'] for item in noncurrent_liabilities_items)

        # 更新非流动负债合计行
        for item in items:
            if item['item_code'] == noncurrent_subtotal_code:
                item['amount'] = noncurrent_liabilities_total
                item['opening_amount'] = noncurrent_liabilities_opening

        # 计算负债合计
        total_liabilities = current_liabilities_total + noncurrent_liabilities_total
        total_liabilities_opening = current_liabilities_opening + noncurrent_liabilities_opening

        # 更新负债合计行
        for item in items:
            if item['item_code'] == 'L_TOTAL':
                item['amount'] = total_liabilities
                item['opening_amount'] = total_liabilities_opening

        return items
    
    def _calculate_equity_subtotals(self, items: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        计算权益小计和总计
        
        Args:
            items: 权益项目列表
        
        Returns:
            包含小计和总计的权益项目列表
        """
        # 计算权益合计（根据准则适配 item_code 范围和合计行代码）
        standard = self.config._get_standard()
        if standard == 'nonprofit':
            equity_item_codes = ['N002', 'N003', 'N004']
            total_code = 'N_TOTAL'
        else:
            equity_item_codes = ['E002', 'E003', 'E004', 'E005', 'E006', 'E007']
            total_code = 'E_TOTAL'

        equity_items = [item for item in items if item['item_code'] in equity_item_codes]
        total_equity = sum(item['amount'] for item in equity_items)
        total_equity_opening = sum(item['opening_amount'] for item in equity_items)

        # 更新权益合计行
        for item in items:
            if item['item_code'] == total_code:
                item['amount'] = total_equity
                item['opening_amount'] = total_equity_opening

        return items


class IncomeStatementGenerator:
    """利润表生成器"""
    
    def __init__(self):
        self.config = ReportMappingConfig()
    
    def _get_account_totals(self, period: str) -> Dict[str, float]:
        """
        获取损益类/收入费用类科目的本期发生额
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            科目发生额字典，key 为科目代码，value 为发生额
        """
        period_start = f"{period}-01"
        year, month = int(period[:4]), int(period[5:7])
        if month == 12:
            period_end = f"{year + 1}-01-01"
        else:
            period_end = f"{year}-{month + 1:02d}-01"
        
        # 根据准则类型确定科目大类
        standard = self.config._get_standard()
        if standard == 'nonprofit':
            categories = ['收入', '费用']
        else:
            categories = ['损益']
        
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT 
                    a.code,
                    a.direction,
                    a.category,
                    SUM(ve.debit_amount) as total_debit,
                    SUM(ve.credit_amount) as total_credit
                FROM voucher_entries ve
                JOIN vouchers v ON ve.voucher_id = v.id
                JOIN accounts a ON ve.account_id = a.id
                WHERE v.status = 'posted'
                  AND v.voucher_date >= ?
                  AND v.voucher_date < ?
                  AND a.category IN (?, ?)
                GROUP BY a.code
            """, (period_start, period_end, categories[0], categories[1] if len(categories) > 1 else categories[0]))
            
            totals = {}
            for row in cursor.fetchall():
                code, direction, category, total_debit, total_credit = row
                total_debit = total_debit or 0
                total_credit = total_credit or 0
                
                # 损益类/收入费用类科目：收入类（贷方）为正，费用类（借方）为负
                if direction == '贷':  # 收入类
                    totals[code] = total_credit - total_debit
                else:  # 费用类
                    totals[code] = total_debit - total_credit
            
            return totals
    
    def _get_prev_account_totals(self, period: str) -> Dict[str, float]:
        """
        获取损益类科目的上期发生额
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            科目发生额字典，key 为科目代码，value 为发生额
        """
        year, month = int(period[:4]), int(period[5:7])
        
        # 计算上期
        if month == 1:
            prev_year = year - 1
            prev_month = 12
        else:
            prev_year = year
            prev_month = month - 1
        
        prev_period = f"{prev_year}-{prev_month:02d}"
        return self._get_account_totals(prev_period)
    
    def _calculate_item_amount(
        self,
        mappings: List[Dict[str, Any]],
        totals: Dict[str, float]
    ) -> float:
        """
        计算报表项目金额
        
        Args:
            mappings: 科目映射列表
            totals: 科目发生额字典
        
        Returns:
            项目金额
        """
        amount = 0
        for mapping in mappings:
            account_code = mapping['account_code']
            operation = mapping['operation']
            
            # 查找科目发生额（支持前缀匹配）
            for code, total in totals.items():
                if code.startswith(account_code):
                    if operation == 'ADD':
                        amount += total
                    elif operation == 'SUBTRACT':
                        amount -= total
        
        return amount
    
    def generate(self, period: str) -> Dict[str, Any]:
        """
        生成利润表/业务活动表
        
        Args:
            period: 期间，格式 'YYYY-MM'
        
        Returns:
            利润表/业务活动表数据
        """
        # 检查是否有凭证数据（不再抛出异常，而是返回空数据）
        with get_db() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT COUNT(*) FROM vouchers WHERE status = 'posted'
            """)
            count = cursor.fetchone()[0]
        
        # 如果没有凭证数据，返回空报表（所有金额为0）
        if count == 0:
            # 获取映射配置
            mappings = self.config.get_income_statement_mappings()
            
            # 生成空报表项目
            items = []
            for item_config in mappings:
                items.append({
                    'item_code': item_config['item_code'],
                    'item_name': item_config['item_name'],
                    'row_type': item_config['row_type'],
                    'indent_level': item_config['indent_level'],
                    'amount': 0,
                    'prev_amount': 0
                })
            
            # 根据准则类型返回不同的结构
            standard = self.config._get_standard()
            if standard == 'nonprofit':
                return {
                    'period': period,
                    'items': items,
                    'total_revenue': 0,
                    'total_expense': 0,
                    'net_asset_change': 0
                }
            else:
                return {
                    'period': period,
                    'items': items,
                    'operating_revenue': 0,
                    'operating_cost': 0,
                    'operating_profit': 0,
                    'operating_investment_profit': 0,
                    'total_profit': 0,
                    'net_profit': 0
                }
        
        # 获取损益类科目发生额
        totals = self._get_account_totals(period)
        prev_totals = self._get_prev_account_totals(period)
        
        # 获取映射配置
        mappings = self.config.get_income_statement_mappings()
        
        # 生成报表项目
        items = []
        for item_config in mappings:
            amount = self._calculate_item_amount(
                item_config.get('mappings', []),
                totals
            )
            prev_amount = self._calculate_item_amount(
                item_config.get('mappings', []),
                prev_totals
            )
            items.append({
                'item_code': item_config['item_code'],
                'item_name': item_config['item_name'],
                'row_type': item_config['row_type'],
                'indent_level': item_config['indent_level'],
                'amount': amount,
                'prev_amount': prev_amount
            })
        
        # 根据准则类型计算不同的结果
        standard = self.config._get_standard()
        
        if standard == 'nonprofit':
            # 非盈利组织：业务活动表
            # 计算收入合计
            total_revenue = sum(
                item['amount'] for item in items 
                if item['item_code'].startswith('R') and item['row_type'] == 'item'
            )
            
            # 计算费用合计
            total_expense = sum(
                item['amount'] for item in items 
                if item['item_code'].startswith('E') and item['row_type'] == 'item'
            )
            
            # 计算净资产变动额
            net_asset_change = total_revenue - total_expense
            
            # 更新小计和总计行的金额
            for item in items:
                if item['item_code'] == 'R_TOTAL':
                    # 收入合计
                    item['amount'] = total_revenue
                elif item['item_code'] == 'E_TOTAL':
                    # 费用合计
                    item['amount'] = total_expense
                elif item['item_code'] == 'NET001':
                    # 本期净资产变动额
                    item['amount'] = net_asset_change
            
            return {
                'period': period,
                'items': items,
                'total_revenue': total_revenue,
                'total_expense': total_expense,
                'net_asset_change': net_asset_change
            }
        else:
            # 企业和小企业：利润表
            # 计算利润（基于新的利润表结构）
            # 经营收入
            operating_revenue = next(
                (item['amount'] for item in items if item['item_code'] == 'I001'),
                0
            )
            
            # 经营成本
            operating_cost = next(
                (item['amount'] for item in items if item['item_code'] == 'I002'),
                0
            )
            
            # 税金及附加
            tax = next(
                (item['amount'] for item in items if item['item_code'] == 'I003'),
                0
            )
            
            # 销售费用
            sales_expense = next(
                (item['amount'] for item in items if item['item_code'] == 'I004'),
                0
            )
            
            # 管理费用
            admin_expense = next(
                (item['amount'] for item in items if item['item_code'] == 'I005'),
                0
            )
            
            # 研发费用
            rd_expense = next(
                (item['amount'] for item in items if item['item_code'] == 'I006'),
                0
            )
            
            # 经营类信用减值损失
            credit_impairment = next(
                (item['amount'] for item in items if item['item_code'] == 'I007'),
                0
            )
            
            # 经营类资产减值损失
            asset_impairment = next(
                (item['amount'] for item in items if item['item_code'] == 'I008'),
                0
            )
            
            # 资产处置收益
            asset_disposal_income = next(
                (item['amount'] for item in items if item['item_code'] == 'I009'),
                0
            )
            
            # 其他经营类收益
            other_operating_income = next(
                (item['amount'] for item in items if item['item_code'] == 'I010'),
                0
            )
            
            # 投资收益
            investment_income = next(
                (item['amount'] for item in items if item['item_code'] == 'I012'),
                0
            )
            
            # 利息费用
            interest_expense = next(
                (item['amount'] for item in items if item['item_code'] == 'I023'),
                0
            )
            
            # 所得税费用
            income_tax = next(
                (item['amount'] for item in items if item['item_code'] == 'I026'),
                0
            )
            
            # 计算步骤利润
            # 经营利润 = 经营收入 - 经营成本 - 税金及附加 - 销售费用 - 管理费用 - 研发费用 - 经营类信用减值损失 - 经营类资产减值损失 + 资产处置收益 + 其他经营类收益
            operating_profit = operating_revenue - operating_cost - tax - sales_expense - admin_expense - rd_expense - credit_impairment - asset_impairment + asset_disposal_income + other_operating_income
            
            # 经营及投资利润 = 经营利润 + 投资收益
            operating_investment_profit = operating_profit + investment_income
            
            # 利润总额 = 经营及投资利润 - 利息费用
            total_profit = operating_investment_profit - interest_expense
            
            # 净利润 = 利润总额 - 所得税费用
            net_profit = total_profit - income_tax
            
            # 更新小计和总计行的金额
            for item in items:
                if item['item_code'] == 'I011':
                    # 经营利润
                    item['amount'] = operating_profit
                    item['prev_amount'] = 0  # 需要根据上期数据计算
                elif item['item_code'] == 'I021':
                    # 经营及投资利润
                    item['amount'] = operating_investment_profit
                    item['prev_amount'] = 0
                elif item['item_code'] == 'I025':
                    # 利润总额
                    item['amount'] = total_profit
                    item['prev_amount'] = 0
                elif item['item_code'] == 'I027':
                    # 持续经营净利润
                    item['amount'] = net_profit
                    item['prev_amount'] = 0
                elif item['item_code'] == 'I029':
                    # 净利润
                    item['amount'] = net_profit
                    item['prev_amount'] = 0
            
            return {
                'period': period,
                'items': items,
                'operating_revenue': operating_revenue,
                'operating_cost': operating_cost,
                'operating_profit': operating_profit,
                'operating_investment_profit': operating_investment_profit,
                'total_profit': total_profit,
                'net_profit': net_profit
            }