# 使用示例

本文档提供三种典型使用场景的完整命令示例。

---

## 场景一：基础排名分析

最简单的使用方式，直接使用示例数据进行科室绩效公平排名分析。

### 步骤

```bash
# 1. 进入项目目录
cd fair-ranking-optimizer

# 2. 安装 Python 依赖
pip install -r py_engine/requirements.txt

# 3. 运行基础排名分析（输出 HTML 报告）
python py_engine/main.py \
  --input data/sample_departments.csv \
  --output-dir ./output \
  --format html

# 4. 查看生成的报告
# 报告位于 output/ranking_overview.html
# 各科室详细报告位于 output/dept_科室名.html
```

### 预期输出

```
[fair-ranking-optimizer] 排名分析完成
- 参与科室数：10
- 修正后排名第一：消化内科
- 修正后排名最后：儿科
- 报告已生成：output/ranking_overview.html
```

---

## 场景二：自定义权重分析

不同医院对规模、人才结构、CMI 的重视程度不同。本场景展示如何自定义修正系数权重。

### 步骤

```bash
# 1. 进入项目目录
cd fair-ranking-optimizer

# 2. 创建自定义权重配置文件（也可以直接使用 data/sample_config.yaml）
cat > /tmp/custom_weights.json << 'EOF'
{
  "scale_weight": 0.5,
  "talent_weight": 0.3,
  "cmi_weight": 0.2
}
EOF

# 3. 使用自定义权重运行分析
python py_engine/main.py \
  --input data/sample_departments.csv \
  --output-dir ./output_custom \
  --format html \
  --weights /tmp/custom_weights.json

# 4. 对比默认权重与自定义权重的结果差异
python py_engine/main.py \
  --input data/sample_departments.csv \
  --output-dir ./output_default \
  --format json
```

### 权重配置说明

| 权重文件 | 规模系数 | 人才结构 | CMI系数 |
|----------|----------|----------|---------|
| 默认 (config.yaml) | 0.4 | 0.3 | 0.3 |
| 自定义 (custom_weights.json) | 0.5 | 0.3 | 0.2 |
| 规模优先 | 0.6 | 0.2 | 0.2 |
| CMI优先 | 0.2 | 0.3 | 0.5 |

### 对比分析

```bash
# 使用 Node.js Web 服务对比不同权重下的排名
cd web
npm run dev
# 浏览器打开 http://localhost:3000/
# 分别加载 output_custom 和 output_default 的结果进行对比
```

---

## 场景三：历史对比分析

对比同一批科室在 不同年份的排名变化，识别进步或退步科室。

### 数据准备

在 `example_data/historical_comparison/` 目录下准备两年数据：

```
example_data/historical_comparison/
├── depts_2024.csv   # 2024年科室数据
├── depts_2025.csv   # 2025年科室数据
└── compare_config.yaml  # 对比专用配置
```

### depts_2024.csv 示例内容

```csv
dept_name,beds,senior_staff_ratio,cmi,total_revenue,drug_ratio,avg_stay_days,inpatient_count,outpatient_count,surgery_count
消化内科,80,0.35,1.21,4500,0.28,8.5,3200,48000,850
心内科,100,0.38,1.35,5800,0.25,7.2,4100,52000,620
神经内科,60,0.42,1.48,3200,0.22,9.8,2400,38000,380
骨科,120,0.32,1.55,7200,0.20,10.5,3800,35000,2100
普外科,90,0.33,1.28,5100,0.26,8.8,3400,42000,1600
泌尿外科,50,0.36,1.18,2800,0.30,6.5,1900,28000,780
妇产科,85,0.40,0.98,4300,0.24,5.2,4800,65000,2200
儿科,45,0.28,0.85,1800,0.32,4.8,5200,80000,120
呼吸内科,70,0.34,1.15,3600,0.27,7.8,2800,40000,450
重症医学科,30,0.48,2.10,2200,0.18,15.2,800,5000,200
```

### depts_2025.csv 示例内容（部分指标变化）

