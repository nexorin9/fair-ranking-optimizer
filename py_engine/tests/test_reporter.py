"""
测试报告生成器模块
"""

import pytest
import json
import pandas as pd
import tempfile
import os
from pathlib import Path

from py_engine.reporter import (
    generate_ranking_json,
    generate_dept_report_html,
    generate_summary_text,
    generate_ranking_table_html
)


@pytest.fixture
def sample_departments():
    """示例科室数据"""
    data = {
        'dept_name': ['消化内科', '心内科', '神经内科', '骨科', '普外科'],
        'beds': [50, 60, 45, 80, 70],
        'senior_staff_ratio': [0.35, 0.40, 0.30, 0.38, 0.42],
        'cmi': [1.2, 1.5, 1.1, 1.3, 1.4],
        'total_revenue': [5000000, 6000000, 4500000, 8000000, 7000000],
        'drug_ratio': [0.35, 0.30, 0.38, 0.32, 0.33],
        'avg_stay_days': [7.5, 8.0, 6.5, 9.0, 8.5],
        'inpatient_count': [3000, 3500, 2800, 4000, 3800],
        'outpatient_count': [15000, 18000, 12000, 20000, 17500],
        'surgery_count': [500, 600, 300, 900, 750]
    }
    return pd.DataFrame(data)


@pytest.fixture
def sample_ranking_result():
    """示例排名结果"""
    data = {
        'dept_name': ['消化内科', '心内科', '神经内科', '骨科', '普外科'],
        'raw_score': [5000000, 6000000, 4500000, 8000000, 7000000],
        'fair_score': [5200000, 5800000, 4800000, 7500000, 6800000],
        'raw_rank': [3, 2, 5, 1, 4],
        'fair_rank': [4, 3, 5, 1, 2],
        'rank_change': [-1, -1, 0, 0, 2],
        'is_benchmark': [False, False, False, True, False]
    }
    return pd.DataFrame(data)


@pytest.fixture
def sample_benchmarks():
    """示例标杆数据"""
    return {
        'beds': {'dept_name': '骨科', 'value': 80.0, 'higher_is_better': True},
        'senior_staff_ratio': {'dept_name': '普外科', 'value': 0.42, 'higher_is_better': True},
        'cmi': {'dept_name': '心内科', 'value': 1.5, 'higher_is_better': True}
    }


class TestGenerateRankingJson:
    """测试generate_ranking_json函数"""

    def test_generate_ranking_json_basic(self, sample_departments, sample_ranking_result, sample_benchmarks):
        """测试基本JSON生成"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'ranking.json')
            generate_ranking_json(
                sample_departments,
                sample_ranking_result,
                sample_benchmarks,
                output_path,
                hospital_name="测试医院"
            )

            assert os.path.exists(output_path)

            with open(output_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            assert data['hospital_name'] == "测试医院"
            assert data['total_departments'] == 5
            assert len(data['departments']) == 5
            assert len(data['benchmarks']) == 3

    def test_generate_ranking_json_dept_fields(self, sample_departments, sample_ranking_result, sample_benchmarks):
        """测试科室字段完整性"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'ranking.json')
            generate_ranking_json(
                sample_departments,
                sample_ranking_result,
                sample_benchmarks,
                output_path
            )

            with open(output_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            dept = data['departments'][0]
            assert 'dept_name' in dept
            assert 'raw_score' in dept
            assert 'fair_score' in dept
            assert 'raw_rank' in dept
            assert 'fair_rank' in dept
            assert 'rank_change' in dept
            assert 'is_benchmark' in dept
            assert 'beds' in dept
            assert 'cmi' in dept


class TestGenerateDeptReportHtml:
    """测试generate_dept_report_html函数"""

    def test_generate_dept_report_html_basic(self, sample_benchmarks):
        """测试基本HTML生成"""
        dept_data = {
            'dept_name': '消化内科',
            'raw_rank': 3,
            'fair_rank': 4,
            'rank_change': -1,
            'fair_score': 5200000,
            'metrics': {
                'beds': {'name': '床位数', 'dept_value': 50, 'bench_value': 80, 'diff_pct': -37.5},
                'senior_staff_ratio': {'name': '高级职称占比', 'dept_value': 0.35, 'bench_value': 0.42, 'diff_pct': -16.67}
            }
        }

        benchmark_data = {
            'beds': {'value': 80, 'dept_name': '骨科'},
            'senior_staff_ratio': {'value': 0.42, 'dept_name': '普外科'}
        }

        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'report.html')
            generate_dept_report_html(
                dept_data,
                benchmark_data,
                'nonexistent_template.html',
                output_path,
                hospital_name="测试医院"
            )

            assert os.path.exists(output_path)

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()

            assert '消化内科' in content
            assert '测试医院' in content
            assert '第3名' in content
            assert '第4名' in content


