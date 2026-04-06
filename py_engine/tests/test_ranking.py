"""
排名引擎测试用例
"""

import pytest
import pandas as pd
import numpy as np
from py_engine.ranking import (
    compute_ranking,
    compute_rank_change,
    identify_benchmark,
    get_all_benchmarks,
    build_ranking_output,
    get_department_comparison
)
from py_engine.scoring import compute_fair_score, add_scores_to_dataframe
from py_engine.config import Config, ScoringWeights


@pytest.fixture
def sample_departments():
    """创建模拟科室数据"""
    data = {
        'dept_name': ['消化内科', '心内科', '骨科', '儿科', '重症医学科'],
        'beds': [50, 60, 80, 30, 20],
        'senior_staff_ratio': [0.4, 0.5, 0.35, 0.25, 0.55],
        'cmi': [1.2, 1.5, 2.0, 0.8, 3.5],
        'total_revenue': [5000000, 6000000, 8000000, 2000000, 4000000],
        'drug_ratio': [0.3, 0.28, 0.25, 0.35, 0.2],
        'avg_stay_days': [8, 7, 10, 5, 15]
    }
    return pd.DataFrame(data)


@pytest.fixture
def default_config():
    """创建默认配置"""
    return Config(weights=ScoringWeights())


@pytest.fixture
def departments_with_scores(sample_departments, default_config):
    """添加了评分的科室数据"""
    return add_scores_to_dataframe(sample_departments, 'total_revenue', default_config)


class TestComputeRanking:
    """排名计算测试"""

    def test_compute_ranking_basic(self, departments_with_scores):
        """测试基本排名计算"""
        scores = departments_with_scores['公平评分']
        result = compute_ranking(departments_with_scores, scores)

        assert 'rank' in result.columns
        assert len(result) == len(departments_with_scores)
        # 排名应该是连续的
        assert list(result['rank']) == list(range(1, len(result) + 1))

    def test_compute_ranking_sorted(self, departments_with_scores):
        """测试排名按分数降序排列"""
        scores = departments_with_scores['公平评分']
        result = compute_ranking(departments_with_scores, scores)

        # 分数应该递减
        scores_list = result['公平评分'].tolist()
        assert scores_list == sorted(scores_list, reverse=True)

    def test_compute_ranking_ascending(self, departments_with_scores):
        """测试升序排列"""
        scores = departments_with_scores['公平评分']
        result = compute_ranking(departments_with_scores, scores, ascending=True)

        # 分数应该递增
        scores_list = result['公平评分'].tolist()
        assert scores_list == sorted(scores_list)


class TestComputeRankChange:
    """排名变化计算测试"""

    def test_compute_rank_change_basic(self, departments_with_scores):
        """测试基本排名变化计算"""
        df = departments_with_scores.copy()
        df['原始排名'] = [2, 1, 3, 5, 4]  # 假设的原始排名
        df['修正后排名'] = [1, 2, 3, 5, 4]  # 假设的修正后排名

        result = compute_rank_change(df)

        assert '排名变化' in result.columns
        assert result['排名变化'].tolist() == [1, -1, 0, 0, 0]

    def test_compute_rank_change_no_change(self):
        """测试无排名变化"""
        data = {
            'dept_name': ['科A', '科B'],
            '原始排名': [1, 2],
            '修正后排名': [1, 2]
        }
        df = pd.DataFrame(data)
        result = compute_rank_change(df)

        assert all(result['排名变化'] == 0)


class TestIdentifyBenchmark:
    """标杆科室识别测试"""

    def test_identify_benchmark_higher_is_better(self, sample_departments):
        """测试越高越好的指标"""
        result = identify_benchmark(sample_departments, 'beds', higher_is_better=True)

        assert result is not None
        assert result['dept_name'] == '骨科'  # 80张床最多
        assert result['value'] == 80

    def test_identify_benchmark_lower_is_better(self, sample_departments):
        """测试越低越好的指标"""
        result = identify_benchmark(sample_departments, 'avg_stay_days', higher_is_better=False)

        assert result is not None
        assert result['dept_name'] == '儿科'  # 5天最短
        assert result['value'] == 5

    def test_identify_benchmark_missing_column(self, sample_departments):
        """测试不存在的列"""
        result = identify_benchmark(sample_departments, 'non_existent_column', higher_is_better=True)

        assert result is None

    def test_identify_benchmark_empty_df(self):
        """测试空DataFrame"""
        df = pd.DataFrame(columns=['dept_name', 'beds'])
        result = identify_benchmark(df, 'beds', higher_is_better=True)

        assert result is None


