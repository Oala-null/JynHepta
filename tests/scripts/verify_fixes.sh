#!/bin/bash
# 验证JSON提取修复后,重新测试J66252患者NER+语义匹配

echo "========================================="
echo "JSON提取修复验证测试"
echo "========================================="
echo ""

# 工作目录
cd /home/oala/Medgemma_Again/nightingale/shi

# 激活环境
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

# 清理旧日志
rm -f /tmp/j66252_test.log
rm -f /tmp/j66252_full_test.log
rm -f /tmp/k03341_test.log

echo "✅ 修复内容:"
echo "   1. max_tokens: 1500 → 3000 (避免JSON截断)"
echo "   2. 添加markdown代码块处理 (\`\`\`json...\`\`\`)"
echo "   3. 添加截断恢复逻辑"
echo ""

echo "开始测试J66252患者 (152条文书, 117条费用)..."
echo ""

# 运行完整测试
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output \
  2>&1 | tee /tmp/j66252_test.log

echo ""
echo "========================================="
echo "测试完成"
echo "========================================="
echo ""

# 检查结果
if [ -f "/tmp/j66252_test.log" ]; then
    echo "📊 NER提取统计:"
    grep "实体类型分布:" /tmp/j66252_test.log || echo "   (未找到统计信息)"
    grep "可匹配实体:" /tmp/j66252_test.log || echo "   (未找到匹配统计)"
    echo ""

    echo "🔗 语义匹配结果:"
    grep "Magic Links:" /tmp/j66252_test.log || echo "   (未找到Magic Links统计)"
    echo ""

    echo "⚠️ 错误检查:"
    grep -c "无法从MedGemma响应中提取JSON" /tmp/j66252_test.log | \
      xargs -I {} echo "   JSON提取失败: {} 次"
    echo ""

    echo "📁 输出文件:"
    ls -lht /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252*.json 2>/dev/null | head -1 || \
      echo "   (未生成输出文件)"
fi
