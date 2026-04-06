"""
多因素修正评分引擎
实现规模系数、人才结构系数、CMI系数的计算，以及综合修正分和公平评分
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from .config import Config, ScoringWeights


def compute_规模系数(departments: pd.DataFrame, config: Optional[Config] = None) -> pd.Series:
    """
    计算规模系数

    公式: log(科室床位/全院平均床位)，标准化到0.5-1.5范围

    Args:
        departments: 科室数据DataFrame
        config: 配置对象

    Returns:
        各科室的规模系数Series
    """
    if config is None:
        scale_min, scale_max = 0.5, 1.5
    else:
        scale_min, scale_max = config.scale_min, config.scale_max

    beds = departments['beds']
    avg_beds = beds.mean()

    if avg_beds == 0:
        return pd.Series(1.0, index=departments.index)

    # log(科室床位/全院平均床位)
    ratio = beds / avg_beds
    log_ratio = np.log(ratio)

    # 标准化到0.5-1.5范围
    # log_ratio均值为0（因为ratio的均值是1），标准差因数据而异
    # 使用tanh压缩到指定范围
    # tanh将(-∞,∞)映射到(-1,1)，再缩放到(scale_min, scale_max)
    raw_coef = np.tanh(log_ratio / 2)  # 除以2使变化更平缓
    scale_coef = (raw_coef + 1) / 2 * (scale_max - scale_min) + scale_min

    return pd.Series(scale_coef, index=departments.index)


def compute_人才结构系数(departments: pd.DataFrame, config: Optional[Config] = None) -> pd.Series:
    """
    计算人才结构系数

    公式: 高级职称占比 / 全院均值，标准化到0.5-1.5范围

    Args:
        departments: 科室数据DataFrame
        config: 配置对象

    Returns:
        各科室的人才结构系数Series
    """
    if config is None:
        talent_min, talent_max = 0.5, 1.5
    else:
        talent_min, talent_max = config.talent_min, config.talent_max

    senior_ratio = departments['senior_staff_ratio']
    avg_senior_ratio = senior_ratio.mean()

    if avg_senior_ratio == 0:
        return pd.Series(1.0, index=departments.index)

    # 高级职称占比 / 全院均值
    ratio = senior_ratio / avg_senior_ratio

    # 标准化到0.5-1.5范围
    # 使用tanh压缩
    raw_coef = np.tanh((ratio - 1) / 0.5)  # 以1为中心，0.5为标准差
    talent_coef = (raw_coef + 1) / 2 * (talent_max - talent_min) + talent_min

    return pd.Series(talent_coef, index=departments.index)


def compute_CMI系数(departments: pd.DataFrame, config: Optional[Config] = None) -> pd.Series:
    """
    计算CMI系数

    公式: (科室CMI/科室床位) / (全院CMI/全院床位)，即单位床位CMI的比值
    标准化到0.5-1.5范围

    Args:
        departments: 科室数据DataFrame
        config: 配置对象

    Returns:
        各科室的CMI系数Series
    """
    if config is None:
        cmi_min, cmi_max = 0.5, 1.5
    else:
        cmi_min, cmi_max = config.cmi_min, config.cmi_max

    cmi = departments['cmi']
    beds = departments['beds']

    # 单位床位CMI
    cmi_per_bed = cmi / beds

    # 全院单位床位CMI
    total_cmi_per_bed = cmi.sum() / beds.sum() if beds.sum() > 0 else 0

    if total_cmi_per_bed == 0:
        return pd.Series(1.0, index=departments.index)

    # 比值
    ratio = cmi_per_bed / total_cmi_per_bed

    # 标准化到0.5-1.5范围
    raw_coef = np.tanh((ratio - 1) / 0.5)
    cmi_coef = (raw_coef + 1) / 2 * (cmi_max - cmi_min) + cmi_min

    return pd.Series(cmi_coef, index=departments.index)


def compute_综合修正分(
    departments: pd.DataFrame,
    config: Optional[Config] = None
) -> pd.Series:
    """
    计算综合修正分

    加权组合规模系数、人才结构系数、CMI系数

    Args:
        departments: 科室数据DataFrame
        config: 配置对象

    Returns:
        各科室的综合修正分Series
    """
    if config is None:
        weights = ScoringWeights()
    else:
        weights = config.weights

    scale_coef = compute_规模系数(departments, config)
    talent_coef = compute_人才结构系数(departments, config)
    cmi_coef = compute_CMI系数(departments, config)

    # 加权组合
    composite_score = (
        scale_coef * weights.scale_weight +
        talent_coef * weights.talent_weight +
        cmi_coef * weights.cmi_weight
    )

    return pd.Series(composite_score, index=departments.index)


def compute_fair_score(
    departments: pd.DataFrame,
    raw_scores: pd.Series,
    config: Optional[Config] = None
) -> pd.Series:
    """
    计算公平评分

    公式: 原始分 × 综合修正分

    Args:
        departments: 科室数据DataFrame
        raw_scores: 原始评分Series
        config: 配置对象

    Returns:
        各科室的公平评分Series
    """
    composite_score = compute_综合修正分(departments, config)
    fair_scores = raw_scores * composite_score
    return pd.Series(fair_scores, index=departments.index)


def get_coefficients_dict(
    departments: pd.DataFrame,
    config: Optional[Config] = None
) -> Dict[str, pd.Series]:
    """
    获取所有系数字典

    Args:
        departments: 科室数据DataFrame
        config: 配置对象

    Returns:
        包含所有系数的字典
    """
    return {
        '规模系数': compute_规模系数(departments, config),
        '人才结构系数': compute_人才结构系数(departments, config),
        'CMI系数': compute_CMI系数(departments, config),
        '综合修正分': compute_综合修正分(departments, config)
    }


def add_scores_to_dataframe(
    departments: pd.DataFrame,
    raw_score_field: str = 'total_revenue',
    config: Optional[Config] = None
) -> pd.DataFrame:
    """
    将所有评分添加到DataFrame

    Args:
        departments: 科室数据DataFrame
        raw_score_field: 原始分数字段名
        config: 配置对象

    Returns:
        添加了所有系数的DataFrame
    """
    df = departments.copy()

    # 添加各系数
    df['规模系数'] = compute_规模系数(df, config)
    df['人才结构系数'] = compute_人才结构系数(df, config)
    df['CMI系数'] = compute_CMI系数(df, config)
    df['综合修正分'] = compute_综合修正分(df, config)

    # 添加公平评分
    raw_scores = df[raw_score_field]
    df['原始分'] = raw_scores
    df['公平评分'] = compute_fair_score(df, raw_scores, config)

    return df