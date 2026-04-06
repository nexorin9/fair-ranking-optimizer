# Department Performance Fairness Comparable Ranking System

## Project Overview

**fair-ranking-optimizer** is a department performance fairness analysis tool designed for hospital management scenarios. The system uses a multi-factor correction model (bed capacity × talent structure × case mix index) to standardize raw department performance data, generating fair and comparable ranking results. It helps department heads intuitively understand the gap between their department and benchmark departments, supporting performance interviews and improvement decisions.

## Core Features

- **Multi-factor Correction Scoring Engine**: Calculates comprehensive correction coefficients based on multiple dimensions including bed capacity, talent structure (senior staff ratio), and CMI (Case Mix Index)
- **Fair Ranking Calculation**: Applies standardized corrections to raw performance scores, outputting fairer cross-department横向 comparison rankings
- **Benchmark Department Analysis**: Automatically identifies benchmark departments for each dimension, generating gap reports between departments and benchmarks
- **CLI Report Generator**: Supports outputting performance reports in JSON, HTML, and plain text formats
- **Web Visualization Interface**: Interactive ranking tables, radar charts, and bubble charts with department comparison analysis

## Tech Stack

- **Python** (core analysis engine): Data processing, correction scoring, ranking algorithms, report generation
- **Node.js / TypeScript** (Web visualization): Express API server, frontend visualization pages
- **Chart.js** (chart rendering): Radar charts, bubble charts, bar charts

## Quick Start

### Environment Requirements

- Python 3.9+
- Node.js 18+ / npm 9+

### Install Dependencies

```bash
# Python dependencies
cd fair-ranking-optimizer
pip install -r py_engine/requirements.txt

# Node.js dependencies
cd web
npm install
```

### Usage

#### 1. CLI Mode (Generate Analysis Reports)

```bash
cd fair-ranking-optimizer
python py_engine/main.py --input data/sample_departments.csv --output-dir ./output --format html
```

Parameters:
- `--input`: Department data CSV file path (required)
- `--output-dir`: Output directory path (required)
- `--format`: Output format, supports `html`/`json`/`text` (default html)
- `--weights`: Custom weight configuration JSON file (optional)

#### 2. Web Visualization Mode

```bash
cd fair-ranking-optimizer/web
npm run dev
```

Then open http://localhost:3000/ in your browser to view the ranking page.

#### 3. Trigger Analysis and View Results

```bash
curl -X POST http://localhost:3000/api/analyze
curl http://localhost:3000/api/ranking
```

## Data Format

### Input CSV Format

| Field | Type | Description |
|-------|------|-------------|
| dept_name | string | Department name |
| beds | int | Actual open bed count |
| senior_staff_ratio | float | Senior staff ratio (0-1) |
| cmi | float | Case Mix Index |
| total_revenue | float | Total department revenue (10k yuan) |
| drug_ratio | float | Drug revenue ratio (0-1) |
| avg_stay_days | float | Average hospital stay days |
| inpatient_count | int | Inpatient discharge count |
| outpatient_count | int | Outpatient visit count |
| surgery_count | int | Surgery procedure count |

### Sample Data

The project includes `data/sample_departments.csv` with 10 simulated department records, suitable for quick testing.

## Project Structure

```
fair-ranking-optimizer/
├── README.md              # This file
├── .gitignore
├── buymeacoffee.png       # Donation image
├── py_engine/             # Python analysis engine
│   ├── main.py           # CLI main entry
│   ├── requirements.txt
│   ├── config.yaml       # Default configuration
│   ├── py_engine/        # Core package
│   │   ├── __init__.py
│   │   ├── data_loader.py    # Data loading
│   │   ├── scoring.py        # Scoring engine
│   │   ├── ranking.py        # Ranking engine
│   │   ├── reporter.py      # Report generation
│   │   ├── config.py        # Configuration management
│   │   └── utils.py         # Utility functions
│   └── tests/
├── web/                  # Node.js Web visualization
│   ├── package.json
│   ├── tsconfig.json
│   ├── src/
│   │   └── server.ts     # API server
│   ├── public/
│   │   ├── index.html    # Ranking main page
│   │   └── dept.html     # Department comparison page
│   └── data/             # Ranking result data
├── data/
│   └── sample_departments.csv  # Sample data
├── templates/
│   └── report_template.html    # HTML report template
└── example_data/         # Extended sample data
```

## Advanced Configuration

### Custom Weight Configuration

You can specify a custom weight JSON file via the `--weights` parameter:

```bash
python py_engine/main.py \
  --input data/sample_departments.csv \
  --output-dir ./output \
  --weights custom_weights.json
```

`custom_weights.json` format:

```json
{
  "scale_weight": 0.5,
  "talent_weight": 0.3,
  "cmi_weight": 0.2
}
```

### Configuration File

Default configuration is located at `py_engine/config.yaml`, containing:
- Correction coefficient weights
- Output report style configuration
- Benchmark department identification rules

## Docker Deployment (Optional)

To run the analysis engine using Docker:

```bash
# Build image
docker build -t fair-ranking-optimizer ./py_engine

# Run analysis
docker run --rm -v $(pwd)/data:/data fair-ranking-optimizer \
  --input /data/sample_departments.csv \
  --output-dir /data/output \
  --format html
```

## One-Click Run Script

Convenience scripts are provided in the project root:

```bash
# Linux/macOS
chmod +x run.sh
./run.sh

# Windows
run.bat
```

The script automatically completes: Install dependencies → Run analysis → Start Web service.

## More Examples

For detailed usage examples, please refer to [EXAMPLES.md](EXAMPLES.md), including:
- Scenario 1: Basic ranking analysis
- Scenario 2: Custom weight analysis
- Scenario 3: Historical comparison analysis

## Correction Scoring Algorithm Description

### Scale Coefficient

```
Scale Coefficient = log(department bed count / hospital average bed count) normalized to [0.5, 1.5]
```

### Talent Structure Coefficient

```
Talent Structure Coefficient = Department Senior Staff Ratio / Hospital Senior Staff Average
```

### CMI Coefficient

```
CMI Coefficient = (Department CMI / Department Bed Count) / (Hospital CMI / Hospital Bed Count) normalized
```

### Comprehensive Correction Score

```
Comprehensive Correction Score = Scale Coefficient × Weight1 + Talent Structure Coefficient × Weight2 + CMI Coefficient × Weight3
Fair Score = Raw Performance Score × Comprehensive Correction Score
```

Default weight configuration: `Scale Coefficient=0.4, Talent Structure=0.3, CMI=0.3`

## License

MIT License