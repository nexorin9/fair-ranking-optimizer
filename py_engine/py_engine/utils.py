"""
基础工具函数模块
包含YAML读取、JSON写入、日志配置等工具函数
"""

import json
import yaml
import logging
from pathlib import Path
from typing import Any, Dict, Optional


def setup_logging(level: int = logging.INFO, log_file: Optional[str] = None) -> None:
    """
    配置日志系统

    Args:
        level: 日志级别，默认INFO
        log_file: 日志文件路径，如果为None则只输出到控制台
    """
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'

    handlers = [logging.StreamHandler()]

    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding='utf-8'))

    logging.basicConfig(
        level=level,
        format=log_format,
        datefmt=date_format,
        handlers=handlers
    )


def read_yaml(yaml_path: str) -> Dict[str, Any]:
    """
    读取YAML文件

    Args:
        yaml_path: YAML文件路径

    Returns:
        YAML内容转换为的字典
    """
    with open(yaml_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def write_yaml(data: Dict[str, Any], yaml_path: str) -> None:
    """
    写入YAML文件

    Args:
        data: 要写入的数据字典
        yaml_path: 输出YAML文件路径
    """
    with open(yaml_path, 'w', encoding='utf-8') as f:
        yaml.dump(data, f, allow_unicode=True, default_flow_style=False)


def read_json(json_path: str) -> Any:
    """
    读取JSON文件

    Args:
        json_path: JSON文件路径

    Returns:
        JSON内容
    """
    with open(json_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def write_json(data: Any, json_path: str, indent: int = 2) -> None:
    """
    写入JSON文件

    Args:
        data: 要写入的数据
        json_path: 输出JSON文件路径
        indent: 缩进空格数
    """
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=indent)


def ensure_dir(dir_path: str) -> None:
    """
    确保目录存在，不存在则创建

    Args:
        dir_path: 目录路径
    """
    Path(dir_path).mkdir(parents=True, exist_ok=True)


def get_logger(name: str) -> logging.Logger:
    """
    获取指定名称的logger

    Args:
        name: logger名称

    Returns:
        Logger对象
    """
    return logging.getLogger(name)


def format_number(num: float, decimals: int = 2) -> str:
    """
    格式化数字为字符串

    Args:
        num: 数字
        decimals: 小数位数

    Returns:
        格式化后的字符串
    """
    return f"{num:.{decimals}f}"


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    安全除法，避免除零错误

    Args:
        numerator: 分子
        denominator: 分母
        default: 分母为0时的默认值

    Returns:
        除法结果或默认值
    """
    if denominator == 0:
        return default
    return numerator / denominator


def normalize_to_range(value: float, min_val: float, max_val: float) -> float:
    """
    将值归一化到指定范围

    Args:
        value: 输入值
        min_val: 范围下限
        max_val: 范围上限

    Returns:
        归一化后的值
    """
    if max_val == min_val:
        return 1.0
    normalized = (value - min_val) / (max_val - min_val)
    return max(0.0, min(1.0, normalized))