class TestGenerateSummaryText:
    """测试generate_summary_text函数"""

    def test_generate_summary_text_basic(self, sample_departments, sample_ranking_result, sample_benchmarks):
        """测试基本摘要生成"""
        summary = generate_summary_text(
            sample_departments,
            sample_ranking_result,
            sample_benchmarks
        )

        assert '科室绩效公平排名摘要' in summary
        assert '标杆科室' in summary
        assert '骨科' in summary
        assert '普外科' in summary
        assert '排名变化最大科室' in summary

    def test_generate_summary_text_contains_ranks(self, sample_departments, sample_ranking_result, sample_benchmarks):
        """测试摘要包含排名信息"""
        summary = generate_summary_text(
            sample_departments,
            sample_ranking_result,
            sample_benchmarks
        )

        assert '第1名' in summary or '第2名' in summary or '第3名' in summary


class TestGenerateRankingTableHtml:
    """测试generate_ranking_table_html函数"""

    def test_generate_ranking_table_html_basic(self, sample_departments, sample_ranking_result, sample_benchmarks):
        """测试基本排名表格HTML生成"""
        with tempfile.TemporaryDirectory() as tmpdir:
            output_path = os.path.join(tmpdir, 'ranking_table.html')
            generate_ranking_table_html(
                sample_ranking_result,
                sample_departments,
                sample_benchmarks,
                output_path,
                hospital_name="测试医院"
            )

            assert os.path.exists(output_path)

            with open(output_path, 'r', encoding='utf-8') as f:
                content = f.read()

            assert '测试医院' in content
            assert '消化内科' in content
            assert '心内科' in content
            assert '骨科' in content
            assert 'fair_rank' in content or '排名' in content
            # 验证Chart.js引入
            assert 'chart.js' in content.lower() or 'Chart' in content


class TestReporterIntegration:
    """测试报告生成器集成"""

    def test_all_outputs_can_be_generated(self, sample_departments, sample_ranking_result, sample_benchmarks):
        """测试可以同时生成所有类型的输出"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # 生成JSON
            json_path = os.path.join(tmpdir, 'ranking.json')
            generate_ranking_json(
                sample_departments,
                sample_ranking_result,
                sample_benchmarks,
                json_path
            )

            # 生成HTML报告
            dept_data = {
                'dept_name': '消化内科',
                'raw_rank': 3,
                'fair_rank': 4,
                'rank_change': -1,
                'fair_score': 5200000,
                'metrics': {}
            }
            html_path = os.path.join(tmpdir, 'report.html')
            generate_dept_report_html(dept_data, {}, 'nonexistent', html_path)

            # 生成摘要
            summary = generate_summary_text(
                sample_departments,
                sample_ranking_result,
                sample_benchmarks
            )

            # 生成排名表格
            table_path = os.path.join(tmpdir, 'table.html')
            generate_ranking_table_html(
                sample_ranking_result,
                sample_departments,
                sample_benchmarks,
                table_path
            )

            # 验证所有文件都生成了
            assert os.path.exists(json_path)
            assert os.path.exists(html_path)
            assert os.path.exists(table_path)
            assert len(summary) > 0