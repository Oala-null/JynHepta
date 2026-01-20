#!/bin/bash
# JynHepta v3.1 监控与自动启动脚本

echo "=========================================="
echo "🔍 JynHepta v3.1 状态监控"
echo "=========================================="

# 检查模型下载状态
echo ""
echo "1️⃣ 检查模型下载进度..."
ssh Administrator@192.168.31.196 'wsl bash -c "
if [ -d /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ ]; then
    echo \"   ✅ 模型目录已创建\"
    file_count=\$(ls -1 /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ 2>/dev/null | wc -l)
    echo \"   📂 文件数量: \$file_count\"

    if [ -f /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ/config.json ]; then
        echo \"   ✅ config.json 已下载\"
    fi

    if [ -f /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ/tokenizer.json ]; then
        echo \"   ✅ tokenizer.json 已下载\"
    fi

    shard_count=\$(ls -1 /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ/model-*.safetensors 2>/dev/null | wc -l)
    echo \"   📦 模型分片: \$shard_count / 5\"

    if [ \$shard_count -eq 5 ] && [ -f /mnt/f/gnosis_project/models/Qwen2.5-32B-Instruct-AWQ/config.json ]; then
        echo \"   🎉 模型下载完成！\"
        exit 0
    else
        echo \"   ⏳ 模型下载中...\"
        exit 1
    fi
else
    echo \"   ⚠️  模型目录不存在\"
    exit 1
fi
"'

MODEL_READY=$?

# 检查下载日志
echo ""
echo "2️⃣ 查看下载日志（最后10行）..."
ssh Administrator@192.168.31.196 'wsl tail -10 /mnt/f/gnosis_project/modelscope_download.log 2>&1'

echo ""
if [ $MODEL_READY -eq 0 ]; then
    echo "=========================================="
    echo "✅ 模型准备就绪！可以启动推理"
    echo "=========================================="
    echo ""
    echo "启动推理命令："
    echo "bash start_inference.sh"
else
    echo "=========================================="
    echo "⏳ 模型下载中，请稍后再试"
    echo "=========================================="
    echo ""
    echo "继续监控命令："
    echo "bash monitor_and_launch.sh"
fi
