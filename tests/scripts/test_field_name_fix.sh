#!/usr/bin/bash
# 测试字段名修复

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

echo "============================================================"
echo "测试字段名修复（'项目名称' vs '消费项目'）"
echo "============================================================"

echo -e "\n[1/2] 运行J66252完整分析..."
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output \
  2>&1 | tee /tmp/j66252_field_fix_test.log

echo -e "\n[2/2] 验证Magic Links结果..."
python3 << 'EOF'
import json

json_file = "/home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_" + \
            "$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json | head -1 | cut -d'_' -f5)"

# 读取最新生成的JSON
import os
latest_files = sorted([f for f in os.listdir("/home/oala/ProjectShi_RAG/output")
                      if f.startswith("JynHepta_Analysis_J66252_")],
                     reverse=True)

if not latest_files:
    print("❌ 未找到输出JSON文件")
    exit(1)

json_path = f"/home/oala/ProjectShi_RAG/output/{latest_files[0]}"

with open(json_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

magic_links = data.get('magic_links', {})
forward_links = magic_links.get('forward_links', {})
backward_links = magic_links.get('backward_links', {})

print("="*60)
print("✅ Magic Links验证结果")
print("="*60)

print(f"\n📊 统计:")
print(f"   • entities_matched: {magic_links.get('entities_matched', 0)}")
print(f"   • forward_links_count: {len(forward_links)}")
print(f"   • backward_links_count: {len(backward_links)}")

# 检查关键测试
if len(forward_links) > 0:
    print(f"\n✅ 成功! 生成了 {len(forward_links)} 个Magic Links")

    # 显示前5个
    print(f"\n前5个Magic Links:")
    for i, (entity, indices) in enumerate(list(forward_links.items())[:5], 1):
        print(f"   {i}. '{entity}' → fee_index {indices}")

    # 检查index 0的占比
    if '0' in backward_links:
        index_0_count = len(backward_links['0'])
        total_links = len(forward_links)
        ratio = index_0_count / total_links * 100 if total_links > 0 else 0
        print(f"\n⚠️  Index 0占比: {index_0_count}/{total_links} ({ratio:.1f}%)")

        if ratio > 50:
            print(f"   ⚠️  警告: Index 0占比过高，可能仍有'黑洞'问题")
        else:
            print(f"   ✅ Index 0占比合理")
    else:
        print(f"\n✅ Index 0没有entity_refs (完美!)")

else:
    print(f"\n❌ 失败! 仍然0个Magic Links")
    print(f"   请检查日志: /tmp/j66252_field_fix_test.log")

print("\n" + "="*60)
EOF

echo -e "\n============================================================"
echo "测试完成"
echo "============================================================"
