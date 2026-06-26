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