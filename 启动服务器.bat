@echo off
chcp 65001 >nul
title 会计核算系统

echo ======================================
echo     会计核算系统启动中...
echo ======================================
echo.

cd /d "%~dp0account_system"

REM 检查Python是否存在
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到 Python，请先安装 Python3
    echo    访问 https://www.python.org/downloads/ 下载安装
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version') do echo ✓ %%i

REM 检查是否已在虚拟环境中
if defined VIRTUAL_ENV (
    echo ✓ 使用当前虚拟环境: %VIRTUAL_ENV%
) else if exist "venv\Scripts\activate.bat" (
    echo ✓ 激活现有虚拟环境...
    call venv\Scripts\activate.bat
) else (
    echo 提示: 使用系统Python环境
)

REM 检查依赖是否已安装
python -c "import fastapi" >nul 2>&1
if errorlevel 1 (
    echo.
    echo 正在安装依赖包...
    pip install -q fastapi uvicorn pydantic
    if errorlevel 1 (
        echo ❌ 安装依赖失败
        pause
        exit /b 1
    )
    echo ✓ 依赖安装完成
)

echo.
echo ======================================
echo     服务器启动中...
echo ======================================
echo.

echo 访问地址: http://localhost:8010
echo.
echo 提示: 按 Ctrl+C 停止服务器
echo.

REM 延迟打开浏览器
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://localhost:8010"

REM 启动FastAPI
python -m uvicorn app:app --host 0.0.0.0 --port 8010 --reload

echo.
echo 服务器已停止
pause