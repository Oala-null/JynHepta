#!/usr/bin/bash
# 测试语义匹配优化效果

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

echo "============================================================"
echo "测试语义匹配生产级优化"
echo "============================================================"

echo -e "\n优化内容:"
echo "  1. 黑名单过滤：过滤生命体征、查体描述等临床噪音"
echo "  2. 类别硬约束：MEDICATION必须匹配'药'类，TEST必须匹配'检查'类"
echo "  3. 动态阈值：MEDICATION 0.65, TEST 0.55, PROCEDURE 0.40"

echo -e "\n[1/2] 快速测试（5条文书）..."
python3 /home/oala/ProjectShi_RAG/JynHepta/quick_ner_test.py 2>&1 | tee /tmp/optimization_quick_test.log

echo -e "\n[2/2] 分析测试结果..."
python3 << 'EOF'
import re

log_file = "/tmp/optimization_quick_test.log"

with open(log_file, 'r', encoding='utf-8') as f:
    content = f.read()

print("="*60)
print("优化效果分析")
print("="*60)

# 提取统计
links_match = re.search(r'双向链接: (\d+) 正向, (\d+) 反向', content)
if links_match:
    forward = int(links_match.group(1))
    backward = int(links_match.group(2))
    print(f"\n✅ Magic Links生成:")
    print(f"   • 正向链接: {forward}")
    print(f"   • 反向链接: {backward}")

# 提取匹配示例
print(f"\n📊 匹配示例:")
matches = re.findall(r'(\d+)\. (.+?) → (.+?)\n\s+分数: ([\d.]+), 类型: (\w+)', content)
for i, (num, entity, item, score, match_type) in enumerate(matches[:5], 1):
    print(f"   {i}. '{entity}' → '{item}'")
    print(f"      分数: {score}, 类型: {match_type}")

print("\n" + "="*60)
print("预期改进:")
print("  - 体征数据（如'36.5℃', '120/80mmHg'）应被过滤")
print("  - 药品实体只匹配'药品'类别的消费项目")
print("  - 检查实体只匹配'检查'类别的消费项目")
print("  - 噪音链接数量显著减少")
print("="*60)
EOF

echo -e "\n提示: 若要运行完整分析（152条文书），请执行:"
echo "  python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \\"
echo "    --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \\"
echo "    --out /home/oala/ProjectShi_RAG/output \\"
echo "    2>&1 | tee /tmp/j66252_optimized.log"

echo -e "\n============================================================"
echo "测试完成"
echo "============================================================"
