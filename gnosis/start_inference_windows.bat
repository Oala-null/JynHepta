@echo off
REM JynHepta v3.1 Windows 推理启动脚本

echo ============================================================
echo 🚀 JynHepta v3.1 Windows 原生推理启动
echo ============================================================
echo.

REM 切换到工作目录
cd /d F:\gnosis_project

REM 检查 Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Python 未安装或不在 PATH 中
    pause
    exit /b 1
)

REM 检查数据文件
if not exist "data\processed_inference_data.json" (
    echo ❌ 数据文件不存在: data\processed_inference_data.json
    pause
    exit /b 1
)

REM 检查模型目录
if not exist "models\Qwen2.5-32B-Instruct-AWQ" (
    echo ❌ 模型目录不存在: models\Qwen2.5-32B-Instruct-AWQ
    echo 请先完成模型下载
    pause
    exit /b 1
)

REM 确保输出目录存在
if not exist "output" mkdir output

echo.
echo 选择运行方式:
echo 1. 前台运行 (可实时查看进度，不可关闭窗口)
echo 2. 后台运行 (推荐，可关闭窗口)
echo.
set /p choice=请选择 (1/2):

if "%choice%"=="1" (
    echo.
    echo 🔄 前台启动推理...
    python remote_runner_windows.py
) else if "%choice%"=="2" (
    echo.
    echo 🔄 后台启动推理...
    start /b python remote_runner_windows.py > inference.log 2>&1
    timeout /t 3 >nul
    echo.
    echo ✅ 推理已在后台启动
    echo.
    echo 监控命令:
    echo   powershell -Command "Get-Content inference.log -Tail 30 -Wait"
    echo.
    echo 检查输出:
    echo   dir output
) else (
    echo ❌ 无效选择
    pause
    exit /b 1
)

echo.
echo ============================================================
echo ✅ 启动完成
echo ============================================================
pause
