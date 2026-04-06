#!/bin/bash
# 科室绩效公平可比排名系统 - 一键运行脚本

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "科室绩效公平可比排名系统"
echo "=========================================="

# 安装Python依赖
echo "[1/3] 安装Python依赖..."
pip install -r py_engine/requirements.txt -q

# 运行分析
echo "[2/3] 运行绩效分析..."
python py_engine/main.py --input data/sample_departments.csv --output-dir ./output --format html

# 启动Web服务器（可选）
echo "[3/3] 分析完成！报告已生成到 output/ 目录"
echo ""
echo "如需启动Web可视化，请运行："
echo "  cd web && npm install && npm start"
echo ""
echo "或使用一行命令："
echo "  ./run.sh"