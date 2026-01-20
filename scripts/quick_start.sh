#!/bin/bash
# JynHepta 快速启动脚本 (简化版)
# 假设您已手动激活虚拟环境

set -e

echo "🚀 JynHepta 快速启动"
echo ""

# 检查虚拟环境
if [ -z "$VIRTUAL_ENV" ]; then
    echo "❌ 请先激活虚拟环境:"
    echo "   source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate"
    exit 1
fi

echo "✅ 虚拟环境: $VIRTUAL_ENV"
echo ""

# 运行分析
cd /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta

python3 guideline_rag_v6_3_jynhepta.py K03341 \
    --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
    --out /home/oala/ProjectShi_RAG/output

echo ""
echo "✅ 完成! 查看结果:"
echo "   ls -lt /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_*.json"
