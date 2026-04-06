/**
 * 科室绩效公平可比排名系统 - Node.js Web API服务器
 * Express服务器提供REST API接口
 */

import express, { Request, Response, NextFunction } from 'express';
import cors from 'cors';
import { spawn } from 'child_process';
import * as path from 'path';
import * as fs from 'fs';

const app = express();
const PORT = process.env.PORT || 3000;

// 中间件
app.use(cors());
app.use(express.json());
app.use(express.static(path.join(__dirname, '../public')));

// 日志中间件
app.use((req: Request, res: Response, next: NextFunction) => {
    const timestamp = new Date().toISOString();
    console.log(`[${timestamp}] ${req.method} ${req.path}`);
    next();
});

// 路径配置
const PROJECT_ROOT = path.join(__dirname, '../..');
const PY_ENGINE_OUTPUT = path.join(PROJECT_ROOT, 'py_engine', 'output');
const PY_ENGINE_DATA = path.join(PROJECT_ROOT, 'py_engine', 'data');
const WEB_DATA = path.join(__dirname, '../data');

// 确保web/data目录存在
if (!fs.existsSync(WEB_DATA)) {
    fs.mkdirSync(WEB_DATA, { recursive: true });
}

/**
 * GET /api/ranking
 * 返回科室排名数据
 */
app.get('/api/ranking', (req: Request, res: Response) => {
    try {
        const rankingJsonPath = path.join(PY_ENGINE_OUTPUT, 'ranking_result.json');

        if (!fs.existsSync(rankingJsonPath)) {
            res.status(404).json({
                error: '排名数据不存在，请先运行分析',
                hint: 'POST /api/analyze'
            });
            return;
        }

        const rankingData = JSON.parse(fs.readFileSync(rankingJsonPath, 'utf-8'));
        res.json(rankingData);
    } catch (error) {
        console.error('读取排名数据失败:', error);
        res.status(500).json({ error: '读取排名数据失败' });
    }
});

/**
 * GET /api/benchmark/:deptName
 * 返回某科室与各维度标杆的对比数据
 */
app.get('/api/benchmark/:deptName', (req: Request, res: Response) => {
    try {
        const { deptName } = req.params;
        const rankingJsonPath = path.join(PY_ENGINE_OUTPUT, 'ranking_result.json');

        if (!fs.existsSync(rankingJsonPath)) {
            res.status(404).json({
                error: '排名数据不存在，请先运行分析',
                hint: 'POST /api/analyze'
            });
            return;
        }

        const rankingData = JSON.parse(fs.readFileSync(rankingJsonPath, 'utf-8'));

        // 查找指定科室
        const dept = rankingData.departments.find((d: any) => d.dept_name === deptName);
        if (!dept) {
            res.status(404).json({
                error: `科室 "${deptName}" 不存在`,
                available: rankingData.departments.map((d: any) => d.dept_name)
            });
            return;
        }

        // 构建标杆对比数据
        const benchmarkComparison: {
            dept_name: string;
            raw_rank: number;
            fair_rank: number;
            rank_change: number;
            fair_score: number;
            benchmarks: Record<string, any>;
            metrics: Record<string, any>;
        } = {
            dept_name: dept.dept_name,
            raw_rank: dept.raw_rank,
            fair_rank: dept.fair_rank,
            rank_change: dept.rank_change,
            fair_score: dept.fair_score,
            benchmarks: {},
            metrics: {}
        };

        // 对比各维度与标杆
        const metricKeys = ['beds', 'senior_staff_ratio', 'cmi', 'total_revenue', 'drug_ratio', 'avg_stay_days'];
        const metricNames: Record<string, string> = {
            beds: '床位数',
            senior_staff_ratio: '高级职称占比',
            cmi: '病例组合指数(CMI)',
            total_revenue: '总收入',
            drug_ratio: '药占比',
            avg_stay_days: '平均住院日'
        };

        for (const metric of metricKeys) {
            if (metric in dept && dept[metric] !== undefined) {
                // 找出该指标的标杆科室
                let bestDept: any = null;
                let bestValue = metric === 'drug_ratio' || metric === 'avg_stay_days'
                    ? Infinity  // 这两个指标越小越好
                    : -Infinity;  // 其他指标越大越好

                for (const d of rankingData.departments) {
                    if (d[metric] !== undefined) {
                        if (metric === 'drug_ratio' || metric === 'avg_stay_days') {
                            if (d[metric] < bestValue) {
                                bestValue = d[metric];
                                bestDept = d;
                            }
                        } else {
                            if (d[metric] > bestValue) {
                                bestValue = d[metric];
                                bestDept = d;
                            }
                        }
                    }
                }

                if (bestDept && bestDept.dept_name !== deptName) {
                    const deptValue = dept[metric];
                    const benchValue = bestDept[metric];
                    const diffPct = benchValue !== 0
                        ? ((deptValue - benchValue) / benchValue * 100)
                        : 0;

                    benchmarkComparison.metrics[metric] = {
                        name: metricNames[metric] || metric,
                        dept_value: deptValue,
                        bench_value: benchValue,
                        bench_dept: bestDept.dept_name,
                        diff_pct: Math.round(diffPct * 10) / 10,
                        status: diffPct > 0 ? 'above' : diffPct < 0 ? 'below' : 'equal'
                    };
                }
            }
        }

        res.json(benchmarkComparison);
    } catch (error) {
        console.error('获取标杆对比数据失败:', error);
        res.status(500).json({ error: '获取标杆对比数据失败' });
    }
});

/**
 * GET /api/departments
 * 返回科室列表（含基本信息）
 */