class TestGetAllBenchmarks:
    """全维度标杆测试"""

    def test_get_all_benchmarks_basic(self, sample_departments):
        """测试获取所有标杆"""
        result = get_all_benchmarks(sample_departments)

        assert 'beds' in result
        assert 'senior_staff_ratio' in result
        assert 'cmi' in result

    def test_get_all_benchmarks_values(self, sample_departments):
        """测试标杆值有效"""
        result = get_all_benchmarks(sample_departments)

        # 各标杆应该有 dept_name 和 value
        for key, bench in result.items():
            if bench is not None:
                assert 'dept_name' in bench
                assert 'value' in bench

    def test_get_all_benchmarks_with_scores(self, departments_with_scores):
        """测试带评分数据的标杆"""
        result = get_all_benchmarks(departments_with_scores)

        # 应该有综合修正分和公平评分标杆
        assert '综合修正分' in result
        assert '公平评分' in result


class TestBuildRankingOutput:
    """排名输出构建测试"""

    def test_build_ranking_output_columns(self, sample_departments, default_config):
        """测试输出包含所有必需列"""
        raw_scores = sample_departments['total_revenue']
        fair_scores = compute_fair_score(sample_departments, raw_scores, default_config)

        result = build_ranking_output(sample_departments, raw_scores, fair_scores)

        required_columns = ['dept_name', 'raw_score', 'fair_score', 'raw_rank', 'fair_rank', 'rank_change', 'is_benchmark']
        for col in required_columns:
            assert col in result.columns

    def test_build_ranking_output_rank_range(self, sample_departments, default_config):
        """测试排名范围正确"""
        raw_scores = sample_departments['total_revenue']
        fair_scores = compute_fair_score(sample_departments, raw_scores, default_config)

        result = build_ranking_output(sample_departments, raw_scores, fair_scores)

        assert result['raw_rank'].min() == 1
        assert result['raw_rank'].max() == len(sample_departments)
        assert result['fair_rank'].min() == 1
        assert result['fair_rank'].max() == len(sample_departments)

    def test_build_ranking_output_benchmark_flag(self, sample_departments, default_config):
        """测试标杆标记"""
        raw_scores = sample_departments['total_revenue']
        fair_scores = compute_fair_score(sample_departments, raw_scores, default_config)

        result = build_ranking_output(sample_departments, raw_scores, fair_scores)

        # 至少应该有一个标杆科室
        assert result['is_benchmark'].any()


class TestGetDepartmentComparison:
    """科室对比测试"""

    def test_get_department_comparison_basic(self, sample_departments, default_config):
        """测试基本对比功能"""
        raw_scores = sample_departments['total_revenue']
        fair_scores = compute_fair_score(sample_departments, raw_scores, default_config)
        ranking_result = build_ranking_output(sample_departments, raw_scores, fair_scores)
        benchmarks = get_all_benchmarks(sample_departments)

        result = get_department_comparison('骨科', ranking_result, sample_departments, benchmarks)

        assert result['dept_name'] == '骨科'
        assert 'raw_score' in result
        assert 'fair_score' in result
        assert 'metrics' in result

    def test_get_department_comparison_not_found(self, sample_departments, default_config):
        """测试不存在的科室"""
        raw_scores = sample_departments['total_revenue']
        fair_scores = compute_fair_score(sample_departments, raw_scores, default_config)
        ranking_result = build_ranking_output(sample_departments, raw_scores, fair_scores)
        benchmarks = get_all_benchmarks(sample_departments)

        result = get_department_comparison('不存在的科室', ranking_result, sample_departments, benchmarks)

        assert result == {}


class Test边界情况:
    """边界情况测试"""

    def test_single_department_ranking(self, default_config):
        """测试单个科室"""
        data = {
            'dept_name': ['测试科'],
            'beds': [50],
            'senior_staff_ratio': [0.4],
            'cmi': [1.0],
            'total_revenue': [100000],
            'drug_ratio': [0.3],
            'avg_stay_days': [7]
        }
        df = pd.DataFrame(data)

        raw_scores = df['total_revenue']
        fair_scores = compute_fair_score(df, raw_scores, default_config)
        result = build_ranking_output(df, raw_scores, fair_scores)

        assert len(result) == 1
        assert result.iloc[0]['raw_rank'] == 1
        assert result.iloc[0]['fair_rank'] == 1
        assert result.iloc[0]['rank_change'] == 0

    def test_all_same_scores(self):
        """测试分数全相同的情况"""
        data = {
            'dept_name': ['科A', '科B', '科C'],
            'beds': [50, 50, 50],
            'senior_staff_ratio': [0.4, 0.4, 0.4],
            'cmi': [1.0, 1.0, 1.0],
            'total_revenue': [100, 100, 100],
            'drug_ratio': [0.3, 0.3, 0.3],
            'avg_stay_days': [7, 7, 7]
        }
        df = pd.DataFrame(data)

        scores = df['total_revenue']
        result = compute_ranking(df, scores)

        # 排名仍应该是1, 2, 3
        assert list(result['rank']) == [1, 2, 3]
