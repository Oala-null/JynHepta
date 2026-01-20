#!/bin/bash
# JynHepta v3.1 推理启动脚本

echo "=========================================="
echo "🚀 JynHepta v3.1 推理启动"
echo "=========================================="

echo ""
echo "启动方式选择："
echo "1. 前台运行（可实时查看进度，终端关闭则停止）"
echo "2. 后台运行（推荐，可关闭终端）"
echo ""
read -p "请选择 (1/2): " choice

if [ "$choice" = "1" ]; then
    echo ""
    echo "🔄 前台启动推理..."
    ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && python3 remote_runner.py"'
elif [ "$choice" = "2" ]; then
    echo ""
    echo "🔄 后台启动推理..."
    ssh Administrator@192.168.31.196 'wsl bash -c "source /mnt/c/Users/Administrator/gnosis_env/bin/activate && cd /mnt/f/gnosis_project && nohup python3 remote_runner.py > inference.log 2>&1 &"'

    sleep 3

    echo ""
    echo "✅ 推理已在后台启动"
    echo ""
    echo "监控命令："
    echo "  ssh Administrator@192.168.31.196 'wsl tail -f /mnt/f/gnosis_project/inference.log'"
    echo ""
    echo "检查输出："
    echo "  ssh Administrator@192.168.31.196 'wsl ls -lh /mnt/f/gnosis_project/output/'"
else
    echo "❌ 无效选择"
    exit 1
fi

echo ""
echo "=========================================="
echo "✅ 启动完成"
echo "=========================================="
