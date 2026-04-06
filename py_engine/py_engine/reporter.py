"""
CLI报告生成器
生成公平排名报告JSON、科室绩效报告HTML、摘要文本
"""

import json
import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional
from jinja2 import Environment, FileSystemLoader, Template


def generate_ranking_json(
    departments: pd.DataFrame,
    ranking_result: pd.DataFrame,
    benchmarks: Dict[str, Any],
    output_path: str,
    hospital_name: str = "某医院"
) -> None:
    """
    生成完整排名结果JSON

    Args:
        departments: 科室数据DataFrame
        ranking_result: 排名结果DataFrame
        benchmarks: 标杆科室字典
        output_path: 输出文件路径
        hospital_name: 医院名称
    """
    # 构建输出数据结构
    ranking_data = {
        'hospital_name': hospital_name,
        'total_departments': len(departments),
        'benchmarks': {},
        'departments': []
    }

    # 转换benchmarks
    for key, bench in benchmarks.items():
        if bench is not None:
            ranking_data['benchmarks'][key] = {
                'dept_name': bench['dept_name'],
                'value': float(bench['value']) if 'value' in bench else None
            }

    # 转换departments数据
    for _, row in ranking_result.iterrows():
        dept_info = {
            'dept_name': row['dept_name'],
            'raw_score': float(row['raw_score']),
            'fair_score': float(row['fair_score']),
            'raw_rank': int(row['raw_rank']),
            'fair_rank': int(row['fair_rank']),
            'rank_change': int(row['rank_change']),
            'is_benchmark': bool(row['is_benchmark'])
        }

        # 添加原始科室数据
        dept_data = departments[departments['dept_name'] == row['dept_name']]
        if len(dept_data) > 0:
            d = dept_data.iloc[0]
            dept_info['beds'] = int(d['beds'])
            dept_info['senior_staff_ratio'] = float(d['senior_staff_ratio'])
            dept_info['cmi'] = float(d['cmi'])
            dept_info['total_revenue'] = float(d['total_revenue'])
            dept_info['drug_ratio'] = float(d['drug_ratio'])
            dept_info['avg_stay_days'] = float(d['avg_stay_days'])

            # 可选字段
            if 'inpatient_count' in d.index:
                dept_info['inpatient_count'] = int(d['inpatient_count']) if pd.notna(d['inpatient_count']) else 0
            if 'outpatient_count' in d.index:
                dept_info['outpatient_count'] = int(d['outpatient_count']) if pd.notna(d['outpatient_count']) else 0
            if 'surgery_count' in d.index:
                dept_info['surgery_count'] = int(d['surgery_count']) if pd.notna(d['surgery_count']) else 0

        ranking_data['departments'].append(dept_info)

    # 写入JSON文件
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(ranking_data, f, ensure_ascii=False, indent=2)


def generate_dept_report_html(
    dept_data: Dict[str, Any],
    benchmark_data: Dict[str, Any],
    template_path: str,
    output_path: str,
    hospital_name: str = "某医院"
) -> None:
    """
    生成科室绩效报告HTML

    Args:
        dept_data: 科室对比数据字典
        benchmark_data: 标杆数据字典
        template_path: Jinja2模板路径
        output_path: 输出文件路径
        hospital_name: 医院名称
    """
    template_path = Path(template_path)

    if template_path.exists():
        # 使用文件模板
        env = Environment(loader=FileSystemLoader(template_path.parent))
        template = env.get_template(template_path.name)
    else:
        # 使用内联模板
        template = Template(_DEFAULT_REPORT_TEMPLATE)

    html_content = template.render(
        hospital_name=hospital_name,
        dept_data=dept_data,
        benchmark_data=benchmark_data
    )

    # 写入HTML文件
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)


