"""
数据加载模块
支持CSV和JSON格式的科室数据加载
"""

import pandas as pd
import json
from pathlib import Path
from typing import Optional, Dict, Any


def load_departments_csv(file_path: str) -> pd.DataFrame:
    """
    从CSV文件加载科室数据

    支持字段：
    - dept_name: 科室名称
    - beds: 床位数
    - senior_staff_ratio: 高级职称占比
    - cmi: 病例组合指数
    - total_revenue: 总收入
    - drug_ratio: 药品占比
    - avg_stay_days: 平均住院日

    Args:
        file_path: CSV文件路径

    Returns:
        科室数据DataFrame
    """
    df = pd.read_csv(file_path)

    # 验证必需字段
    required_fields = ['dept_name', 'beds', 'senior_staff_ratio', 'cmi',
                        'total_revenue', 'drug_ratio', 'avg_stay_days']
    missing_fields = [f for f in required_fields if f not in df.columns]
    if missing_fields:
        raise ValueError(f"缺少必需字段: {missing_fields}")

    # 类型转换
    numeric_fields = ['beds', 'senior_staff_ratio', 'cmi', 'total_revenue',
                      'drug_ratio', 'avg_stay_days']
    for field in numeric_fields:
        if field in df.columns:
            df[field] = pd.to_numeric(df[field], errors='coerce')

    return df


def load_departments_json(file_path: str) -> pd.DataFrame:
    """
    从JSON文件加载科室数据

    JSON格式：
    {
        "departments": [
            {"dept_name": "消化内科", "beds": 50, ...},
            ...
        ]
    }

    Args:
        file_path: JSON文件路径

    Returns:
        科室数据DataFrame
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    if isinstance(data, dict) and 'departments' in data:
        df = pd.DataFrame(data['departments'])
    elif isinstance(data, list):
        df = pd.DataFrame(data)
    else:
        raise ValueError("JSON格式不正确，应包含 'departments' 字段或为数组格式")

    # 验证必需字段
    required_fields = ['dept_name', 'beds', 'senior_staff_ratio', 'cmi',
                        'total_revenue', 'drug_ratio', 'avg_stay_days']
    missing_fields = [f for f in required_fields if f not in df.columns]
    if missing_fields:
        raise ValueError(f"缺少必需字段: {missing_fields}")

    # 类型转换
    numeric_fields = ['beds', 'senior_staff_ratio', 'cmi', 'total_revenue',
                      'drug_ratio', 'avg_stay_days']
    for field in numeric_fields:
        if field in df.columns:
            df[field] = pd.to_numeric(df[field], errors='coerce')

    return df


def load_departments(file_path: str) -> pd.DataFrame:
    """
    自动识别格式加载科室数据

    根据文件扩展名自动选择CSV或JSON加载器

    Args:
        file_path: 数据文件路径

    Returns:
        科室数据DataFrame
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == '.csv':
        return load_departments_csv(file_path)
    elif suffix == '.json':
        return load_departments_json(file_path)
    else:
        raise ValueError(f"不支持的文件格式: {suffix}，仅支持 .csv 和 .json")


def load_additional_fields(df: pd.DataFrame, json_path: Optional[str] = None) -> pd.DataFrame:
    """
    加载额外字段（如门诊量、手术量等）

    Args:
        df: 基础DataFrame
        json_path: 包含额外字段的JSON文件路径

    Returns:
        合并后的DataFrame
    """
    if json_path is None:
        return df

    with open(json_path, 'r', encoding='utf-8') as f:
        extra_data = json.load(f)

    if isinstance(extra_data, dict) and 'departments' in extra_data:
        extra_df = pd.DataFrame(extra_data['departments'])
    elif isinstance(extra_data, list):
        extra_df = pd.DataFrame(extra_data)
    else:
        return df

    # 按dept_name合并
    if 'dept_name' in extra_df.columns:
        df = df.merge(extra_df, on='dept_name', how='left')

    return df