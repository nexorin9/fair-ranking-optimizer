@echo off
REM 科室绩效公平可比排名系统 - Windows运行脚本

echo ==========================================
echo 科室绩效公平可比排名系统
echo ==========================================

cd /d "%~dp0"

REM 安装Python依赖
echo [1/3] 安装Python依赖...
pip install -r py_engine/requirements.txt -q

REM 运行分析
echo [2/3] 运行绩效分析...
python py_engine/main.py --input data/sample_departments.csv --output-dir ./output --format html

REM 完成
echo [3/3] 分析完成！报告已生成到 output 目录
echo.
echo 如需启动Web可视化，请运行：
echo   cd web ^&^& npm install ^&^& npm start
echo.
echo 或使用一行命令：
echo   run.bat