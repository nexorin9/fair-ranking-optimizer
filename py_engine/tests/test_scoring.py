"""
评分引擎测试用例
"""

import pytest
import pandas as pd
import numpy as np
from py_engine.scoring import (
    compute_规模系数,
    compute_人才结构系数,
    compute_CMI系数,
    compute_综合修正分,
    compute_fair_score,
    get_coefficients_dict,
    add_scores_to_dataframe
)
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


class Test规模系数:
    """规模系数测试"""

    def test_compute_规模系数_basic(self, sample_departments, default_config):
        """测试基本计算"""
        result = compute_规模系数(sample_departments, default_config)

        assert len(result) == len(sample_departments)
        assert all(result >= default_config.scale_min)
        assert all(result <= default_config.scale_max)

    def test_compute_规模系数_equal_beds(self):
        """测试床位数相等时系数应为1"""
        data = {
            'beds': [50, 50, 50],
        }
        df = pd.DataFrame(data)
        result = compute_规模系数(df)

        # 床位数相等的科室，系数应该接近1
        assert all(np.isclose(result, 1.0, atol=0.1))

    def test_compute_规模系数_range(self, sample_departments, default_config):
        """测试系数在指定范围内"""
        result = compute_规模系数(sample_departments, default_config)

        # 规模系数应在0.5-1.5范围内
        assert result.min() >= 0.5
        assert result.max() <= 1.5


class Test人才结构系数:
    """人才结构系数测试"""

    def test_compute_人才结构系数_basic(self, sample_departments, default_config):
        """测试基本计算"""
        result = compute_人才结构系数(sample_departments, default_config)

        assert len(result) == len(sample_departments)
        assert all(result >= default_config.talent_min)
        assert all(result <= default_config.talent_max)

    def test_compute_人才结构系数_equal_ratios(self):
        """测试高级职称占比相等时系数应为1"""
        data = {
            'senior_staff_ratio': [0.4, 0.4, 0.4],
        }
        df = pd.DataFrame(data)
        result = compute_人才结构系数(df)

        # 占比相等的科室，系数应该接近1
        assert all(np.isclose(result, 1.0, atol=0.1))


class TestCMI系数:
    """CMI系数测试"""

    def test_compute_CMI系数_basic(self, sample_departments, default_config):
        """测试基本计算"""
        result = compute_CMI系数(sample_departments, default_config)

        assert len(result) == len(sample_departments)
        assert all(result >= default_config.cmi_min)
        assert all(result <= default_config.cmi_max)

    def test_compute_CMI系数_proportional_cmi(self):
        """测试CMI与床位成比例时系数接近1"""
        data = {
            'cmi': [1.0, 2.0, 3.0],
            'beds': [10, 20, 30],  # CMI/床位 比值相同
        }
        df = pd.DataFrame(data)
        result = compute_CMI系数(df)

        # CMI/床位比值相同时，系数应该接近1
        assert all(np.isclose(result, 1.0, atol=0.1))


class Test综合修正分:
    """综合修正分测试"""

    def test_compute_综合修正分_basic(self, sample_departments, default_config):
        """测试基本计算"""
        result = compute_综合修正分(sample_departments, default_config)

        assert len(result) == len(sample_departments)
        # 综合修正分应该是三个系数的加权平均，应在0.5-1.5范围内
        assert result.min() >= 0.5
        assert result.max() <= 1.5

    def test_compute_综合修正分_weights_sum(self, sample_departments):
        """测试权重和为1时的计算"""
        weights = ScoringWeights(scale_weight=0.33, talent_weight=0.33, cmi_weight=0.34)
        config = Config(weights=weights)

        scale = compute_规模系数(sample_departments, config)
        talent = compute_人才结构系数(sample_departments, config)
        cmi = compute_CMI系数(sample_departments, config)

        result = compute_综合修正分(sample_departments, config)

        expected = scale * 0.33 + talent * 0.33 + cmi * 0.34
        np.testing.assert_array_almost_equal(result.values, expected.values, decimal=5)


class Test公平评分:
    """公平评分测试"""

    def test_compute_fair_score_basic(self, sample_departments, default_config):
        """测试基本计算"""
        raw_scores = sample_departments['total_revenue']
        result = compute_fair_score(sample_departments, raw_scores, default_config)

        assert len(result) == len(sample_departments)
        # 公平评分 = 原始分 × 综合修正分
        composite = compute_综合修正分(sample_departments, default_config)
        expected = raw_scores * composite
        np.testing.assert_array_almost_equal(result.values, expected.values, decimal=2)

    def test_compute_fair_score_with_zero_score(self, sample_departments, default_config):
        """测试零分科室"""
        raw_scores = pd.Series([0, 100, 200])
        df = sample_departments.head(3).copy()
        result = compute_fair_score(df, raw_scores, default_config)

        assert result.iloc[0] == 0  # 零分科室公平评分仍为0


class Test辅助函数:
    """辅助函数测试"""

    def test_get_coefficients_dict(self, sample_departments, default_config):
        """测试获取所有系数"""
        result = get_coefficients_dict(sample_departments, default_config)

        assert '规模系数' in result
        assert '人才结构系数' in result
        assert 'CMI系数' in result
        assert '综合修正分' in result

    def test_add_scores_to_dataframe(self, sample_departments, default_config):
        """测试添加评分到DataFrame"""
        result = add_scores_to_dataframe(sample_departments, 'total_revenue', default_config)

        assert '规模系数' in result.columns
        assert '人才结构系数' in result.columns
        assert 'CMI系数' in result.columns
        assert '综合修正分' in result.columns
        assert '原始分' in result.columns
        assert '公平评分' in result.columns


class Test边界情况:
    """边界情况测试"""

    def test_single_department(self, default_config):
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

        scale = compute_规模系数(df, default_config)
        talent = compute_人才结构系数(df, default_config)
        cmi = compute_CMI系数(df, default_config)
        composite = compute_综合修正分(df, default_config)

        # 单个科室时，各系数应接近1
        assert np.isclose(scale.iloc[0], 1.0, atol=0.1)
        assert np.isclose(talent.iloc[0], 1.0, atol=0.1)
        assert np.isclose(cmi.iloc[0], 1.0, atol=0.1)
        assert np.isclose(composite.iloc[0], 1.0, atol=0.1)

    def test_zero_beds(self, default_config):
        """测试零床位"""
        data = {
            'dept_name': ['测试科'],
            'beds': [0],
            'senior_staff_ratio': [0.4],
            'cmi': [1.0],
        }
        df = pd.DataFrame(data)

        # 不应抛出异常
        result = compute_规模系数(df, default_config)
        assert result.iloc[0] == 1.0  # 零床位时返回默认值1.0

    def test_zero_cmi(self, default_config):
        """测试零CMI"""
        data = {
            'cmi': [0],
            'beds': [50],
        }
        df = pd.DataFrame(data)

        # 不应抛出异常
        result = compute_CMI系数(df, default_config)
        assert result.iloc[0] == 1.0  # 零CMI时返回默认值1.0