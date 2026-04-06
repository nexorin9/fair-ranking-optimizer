"""
排名与标杆分析引擎
实现排名计算、排名变化分析、标杆科室识别
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Any
from .scoring import compute_fair_score, compute_综合修正分


def compute_ranking(
    departments: pd.DataFrame,
    scores: pd.Series,
    ascending: bool = False
) -> pd.DataFrame:
    """
    计算排名

    按分数降序排列，返回包含排名的DataFrame

    Args:
        departments: 科室数据DataFrame
        scores: 分数Series
        ascending: 是否升序（默认 False，即分数高排名靠前）

    Returns:
        按分数排序后的DataFrame，新增 rank 列
    """
    df = departments.copy()
    df['_score'] = scores.values

    # 按分数排序
    df = df.sort_values('_score', ascending=ascending)
    df['rank'] = range(1, len(df) + 1)

    # 删除临时列
    df.drop('_score', axis=1, inplace=True)

    return df


def compute_rank_change(departments: pd.DataFrame) -> pd.DataFrame:
    """
    计算每个科室的原始排名与修正后排名差值

    差值 = 原始排名 - 修正后排名
    正数表示排名上升，负数表示排名下降

    Args:
        departments: 科室数据DataFrame，需包含 '原始排名' 和 '修正后排名' 列

    Returns:
        添加了 '排名变化' 列的DataFrame
    """
    df = departments.copy()
    df['排名变化'] = df['原始排名'] - df['修正后排名']
    return df


def identify_benchmark(
    departments: pd.DataFrame,
    metric: str,
    higher_is_better: bool = True
) -> Optional[Dict[str, Any]]:
    """
    返回某指标最优科室

    Args:
        departments: 科室数据DataFrame
        metric: 指标名称（列名）
        higher_is_better: True 表示越高越好，False 表示越低越好

    Returns:
        最优科室的信息字典，包含 dept_name 和 metric 值，若无数据返回 None
    """
    if metric not in departments.columns:
        return None

    if len(departments) == 0:
        return None

    df = departments.copy()

    if higher_is_better:
        best_idx = df[metric].idxmax()
    else:
        best_idx = df[metric].idxmin()

    best_row = df.loc[best_idx]

    # 确保value是原生Python类型
    raw_value = best_row[metric]
    if isinstance(raw_value, (np.integer, np.floating)):
        value = raw_value.item()
    else:
        value = raw_value

    return {
        'dept_name': str(best_row['dept_name']),
        'metric': metric,
        'value': value,
        'higher_is_better': higher_is_better
    }


def get_all_benchmarks(departments: pd.DataFrame) -> Dict[str, Dict[str, Any]]:
    """
    返回所有维度的标杆科室字典

    指标维度：
    - 规模系数: beds（床位数，越高越好）
    - 人才结构: senior_staff_ratio（高级职称占比，越高越好）
    - CMI: cmi（病例组合指数，越高越好）
    - 效率: CMI系数（computed，越高越好）
    - 公平评分: 公平评分（computed，越高越好）

    Args:
        departments: 科室数据DataFrame

    Returns:
        所有维度标杆科室的字典
    """
    benchmarks = {}

    # 床位规模标杆
    benchmarks['beds'] = identify_benchmark(departments, 'beds', higher_is_better=True)

    # 人才结构标杆
    benchmarks['senior_staff_ratio'] = identify_benchmark(
        departments, 'senior_staff_ratio', higher_is_better=True
    )

    # CMI标杆
    benchmarks['cmi'] = identify_benchmark(departments, 'cmi', higher_is_better=True)

    # 如果有综合修正分，计算各维度标杆
    if '综合修正分' in departments.columns:
        benchmarks['综合修正分'] = identify_benchmark(
            departments, '综合修正分', higher_is_better=True
        )

    # 如果有公平评分
    if '公平评分' in departments.columns:
        benchmarks['公平评分'] = identify_benchmark(
            departments, '公平评分', higher_is_better=True
        )

    return benchmarks


def build_ranking_output(
    departments: pd.DataFrame,
    raw_scores: pd.Series,
    fair_scores: pd.Series
) -> pd.DataFrame:
    """
    构建完整的排名输出结构

    包含：dept_name、raw_score、fair_score、raw_rank、fair_rank、rank_change、is_benchmark

    Args:
        departments: 科室数据DataFrame
        raw_scores: 原始分数Series
        fair_scores: 公平分数Series

    Returns:
        完整的排名结果DataFrame
    """
    df = departments.copy()

    # 添加原始分和公平分
    df['raw_score'] = raw_scores.values
    df['fair_score'] = fair_scores.values

    # 计算原始排名（按原始分降序）
    df_raw_rank = compute_ranking(df, df['raw_score'], ascending=False)
    raw_ranks = df_raw_rank['rank'].values

    # 计算公平排名（按公平分降序）
    df_fair_rank = compute_ranking(df, df['fair_score'], ascending=False)
    fair_ranks = df_fair_rank['rank'].values

    # 创建结果DataFrame（保持原始顺序）
    result = pd.DataFrame({
        'dept_name': df['dept_name'].values,
        'raw_score': df['raw_score'].values,
        'fair_score': df['fair_score'].values,
        'raw_rank': raw_ranks,
        'fair_rank': fair_ranks
    })

    # 计算排名变化
    result['rank_change'] = result['raw_rank'] - result['fair_rank']

    # 标记标杆科室（各维度最优的标记）
    benchmarks = get_all_benchmarks(df)
    benchmark_names = set()
    for bench in benchmarks.values():
        if bench is not None:
            benchmark_names.add(bench['dept_name'])

    result['is_benchmark'] = result['dept_name'].apply(lambda x: x in benchmark_names)

    return result


def get_department_comparison(
    dept_name: str,
    ranking_result: pd.DataFrame,
    departments: pd.DataFrame,
    benchmarks: Dict[str, Dict[str, Any]]
) -> Dict[str, Any]:
    """
    获取某科室与标杆科室的对比数据

    Args:
        dept_name: 科室名称
        ranking_result: 排名结果DataFrame
        departments: 原始科室数据
        benchmarks: 标杆科室字典

    Returns:
        对比数据字典
    """
    # 获取该科室的排名信息
    dept_rank = ranking_result[ranking_result['dept_name'] == dept_name]
    if len(dept_rank) == 0:
        return {}

    dept_rank = dept_rank.iloc[0]

    # 获取该科室的原始数据
    dept_data = departments[departments['dept_name'] == dept_name]
    if len(dept_data) == 0:
        return {}

    dept_data = dept_data.iloc[0]

    comparison = {
        'dept_name': dept_name,
        'raw_score': float(dept_rank['raw_score']),
        'fair_score': float(dept_rank['fair_score']),
        'raw_rank': int(dept_rank['raw_rank']),
        'fair_rank': int(dept_rank['fair_rank']),
        'rank_change': int(dept_rank['rank_change']),
        'is_benchmark': bool(dept_rank['is_benchmark']),
        'metrics': {}
    }

    # 各维度与标杆对比
    metric_mappings = [
        ('beds', '床位数', True),
        ('senior_staff_ratio', '高级职称占比', True),
        ('cmi', 'CMI', True),
    ]

    for metric_key, metric_name, higher_is_better in metric_mappings:
        if metric_key in dept_data.index:
            dept_value = float(dept_data[metric_key]) if pd.notna(dept_data[metric_key]) else 0.0
            bench = benchmarks.get(metric_key)

            if bench is not None and 'value' in bench:
                bench_value = float(bench['value']) if bench['value'] is not None else 0.0
                if bench_value != 0:
                    diff_pct = ((dept_value - bench_value) / bench_value) * 100
                else:
                    diff_pct = 0.0

                comparison['metrics'][metric_key] = {
                    'name': metric_name,
                    'dept_value': dept_value,
                    'bench_value': bench_value,
                    'diff_pct': round(float(diff_pct), 2),
                    'higher_is_better': higher_is_better
                }

    return comparison