```csv
dept_name,beds,senior_staff_ratio,cmi,total_revenue,drug_ratio,avg_stay_days,inpatient_count,outpatient_count,surgery_count
消化内科,85,0.38,1.28,4900,0.26,8.2,3500,51000,920
心内科,100,0.40,1.40,6200,0.23,7.0,4400,55000,680
神经内科,65,0.45,1.52,3600,0.20,9.5,2600,41000,420
骨科,125,0.34,1.60,7800,0.18,10.2,4000,37000,2300
普外科,95,0.35,1.32,5600,0.24,8.5,3700,45000,1750
泌尿外科,55,0.38,1.22,3100,0.28,6.3,2100,31000,850
妇产科,85,0.42,1.00,4600,0.22,5.0,5100,68000,2400
儿科,48,0.30,0.88,2000,0.30,4.6,5600,85000,140
呼吸内科,72,0.36,1.20,3900,0.25,7.5,3000,43000,500
重症医学科,35,0.52,2.20,2600,0.15,14.8,920,5500,240
```

### compare_config.yaml

```yaml
scale_weight: 0.4
talent_weight: 0.3
cmi_weight: 0.3
```

### 运行对比分析

```bash
# 1. 分析2024年数据
python py_engine/main.py \
  --input example_data/historical_comparison/depts_2024.csv \
  --output-dir ./output_2024 \
  --format json

# 2. 分析2025年数据
python py_engine/main.py \
  --input example_data/historical_comparison/depts_2025.csv \
  --output-dir ./output_2025 \
  --format json

# 3. 对比两年排名变化
python -c "
import json

with open('output_2024/ranking_result.json') as f:
    data_2024 = json.load(f)
with open('output_2025/ranking_result.json') as f:
    data_2025 = json.load(f)

print('=== 科室排名变化 ===')
print(f'{'科室名':<12} {'2024排名':>8} {'2025排名':>8} {'变化':>6}')
print('-' * 38)
for d25 in data_2025['rankings']:
    name = d25['dept_name']
    rank_2025 = d25['fair_rank']
    rank_2024 = next((d for d in data_2024['rankings'] if d['dept_name'] == name), {}).get('fair_rank', '-')
    change = rank_2024 - rank_2025 if isinstance(rank_2024, int) else '-'
    print(f'{name:<12} {str(rank_2024):>8} {rank_2025:>8} {change:>+6}')
"
```

### 预期排名变化输出

```
=== 科室排名变化 ===
科室名        2024排名    2025排名     变化
--------------------------------------
消化内科            3           2      +1
心内科              2           1      +1
神经内科            5           4      +1
骨科                1           1       0
普外科              4           3      +1
泌尿外科            8           7      +1
妇产科              6           6       0
儿科               10          10       0
呼吸内科            7           8      -1
重症医学科          9           9       0
```

---

## 快速测试（小数据集）

使用简化数据集快速验证功能：

```bash
cd fair-ranking-optimizer

# 使用小样本数据测试
python py_engine/main.py \
  --input example_data/small_sample.csv \
  --output-dir ./output_small \
  --format html

# 查看小样本报告
open output_small/ranking_overview.html  # macOS
# 或直接用浏览器打开 output_small/ranking_overview.html
```

---

## Web 可视化模式

启动完整的 Web 可视化服务：

```bash
# 终端1：启动 Node.js Web 服务
cd fair-ranking-optimizer/web
npm run dev

# 终端2：触发分析（可选，也可以手动运行 Python CLI）
curl -X POST http://localhost:3000/api/analyze

# 浏览器访问
# 排名页面：http://localhost:3000/
# 科室对比页面：http://localhost:3000/dept.html
```

---

## 故障排查

| 问题 | 解决方法 |
|------|----------|
| `ModuleNotFoundError: No module named 'pandas'` | 运行 `pip install -r py_engine/requirements.txt` |
| `npm ERR! code ENOENT` | 先运行 `cd web && npm install` |
| HTML 报告图表空白 | 确保网络正常（Chart.js 从 CDN 加载） |
| 排名结果为负数 | 检查 CMI 和床位数据是否合理 |