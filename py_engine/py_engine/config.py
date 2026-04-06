"""
配置管理模块
管理修正系数权重配置，支持从YAML文件加载和命令行覆盖
"""

import yaml
import argparse
from pathlib import Path
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict


@dataclass
class ScoringWeights:
    """评分权重配置"""
    # 规模系数权重
    scale_weight: float = 0.4
    # 人才结构系数权重
    talent_weight: float = 0.3
    # CMI系数权重
    cmi_weight: float = 0.3

    def to_dict(self) -> Dict[str, float]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ScoringWeights':
        return cls(
            scale_weight=data.get('scale_weight', 0.4),
            talent_weight=data.get('talent_weight', 0.3),
            cmi_weight=data.get('cmi_weight', 0.3)
        )


@dataclass
class Config:
    """完整配置类"""
    # 评分权重
    weights: ScoringWeights

    # 规模系数参数
    scale_min: float = 0.5
    scale_max: float = 1.5

    # 人才结构系数参数
    talent_min: float = 0.5
    talent_max: float = 1.5

    # CMI系数参数
    cmi_min: float = 0.5
    cmi_max: float = 1.5

    # 原始分字段名
    raw_score_field: str = 'total_revenue'

    # 医院名称（用于报告）
    hospital_name: str = '某医院'

    def to_dict(self) -> Dict[str, Any]:
        result = {
            'weights': self.weights.to_dict(),
            'scale_min': self.scale_min,
            'scale_max': self.scale_max,
            'talent_min': self.talent_min,
            'talent_max': self.talent_max,
            'cmi_min': self.cmi_min,
            'cmi_max': self.cmi_max,
            'raw_score_field': self.raw_score_field,
            'hospital_name': self.hospital_name
        }
        return result

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Config':
        weights_data = data.get('weights', {})
        if isinstance(weights_data, dict):
            weights = ScoringWeights.from_dict(weights_data)
        else:
            weights = ScoringWeights()

        return cls(
            weights=weights,
            scale_min=data.get('scale_min', 0.5),
            scale_max=data.get('scale_max', 1.5),
            talent_min=data.get('talent_min', 0.5),
            talent_max=data.get('talent_max', 1.5),
            cmi_min=data.get('cmi_min', 0.5),
            cmi_max=data.get('cmi_max', 1.5),
            raw_score_field=data.get('raw_score_field', 'total_revenue'),
            hospital_name=data.get('hospital_name', '某医院')
        )


def load_config_from_yaml(yaml_path: str) -> Config:
    """
    从YAML文件加载配置

    Args:
        yaml_path: YAML配置文件路径

    Returns:
        Config对象
    """
    with open(yaml_path, 'r', encoding='utf-8') as f:
        data = yaml.safe_load(f)

    return Config.from_dict(data)


def save_config_to_yaml(config: Config, yaml_path: str) -> None:
    """
    保存配置到YAML文件

    Args:
        config: Config对象
        yaml_path: 输出YAML文件路径
    """
    with open(yaml_path, 'w', encoding='utf-8') as f:
        yaml.dump(config.to_dict(), f, allow_unicode=True, default_flow_style=False)


def create_default_config() -> Config:
    """
    创建默认配置

    Returns:
        默认Config对象
    """
    return Config(weights=ScoringWeights())


def load_config(
    config_path: Optional[str] = None,
    weights_override: Optional[Dict[str, float]] = None
) -> Config:
    """
    加载配置，支持文件加载和命令行覆盖

    Args:
        config_path: 配置文件路径，如果为None则使用默认配置
        weights_override: 权重覆盖字典，如 {'scale_weight': 0.5}

    Returns:
        Config对象
    """
    if config_path and Path(config_path).exists():
        config = load_config_from_yaml(config_path)
    else:
        config = create_default_config()

    # 应用权重覆盖
    if weights_override:
        for key, value in weights_override.items():
            if hasattr(config.weights, key):
                setattr(config.weights, key, value)

    return config


def add_config_args(parser: argparse.ArgumentParser) -> None:
    """
    为argparse添加配置相关参数

    Args:
        parser: argparse.ArgumentParser对象
    """
    parser.add_argument(
        '--weights',
        type=str,
        default=None,
        help='修正系数权重JSON，如 \'{"scale_weight":0.5,"talent_weight":0.3,"cmi_weight":0.2}\''
    )
    parser.add_argument(
        '--config',
        type=str,
        default=None,
        help='配置文件路径（YAML格式）'
    )
    parser.add_argument(
        '--scale-weight',
        type=float,
        default=None,
        help='规模系数权重（覆盖配置文件）'
    )
    parser.add_argument(
        '--talent-weight',
        type=float,
        default=None,
        help='人才结构系数权重（覆盖配置文件）'
    )
    parser.add_argument(
        '--cmi-weight',
        type=float,
        default=None,
        help='CMI系数权重（覆盖配置文件）'
    )