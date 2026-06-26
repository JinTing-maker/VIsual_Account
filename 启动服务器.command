#!/bin/bash

# 会计核算系统启动脚本
# 双击运行或在终端执行

echo "======================================"
echo "    会计核算系统启动中..."
echo "======================================"
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR/account_system"

# 配置：指定要使用的 conda 环境名称（留空则自动检测）
CONDA_ENV_NAME="vibe_code"

# 检查是否已在虚拟环境中
if [[ -n "$CONDA_DEFAULT_ENV" ]]; then
    # 已在 conda 环境中
    if [[ "$CONDA_DEFAULT_ENV" == "$CONDA_ENV_NAME" ]] || [[ -z "$CONDA_ENV_NAME" ]]; then
        echo "✓ 使用当前 conda 环境: $CONDA_DEFAULT_ENV"
    else
        echo "提示: 当前 conda 环境 $CONDA_DEFAULT_ENV，切换到 $CONDA_ENV_NAME..."
        eval "$(conda shell.bash hook)"
        conda activate "$CONDA_ENV_NAME" 2>/dev/null
        if [ $? -eq 0 ]; then
            echo "✓ 已激活 conda 环境: $CONDA_DEFAULT_ENV"
        else
            echo "⚠ 无法激活 $CONDA_ENV_NAME，使用当前环境: $CONDA_DEFAULT_ENV"
        fi
    fi
elif [[ -n "$VIRTUAL_ENV" ]]; then
    echo "✓ 使用当前虚拟环境: $(basename $VIRTUAL_ENV)"
else
    # 尝试激活指定的 conda 环境
    if command -v conda &> /dev/null; then
        if [[ -n "$CONDA_ENV_NAME" ]]; then
            echo "正在激活 conda 环境: $CONDA_ENV_NAME"
            eval "$(conda shell.bash hook)"
            conda activate "$CONDA_ENV_NAME" 2>/dev/null
            if [ $? -eq 0 ]; then
                echo "✓ 已激活 conda 环境: $CONDA_DEFAULT_ENV"
            else
                echo "⚠ 无法激活 $CONDA_ENV_NAME，使用系统 Python"
            fi
        fi
    elif [[ -d "venv" ]]; then
        echo "✓ 激活项目虚拟环境..."
        source venv/bin/activate
    else
        echo "提示: 使用系统 Python 环境"
    fi
fi

# 显示 Python 版本
echo "✓ Python: $(python3 --version)"

# 检查依赖是否已安装
python3 -c "import fastapi" 2>/dev/null
if [ $? -ne 0 ]; then
    echo ""
    echo "正在安装依赖包..."
    pip3 install -q fastapi uvicorn pydantic
    if [ $? -ne 0 ]; then
        echo "❌ 安装依赖失败"
        read -p "按回车键退出..."
        exit 1
    fi
    echo "✓ 依赖安装完成"
fi

echo ""
echo "======================================"
echo "    服务器启动中..."
echo "======================================"
echo ""

# 启动服务器
echo "访问地址: http://localhost:8010"
echo ""
echo "提示: 按 Ctrl+C 停止服务器"
echo ""

# 延迟打开浏览器
sleep 2 && open "http://localhost:8010" &

# 启动FastAPI
python3 -m uvicorn app:app --host 0.0.0.0 --port 8010 --reload

# 退出提示
echo ""
echo "服务器已停止"
read -p "按回车键退出..."