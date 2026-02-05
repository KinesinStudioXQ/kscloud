@echo off
chcp 65001 >nul
echo ============================================
echo KinesinStudio 后端服务启动脚本
echo ============================================
echo.

REM 检查 Python 是否安装
python --version >nul 2>&1
if errorlevel 1 (
    echo 错误: 未找到 Python，请确保已安装 Python 3.9+
    pause
    exit /b 1
)

REM 启动基础服务 (端口 8001)
echo [1/2] 启动基础服务 (端口 8001)...
start "KinesinStudio Base Service" cmd /c "cd /d %~dp0base-service && python main.py"

REM 等待服务启动
timeout /t 2 /nobreak >nul

REM 启动绘图服务 (端口 8002)
echo [2/2] 启动绘图服务 (端口 8002)...
start "KinesinStudio Plot Service" cmd /c "cd /d %~dp0plot-service && python main.py"

echo.
echo ============================================
echo 服务启动完成！
echo - 基础服务: http://localhost:8001
echo - 绘图服务: http://localhost:8002
echo - 健康检查: http://localhost:8001/health, http://localhost:8002/health
echo ============================================
echo.
echo 按任意键退出...
pause >nul