app.get('/api/departments', (req: Request, res: Response) => {
    try {
        const rankingJsonPath = path.join(PY_ENGINE_OUTPUT, 'ranking_result.json');

        if (!fs.existsSync(rankingJsonPath)) {
            // 如果没有排名数据，尝试读取原始CSV
            const sampleCsvPath = path.join(PROJECT_ROOT, 'data', 'sample_departments.csv');
            if (fs.existsSync(sampleCsvPath)) {
                const csvContent = fs.readFileSync(sampleCsvPath, 'utf-8');
                const lines = csvContent.trim().split('\n');
                const headers = lines[0].split(',');
                const departments = [];

                for (let i = 1; i < lines.length; i++) {
                    const values = lines[i].split(',');
                    const dept: any = {};
                    for (let j = 0; j < headers.length; j++) {
                        dept[headers[j].trim()] = isNaN(Number(values[j])) ? values[j].trim() : Number(values[j]);
                    }
                    departments.push(dept);
                }

                res.json({
                    hospital_name: '某医院',
                    total_departments: departments.length,
                    departments: departments
                });
                return;
            }

            res.status(404).json({
                error: '科室数据不存在',
                hint: '请确保 data/sample_departments.csv 存在'
            });
            return;
        }

        const rankingData = JSON.parse(fs.readFileSync(rankingJsonPath, 'utf-8'));
        res.json({
            hospital_name: rankingData.hospital_name,
            total_departments: rankingData.total_departments,
            departments: rankingData.departments.map((d: any) => ({
                dept_name: d.dept_name,
                beds: d.beds,
                senior_staff_ratio: d.senior_staff_ratio,
                cmi: d.cmi,
                total_revenue: d.total_revenue,
                fair_rank: d.fair_rank,
                is_benchmark: d.is_benchmark
            }))
        });
    } catch (error) {
        console.error('获取科室列表失败:', error);
        res.status(500).json({ error: '获取科室列表失败' });
    }
});

/**
 * POST /api/analyze
 * 触发Python分析并返回结果
 */
app.post('/api/analyze', (req: Request, res: Response) => {
    const inputPath = path.join(PROJECT_ROOT, 'data', 'sample_departments.csv');
    const outputDir = PY_ENGINE_OUTPUT;
    const webDataDir = WEB_DATA;

    // 验证输入文件
    if (!fs.existsSync(inputPath)) {
        res.status(400).json({
            error: '输入文件不存在',
            path: inputPath
        });
        return;
    }

    console.log(`[分析] 启动Python分析: ${inputPath} -> ${outputDir}`);

    // 确保输出目录存在
    if (!fs.existsSync(outputDir)) {
        fs.mkdirSync(outputDir, { recursive: true });
    }

    const pythonProcess = spawn('python', [
        path.join(PROJECT_ROOT, 'py_engine', 'main.py'),
        '--input', inputPath,
        '--output-dir', outputDir,
        '--format', 'json'
    ], {
        cwd: path.join(PROJECT_ROOT, 'py_engine')
    });

    let stdout = '';
    let stderr = '';

    pythonProcess.stdout.on('data', (data) => {
        stdout += data.toString();
    });

    pythonProcess.stderr.on('data', (data) => {
        stderr += data.toString();
    });

    pythonProcess.on('close', (code) => {
        console.log(`[分析] Python进程退出，代码: ${code}`);

        if (code !== 0) {
            console.error('[分析] stderr:', stderr);
            res.status(500).json({
                error: 'Python分析失败',
                details: stderr || stdout
            });
            return;
        }

        // 读取生成的排名结果
        const rankingJsonPath = path.join(outputDir, 'ranking_result.json');
        if (fs.existsSync(rankingJsonPath)) {
            // 同时复制一份到web/data供Web使用
            const webRankingPath = path.join(webDataDir, 'ranking_result.json');
            fs.copyFileSync(rankingJsonPath, webRankingPath);
            console.log(`[分析] 结果已复制到: ${webRankingPath}`);

            const rankingData = JSON.parse(fs.readFileSync(rankingJsonPath, 'utf-8'));
            res.json({
                success: true,
                message: '分析完成',
                data: rankingData
            });
        } else {
            res.status(500).json({
                error: '分析完成但未生成结果文件',
                stdout: stdout
            });
        }
    });

    pythonProcess.on('error', (error) => {
        console.error('[分析] 启动Python进程失败:', error);
        res.status(500).json({
            error: '启动Python进程失败',
            details: error.message
        });
    });
});

/**
 * GET /api/health
 * 健康检查
 */
app.get('/api/health', (req: Request, res: Response) => {
    res.json({
        status: 'ok',
        timestamp: new Date().toISOString(),
        paths: {
            py_output: PY_ENGINE_OUTPUT,
            web_data: WEB_DATA
        }
    });
});

// 捕获未处理错误
app.use((err: Error, req: Request, res: Response, next: NextFunction) => {
    console.error('[错误]', err);
    res.status(500).json({
        error: '服务器内部错误',
        message: err.message
    });
});

// 启动服务器
app.listen(PORT, () => {
    console.log(`
========================================
  科室绩效公平可比排名系统 - Web服务器
========================================
  服务器地址: http://localhost:${PORT}
  API文档:    http://localhost:${PORT}/api/health

  可用API端点:
  - GET  /api/ranking       - 获取排名数据
  - GET  /api/benchmark/:deptName - 获取科室标杆对比
  - GET  /api/departments   - 获取科室列表
  - POST /api/analyze       - 触发Python分析
  - GET  /api/health        - 健康检查
========================================
    `);
});

export default app;