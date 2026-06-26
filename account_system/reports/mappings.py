"""
报表项目映射配置加载器

负责加载和管理报表项目与科目的映射关系
"""

import json
import os
from typing import List, Dict, Any


class ReportMappingConfig:
    """报表项目映射配置"""
    
    def __init__(self, standard: str = None):
        """
        初始化报表映射配置
        
        Args:
            standard: 准则类型，'enterprise'、'small_enterprise'、'nonprofit'
                     如果为None，则自动检测准则类型
        """
        self.data_dir = os.path.join(os.path.dirname(__file__), '..', 'data')
        self._standard = standard
        self._balance_sheet_mappings = None
        self._income_statement_mappings = None
    
    def _detect_standard(self) -> str:
        """
        自动检测准则类型
        
        Returns:
            准则类型
        """
        # 导入database模块
        from database import AccountRepository
        
        return AccountRepository.detect_accounting_standard()
    
    def _get_standard(self) -> str:
        """
        获取准则类型
        
        Returns:
            准则类型
        """
        if self._standard is None:
            self._standard = self._detect_standard()
        return self._standard
    
    def _get_mapping_filename(self, report_type: str) -> str:
        """
        根据准则类型和报表类型获取映射文件名
        
        Args:
            report_type: 报表类型，'balance_sheet' 或 'income_statement'
        
        Returns:
            映射文件名
        """
        standard = self._get_standard()
        
        if standard == 'small_enterprise':
            if report_type == 'balance_sheet':
                return 'small_enterprise_balance_sheet_mappings.json'
            elif report_type == 'income_statement':
                return 'small_enterprise_income_statement_mappings.json'
        elif standard == 'nonprofit':
            # 非盈利组织使用专用配置
            if report_type == 'balance_sheet':
                return 'nonprofit_balance_sheet_mappings.json'
            elif report_type == 'income_statement':
                return 'nonprofit_activity_statement_mappings.json'
        else:
            # 企业会计准则
            if report_type == 'balance_sheet':
                return 'balance_sheet_mappings.json'
            elif report_type == 'income_statement':
                return 'income_statement_mappings.json'
        
        # 默认返回企业准则配置
        if report_type == 'balance_sheet':
            return 'balance_sheet_mappings.json'
        elif report_type == 'income_statement':
            return 'income_statement_mappings.json'
    
    def _load_json_file(self, filename: str) -> Dict[str, Any]:
        """
        加载 JSON 配置文件
        
        Args:
            filename: 文件名
        
        Returns:
            配置数据字典
        """
        filepath = os.path.join(self.data_dir, filename)
        if not os.path.exists(filepath):
            return {'items': []}
        
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def get_balance_sheet_mappings(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        获取资产负债表映射配置
        
        Returns:
            映射配置字典，包含 assets, liabilities, equity/net_assets 列表
        """
        if self._balance_sheet_mappings is None:
            filename = self._get_mapping_filename('balance_sheet')
            data = self._load_json_file(filename)
            items = data.get('items', [])
            
            # 分类
            assets = [item for item in items if item['item_code'].startswith('A')]
            liabilities = [item for item in items if item['item_code'].startswith('L')]
            
            # 根据准则类型判断权益/净资产
            standard = self._get_standard()
            if standard == 'nonprofit':
                # 非盈利组织使用净资产
                equity = [item for item in items if item['item_code'].startswith('N')]
            else:
                # 企业和小企业使用所有者权益
                equity = [item for item in items if item['item_code'].startswith('E')]
            
            self._balance_sheet_mappings = {
                'assets': assets,
                'liabilities': liabilities,
                'equity': equity
            }
        
        return self._balance_sheet_mappings
    
    def get_income_statement_mappings(self) -> List[Dict[str, Any]]:
        """
        获取利润表映射配置
        
        Returns:
            映射配置列表
        """
        if self._income_statement_mappings is None:
            filename = self._get_mapping_filename('income_statement')
            data = self._load_json_file(filename)
            self._income_statement_mappings = data.get('items', [])
        
        return self._income_statement_mappings