def generate_summary_text(
    departments: pd.DataFrame,
    ranking_result: pd.DataFrame,
    benchmarks: Dict[str, Any]
) -> str:
    """
    生成纯文本摘要

    适合打印或粘贴到PPT

    Args:
        departments: 科室数据DataFrame
        ranking_result: 排名结果DataFrame
        benchmarks: 标杆科室字典

    Returns:
        摘要文本字符串
    """
    lines = []
    lines.append("=" * 60)
    lines.append("科室绩效公平排名摘要")
    lines.append("=" * 60)
    lines.append("")

    # 标杆科室
    lines.append("【标杆科室】")
    for metric, bench in benchmarks.items():
        if bench is not None:
            lines.append(f"  {metric}: {bench['dept_name']} (值: {bench['value']:.2f})")
    lines.append("")

    # 排名变化最大的科室
    ranking_sorted = ranking_result.sort_values('rank_change', key=abs, ascending=False)
    lines.append("【排名变化最大科室】")
    for _, row in ranking_sorted.head(3).iterrows():
        change = row['rank_change']
        direction = "↑" if change > 0 else "↓" if change < 0 else "→"
        lines.append(f"  {row['dept_name']}: 原始第{row['raw_rank']}名 → 修正后第{row['fair_rank']}名 ({direction}{abs(change)})")
    lines.append("")

    # 前三名和后三名
    lines.append("【公平排名前三名】")
    top3 = ranking_result.nsmallest(3, 'fair_rank')
    for _, row in top3.iterrows():
        lines.append(f"  第{row['fair_rank']}名: {row['dept_name']} (修正分: {row['fair_score']:.2f})")
    lines.append("")

    lines.append("【公平排名后三名】")
    bottom3 = ranking_result.nlargest(3, 'fair_rank')
    for _, row in bottom3.iterrows():
        lines.append(f"  第{row['fair_rank']}名: {row['dept_name']} (修正分: {row['fair_score']:.2f})")
    lines.append("")
    lines.append("=" * 60)

    return "\n".join(lines)


def generate_ranking_table_html(
    ranking_result: pd.DataFrame,
    departments: pd.DataFrame,
    benchmarks: Dict[str, Any],
    output_path: str,
    hospital_name: str = "某医院"
) -> None:
    """
    生成排名总览HTML页面

    Args:
        ranking_result: 排名结果DataFrame
        departments: 科室数据DataFrame
        benchmarks: 标杆科室字典
        output_path: 输出文件路径
        hospital_name: 医院名称
    """
    # 合并数据用于展示
    display_df = ranking_result.merge(
        departments[['dept_name', 'beds', 'senior_staff_ratio', 'cmi', 'total_revenue']],
        on='dept_name'
    )

    template = Template(_DEFAULT_RANKING_TABLE_TEMPLATE)

    # 处理标杆名称列表
    benchmark_names = []
    for bench in benchmarks.values():
        if bench is not None:
            benchmark_names.append(bench['dept_name'])

    html_content = template.render(
        hospital_name=hospital_name,
        ranking_data=display_df.to_dict('records'),
        benchmark_names=benchmark_names,
        total_departments=len(ranking_result)
    )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html_content)


