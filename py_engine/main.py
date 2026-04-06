"""
科室绩效公平可比排名系统 - CLI主入口
支持多因素修正评分、排名分析和报告生成
"""

import argparse
import json
import sys
import logging
from pathlib import Path
from datetime import datetime

from py_engine.data_loader import load_departments
from py_engine.config import load_config, add_config_args, Config, ScoringWeights
from py_engine.scoring import (
    compute_规模系数,
    compute_人才结构系数,
    compute_CMI系数,
    compute_综合修正分,
    compute_fair_score,
    add_scores_to_dataframe
)
from py_engine.ranking import (
    build_ranking_output,
    get_all_benchmarks,
    get_department_comparison
)
from py_engine.reporter import (
    generate_ranking_json,
    generate_ranking_table_html,
    generate_summary_text,
    generate_dept_report_html
)
from py_engine.utils import setup_logging, ensure_dir

__version__ = "1.0.0"
__prog__ = "fair-ranking-optimizer"


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        prog=__prog__,
        description="科室绩效公平可比排名系统 - 多因素修正模型计算标准化绩效评分",
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    parser.add_argument(
        '--version',
        action='version',
        version=f'%(prog)s {__version__}'
    )

    # 输入输出参数
    parser.add_argument(
        '--input',
        type=str,
        required=True,
        help='科室数据CSV文件路径'
    )

    parser.add_argument(
        '--output-dir',
        type=str,
        default='./output',
        help='输出目录路径（默认: ./output）'
    )

    # 报告格式参数
    parser.add_argument(
        '--format',
        type=str,
        choices=['html', 'json', 'text', 'all'],
        default='all',
        help='输出报告格式: html/json/text/all（默认: all）'
    )

    # 医院名称参数
    parser.add_argument(
        '--hospital-name',
        type=str,
        default='某医院',
        help='医院名称（用于报告标题）'
    )

    # 历史对比年份参数
    parser.add_argument(
        '--benchmark-year',
        type=str,
        default=None,
        help='历史对比年份（可选，用于生成同比分析）'
    )

    # 添加配置相关参数
    add_config_args(parser)

    # 日志参数
    parser.add_argument(
        '--log-level',
        type=str,
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
        default='INFO',
        help='日志级别（默认: INFO）'
    )

    parser.add_argument(
        '--log-file',
        type=str,
        default=None,
        help='日志文件路径（可选）'
    )

    return parser.parse_args()


def validate_args(args):
    """验证命令行参数"""
    input_path = Path(args.input)
    if not input_path.exists():
        raise FileNotFoundError(f"输入文件不存在: {args.input}")

    if not input_path.suffix.lower() in ['.csv', '.json']:
        raise ValueError(f"输入文件格式不支持: {input_path.suffix}，仅支持 .csv 和 .json")


def load_weights_from_json(weights_str: str) -> dict:
    """从JSON字符串加载权重配置"""
    try:
        return json.loads(weights_str)
    except json.JSONDecodeError as e:
        raise ValueError(f"权重JSON格式错误: {e}")


