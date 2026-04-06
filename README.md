# 科室绩效公平可比排名系统

## 项目简介

**fair-ranking-optimizer** 是一款面向医院管理场景的科室绩效公平性分析工具。系统通过多因素修正模型（床位规模 × 人才结构 × 病例组合指数），将科室原始绩效数据标准化，生成公平可比的排名结果，帮助科主任直观了解本科室与标杆科室的差距，支撑绩效面谈与改进决策。

## 核心功能

- **多因素修正评分引擎**：基于床位规模、人才结构（高级职称占比）、CMI（病例组合指数）多维度计算综合修正系数
- **公平排名计算**：对原始绩效分进行标准化修正，输出更公平的跨科室横向对比排名
- **标杆科室分析**：自动识别各维度的标杆科室，生成科室与标杆的差距报告
- **CLI 报告生成器**：支持输出 JSON、HTML、纯文本三种格式的绩效报告
- **Web 可视化界面**：交互式排名表格、雷达图、气泡图，支持科室对比分析

## 技术栈

- **Python**（核心分析引擎）：数据处理、修正评分、排名算法、报告生成
- **Node.js / TypeScript**（Web 可视化）：Express API 服务器、前端可视化页面
- **Chart.js**（图表渲染）：雷达图、气泡图、柱状图

## 快速开始

### 环境要求

- Python 3.9+
- Node.js 18+ / npm 9+

### 安装依赖

```bash
# Python 依赖
cd fair-ranking-optimizer
pip install -r py_engine/requirements.txt

# Node.js 依赖
cd web
npm install
```

### 使用方法

#### 1. CLI 模式（生成分析报告）

```bash
cd fair-ranking-optimizer
python py_engine/main.py --input data/sample_departments.csv --output-dir ./output --format html
```

参数说明：
- `--input`：科室数据 CSV 文件路径（必填）
- `--output-dir`：输出目录路径（必填）
- `--format`：输出格式，支持 `html`/`json`/`text`（默认 html）
- `--weights`：自定义权重配置 JSON 文件（可选）

#### 2. Web 可视化模式

```bash
cd fair-ranking-optimizer/web
npm run dev
```

然后在浏览器打开 http://localhost:3000/ 查看排名页面。

#### 3. 触发分析并查看结果

```bash
curl -X POST http://localhost:3000/api/analyze
curl http://localhost:3000/api/ranking
```

## 数据格式

### 输入 CSV 格式

| 字段名 | 类型 | 说明 |
|--------|------|------|
| dept_name | string | 科室名称 |
| beds | int | 实际开放床位数 |
| senior_staff_ratio | float | 高级职称人员占比（0-1） |
| cmi | float | 病例组合指数 |
| total_revenue | float | 科室总收入（万元） |
| drug_ratio | float | 药品收入占比（0-1） |
| avg_stay_days | float | 平均住院天数 |
| inpatient_count | int | 出院人次 |
| outpatient_count | int | 门诊人次 |
| surgery_count | int | 手术台次 |

### 示例数据

项目自带 `data/sample_departments.csv`，包含 10 个模拟科室数据，适合快速测试。

## 项目结构

```
fair-ranking-optimizer/
├── README.md              # 本文件
├── .gitignore
├── buymeacoffee.png       # 打赏图片
├── py_engine/             # Python 分析引擎
│   ├── main.py           # CLI 主入口
│   ├── requirements.txt
│   ├── config.yaml       # 默认配置
│   ├── py_engine/        # 核心包
│   │   ├── __init__.py
│   │   ├── data_loader.py    # 数据加载
│   │   ├── scoring.py        # 评分引擎
│   │   ├── ranking.py        # 排名引擎
│   │   ├── reporter.py      # 报告生成
│   │   ├── config.py        # 配置管理
│   │   └── utils.py         # 工具函数
│   └── tests/
├── web/                  # Node.js Web 可视化
│   ├── package.json
│   ├── tsconfig.json
│   ├── src/
│   │   └── server.ts     # API 服务器
│   ├── public/
│   │   ├── index.html    # 排名主页
│   │   └── dept.html     # 科室对比页
│   └── data/             # 排名结果数据
├── data/
│   └── sample_departments.csv  # 示例数据
├── templates/
│   └── report_template.html    # HTML 报告模板
└── example_data/         # 扩展示例数据
```

## 高级配置

### 自定义权重配置

可通过 `--weights` 参数指定自定义权重 JSON 文件：

```bash
python py_engine/main.py \
  --input data/sample_departments.csv \
  --output-dir ./output \
  --weights custom_weights.json
```

`custom_weights.json` 格式：

```json
{
  "scale_weight": 0.5,
  "talent_weight": 0.3,
  "cmi_weight": 0.2
}
```

### 配置文件

默认配置位于 `py_engine/config.yaml`，包含：
- 修正系数权重
- 输出报告样式配置
- 标杆科室识别规则

## Docker 部署（可选）

如使用 Docker 运行分析引擎：

```bash
# 构建镜像
docker build -t fair-ranking-optimizer ./py_engine

# 运行分析
docker run --rm -v $(pwd)/data:/data fair-ranking-optimizer \
  --input /data/sample_departments.csv \
  --output-dir /data/output \
  --format html
```

## 一键运行脚本

项目根目录提供快捷脚本：

```bash
# Linux/macOS
chmod +x run.sh
./run.sh

# Windows
run.bat
```

脚本会自动完成：安装依赖 → 运行分析 → 启动 Web 服务。

## 更多示例

详细使用示例请参考 [EXAMPLES.md](EXAMPLES.md)，包含：
- 场景一：基础排名分析
- 场景二：自定义权重分析
- 场景三：历史对比分析

## 修正评分算法说明

### 规模系数

```
规模系数 = log(科室床位数 / 全院平均床位数) 标准化到 [0.5, 1.5]
```

### 人才结构系数

```
人才结构系数 = 科室高级职称占比 / 全院高级职称均值
```

### CMI 系数

```
CMI系数 = (科室CMI / 科室床位数) / (全院CMI / 全院床位数) 标准化
```

### 综合修正分

```
综合修正分 = 规模系数 × 权重1 + 人才结构系数 × 权重2 + CMI系数 × 权重3
公平得分 = 原始绩效分 × 综合修正分
```

默认权重配置：`规模系数=0.4, 人才结构=0.3, CMI=0.3`

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