# 内联HTML模板
_DEFAULT_REPORT_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>科室绩效报告 - {{ dept_data.dept_name }}</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background: #f5f7fa; color: #333; }
        .container { max-width: 900px; margin: 0 auto; padding: 20px; }
        .header { background: linear-gradient(135deg, #1a5276 0%, #2980b9 100%); color: white; padding: 30px; border-radius: 8px; margin-bottom: 20px; }
        .header h1 { font-size: 24px; margin-bottom: 10px; }
        .header .subtitle { opacity: 0.9; font-size: 14px; }
        .card { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .card h2 { font-size: 16px; color: #1a5276; border-bottom: 2px solid #3498db; padding-bottom: 10px; margin-bottom: 15px; }
        .metric-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 15px; }
        .metric-item { background: #f8f9fa; padding: 15px; border-radius: 6px; }
        .metric-label { font-size: 12px; color: #666; margin-bottom: 5px; }
        .metric-value { font-size: 20px; font-weight: bold; color: #1a5276; }
        .metric-bench { font-size: 12px; color: #27ae60; margin-top: 5px; }
        .diff-positive { color: #27ae60; }
        .diff-negative { color: #e74c3c; }
        .rank-badge { display: inline-block; padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: bold; }
        .rank-up { background: #d4edda; color: #155724; }
        .rank-down { background: #f8d7da; color: #721c24; }
        .rank-same { background: #e2e3e5; color: #383d41; }
        .chart-placeholder { height: 250px; background: #f8f9fa; border-radius: 6px; display: flex; align-items: center; justify-content: center; color: #999; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{{ dept_data.dept_name }} - 绩效报告</h1>
            <div class="subtitle">{{ hospital_name }} | 生成时间: 2026年</div>
        </div>

        <div class="card">
            <h2>综合排名</h2>
            <div class="metric-grid">
                <div class="metric-item">
                    <div class="metric-label">原始排名</div>
                    <div class="metric-value">第{{ dept_data.raw_rank }}名</div>
                </div>
                <div class="metric-item">
                    <div class="metric-label">公平排名</div>
                    <div class="metric-value">第{{ dept_data.fair_rank }}名</div>
                </div>
                <div class="metric-item">
                    <div class="metric-label">排名变化</div>
                    <div class="metric-value">
                        {% if dept_data.rank_change > 0 %}
                            <span class="rank-badge rank-up">↑ {{ dept_data.rank_change }}</span>
                        {% elif dept_data.rank_change < 0 %}
                            <span class="rank-badge rank-down">↓ {{ dept_data.rank_change }}</span>
                        {% else %}
                            <span class="rank-badge rank-same">→ 0</span>
                        {% endif %}
                    </div>
                </div>
                <div class="metric-item">
                    <div class="metric-label">公平评分</div>
                    <div class="metric-value">{{ "%.2f"|format(dept_data.fair_score) }}</div>
                </div>
            </div>
        </div>

        <div class="card">
            <h2>与标杆科室对比</h2>
            <div class="metric-grid">
                {% for metric_key, metric_info in dept_data.metrics.items() %}
                <div class="metric-item">
                    <div class="metric-label">{{ metric_info.name }}</div>
                    <div class="metric-value">{{ "%.2f"|format(metric_info.dept_value) }}</div>
                    <div class="metric-bench">标杆: {{ "%.2f"|format(metric_info.bench_value) }} ({{ "%.1f"|format(metric_info.diff_pct) }}%)</div>
                </div>
                {% endfor %}
            </div>
        </div>

        <div class="card">
            <h2>指标雷达图</h2>
            <div class="chart-placeholder">
                雷达图展示区域（需前端Chart.js支持）
            </div>
        </div>
    </div>
</body>
</html>
"""

_DEFAULT_RANKING_TABLE_TEMPLATE = """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>科室绩效公平排名 - {{ hospital_name }}</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif; background: #f5f7fa; color: #333; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .header { background: linear-gradient(135deg, #1a5276 0%, #2980b9 100%); color: white; padding: 30px; border-radius: 8px; margin-bottom: 20px; }
        .header h1 { font-size: 24px; margin-bottom: 10px; }
        .header .stats { display: flex; gap: 30px; margin-top: 15px; }
        .header .stat { text-align: center; }
        .header .stat-value { font-size: 24px; font-weight: bold; }
        .header .stat-label { font-size: 12px; opacity: 0.9; }
        .card { background: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
        .card h2 { font-size: 16px; color: #1a5276; border-bottom: 2px solid #3498db; padding-bottom: 10px; margin-bottom: 15px; }
        table { width: 100%; border-collapse: collapse; }
        th { background: #f8f9fa; padding: 12px 8px; text-align: left; font-size: 12px; color: #666; font-weight: 500; border-bottom: 2px solid #e9ecef; }
        td { padding: 12px 8px; font-size: 13px; border-bottom: 1px solid #e9ecef; }
        tr:hover { background: #f8f9fa; }
        .rank-badge { display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: bold; }
        .rank-up { background: #d4edda; color: #155724; }
        .rank-down { background: #f8d7da; color: #721c24; }
        .rank-same { background: #e2e3e5; color: #383d41; }
        .benchmark-tag { background: #fff3cd; color: #856404; padding: 2px 6px; border-radius: 4px; font-size: 10px; margin-left: 5px; }
        .chart-container { height: 300px; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>科室绩效公平排名</h1>
            <div>{{ hospital_name }}</div>
            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{{ total_departments }}</div>
                    <div class="stat-label">参评科室</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{{ benchmark_names|length }}</div>
                    <div class="stat-label">标杆科室</div>
                </div>
            </div>
        </div>

        <div class="card">
            <h2>公平排名总览</h2>
            <table>
                <thead>
                    <tr>
                        <th>排名</th>
                        <th>科室名称</th>
                        <th>原始分</th>
                        <th>修正分</th>
                        <th>原始排名</th>
                        <th>排名变化</th>
                        <th>床位数</th>
                        <th>CMI</th>
                    </tr>
                </thead>
                <tbody>
                {% for row in ranking_data %}
                <tr>
                    <td>
                        <strong>{{ row.fair_rank }}</strong>
                        {% if row.dept_name in benchmark_names %}
                        <span class="benchmark-tag">标杆</span>
                        {% endif %}
                    </td>
                    <td>{{ row.dept_name }}</td>
                    <td>{{ "%.2f"|format(row.raw_score) }}</td>
                    <td><strong>{{ "%.2f"|format(row.fair_score) }}</strong></td>
                    <td>{{ row.raw_rank }}</td>
                    <td>
                        {% if row.rank_change > 0 %}
                            <span class="rank-badge rank-up">↑ {{ row.rank_change }}</span>
                        {% elif row.rank_change < 0 %}
                            <span class="rank-badge rank-down">↓ {{ row.rank_change }}</span>
                        {% else %}
                            <span class="rank-badge rank-same">→</span>
                        {% endif %}
                    </td>
                    <td>{{ row.beds }}</td>
                    <td>{{ "%.2f"|format(row.cmi) }}</td>
                </tr>
                {% endfor %}
                </tbody>
            </table>
        </div>

        <div class="card">
            <h2>排名变化气泡图</h2>
            <div class="chart-container">
                <canvas id="bubbleChart"></canvas>
            </div>
        </div>
    </div>

    <script>
        const rankingData = {{ ranking_data|tojson }};
        const ctx = document.getElementById('bubbleChart').getContext('2d');

        const bubbleData = rankingData.map(d => ({
            x: d.raw_rank,
            y: d.fair_rank,
            r: Math.sqrt(d.beds) / 2,
            name: d.dept_name,
            change: d.rank_change
        }));

        new Chart(ctx, {
            type: 'bubble',
            data: {
                datasets: [{
                    label: '科室排名变化',
                    data: bubbleData,
                    backgroundColor: bubbleData.map(d => d.change > 0 ? 'rgba(39, 174, 96, 0.6)' : d.change < 0 ? 'rgba(231, 76, 60, 0.6)' : 'rgba(128, 128, 128, 0.6)')
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                scales: {
                    x: { title: { display: true, text: '原始排名' }, min: 0, max: {{ total_departments + 1 }} },
                    y: { title: { display: true, text: '修正后排名' }, min: 0, max: {{ total_departments + 1 }} }
                },
                plugins: {
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const d = bubbleData[context.dataIndex];
                                return `${d.name}: 原始第${d.x}名 → 修正第${d.y}名`;
                            }
                        }
                    }
                }
            }
        });
    </script>
</body>
</html>
"""