def create_analysis_pipeline(args):
    """
    创建并执行分析管道

    Returns:
        tuple: (departments, ranking_result, benchmarks)
    """
    # 设置日志
    log_level = getattr(logging, args.log_level)
    setup_logging(level=log_level, log_file=args.log_file)
    logger = logging.getLogger(__name__)

    logger.info(f"读取科室数据: {args.input}")
    departments = load_departments(args.input)

    # 加载配置
    weights_override = None
    if args.weights:
        weights_override = load_weights_from_json(args.weights)

    config = load_config(config_path=args.config, weights_override=weights_override)

    # 如果命令行有单独的权重参数，覆盖配置
    if args.scale_weight is not None:
        config.weights.scale_weight = args.scale_weight
    if args.talent_weight is not None:
        config.weights.talent_weight = args.talent_weight
    if args.cmi_weight is not None:
        config.weights.cmi_weight = args.cmi_weight

    logger.info(f"配置: 规模系数={config.weights.scale_weight}, "
                f"人才结构={config.weights.talent_weight}, "
                f"CMI={config.weights.cmi_weight}")

    # 计算评分
    logger.info("计算多因素修正评分...")
    df_with_scores = add_scores_to_dataframe(departments, raw_score_field='total_revenue', config=config)

    # 构建排名结果
    logger.info("计算公平排名...")
    raw_scores = df_with_scores['原始分']
    fair_scores = df_with_scores['公平评分']

    ranking_result = build_ranking_output(departments, raw_scores, fair_scores)

    # 合并系数数据到结果
    ranking_result['规模系数'] = df_with_scores['规模系数'].values
    ranking_result['人才结构系数'] = df_with_scores['人才结构系数'].values
    ranking_result['CMI系数'] = df_with_scores['CMI系数'].values
    ranking_result['综合修正分'] = df_with_scores['综合修正分'].values

    # 获取标杆科室
    logger.info("识别标杆科室...")
    benchmarks = get_all_benchmarks(df_with_scores)

    return departments, ranking_result, benchmarks, df_with_scores


def generate_reports(args, departments, ranking_result, benchmarks, df_with_scores):
    """生成各类报告"""
    logger = logging.getLogger(__name__)

    output_dir = Path(args.output_dir)
    ensure_dir(str(output_dir))

    hospital_name = args.hospital_name

    # 生成JSON报告
    if args.format in ['json', 'all']:
        json_path = output_dir / 'ranking_result.json'
        logger.info(f"生成JSON报告: {json_path}")
        generate_ranking_json(
            departments=departments,
            ranking_result=ranking_result,
            benchmarks=benchmarks,
            output_path=str(json_path),
            hospital_name=hospital_name
        )

    # 生成HTML排名总览
    if args.format in ['html', 'all']:
        html_path = output_dir / 'ranking_overview.html'
        logger.info(f"生成HTML排名总览: {html_path}")
        generate_ranking_table_html(
            ranking_result=ranking_result,
            departments=departments,
            benchmarks=benchmarks,
            output_path=str(html_path),
            hospital_name=hospital_name
        )

        # 为每个科室生成单独的HTML报告
        template_path = Path(__file__).parent.parent / 'templates' / 'report_template.html'
        for _, row in ranking_result.iterrows():
            dept_name = row['dept_name']
            dept_comparison = get_department_comparison(
                dept_name=dept_name,
                ranking_result=ranking_result,
                departments=df_with_scores,
                benchmarks=benchmarks
            )

            dept_html_path = output_dir / f'dept_{dept_name}.html'
            generate_dept_report_html(
                dept_data=dept_comparison,
                benchmark_data=benchmarks,
                template_path=str(template_path),
                output_path=str(dept_html_path),
                hospital_name=hospital_name
            )

    # 生成文本摘要
    if args.format in ['text', 'all']:
        text_path = output_dir / 'ranking_summary.txt'
        logger.info(f"生成文本摘要: {text_path}")
        summary = generate_summary_text(
            departments=departments,
            ranking_result=ranking_result,
            benchmarks=benchmarks
        )
        with open(text_path, 'w', encoding='utf-8') as f:
            f.write(summary)

        print("\n" + summary)


def main():
    """主入口函数"""
    try:
        args = parse_args()
        validate_args(args)

        # 执行分析管道
        departments, ranking_result, benchmarks, df_with_scores = create_analysis_pipeline(args)

        # 生成报告
        generate_reports(args, departments, ranking_result, benchmarks, df_with_scores)

        print(f"\n分析完成！报告已生成到: {args.output_dir}")
        return 0

    except FileNotFoundError as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1
    except ValueError as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"未知错误: {e}", file=sys.stderr)
        logging.exception("执行过程中发生错误")
        return 1


if __name__ == '__main__':
    sys.exit(main())