#!/bin/bash
# 运行JynHepta分析并验证bundle_refs功能

set -e  # 遇到错误立即退出

echo "=================================================="
echo "🚀 运行JynHepta分析并验证bundle_refs功能"
echo "=================================================="
echo ""

# 切换到正确的工作目录
cd /home/oala/Medgemma_Again/nightingale/shi

# 激活虚拟环境
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

# 设置离线模式
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1

echo "📊 开始分析患者 J66252..."
echo "⏱️  预计需要 5-10 分钟，请耐心等待..."
echo ""

# 记录开始时间
START_TIME=$(date +%s)

# 运行分析（添加日志输出）
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output 2>&1 | tee /tmp/jynhepta_run.log

# 记录结束时间
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))

echo ""
echo "✅ 分析完成！耗时: ${DURATION}秒"
echo ""

# 运行验证脚本
echo "🔍 开始验证bundle_refs功能..."
echo ""

bash /home/oala/ProjectShi_RAG/JynHepta/check_bundle_refs.sh

echo ""
echo "=================================================="
echo "✅ 所有步骤完成！"
echo "=================================================="
echo ""
echo "📂 输出文件位置:"
LATEST_FILE=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json | head -1)
echo "   $LATEST_FILE"
echo ""
echo "🌐 下一步: 在浏览器中打开前端并加载此文件"
echo "   file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html"
echo ""
