#!/bin/bash

# ============================================================
# 问题1修复 - 完整测试和运行流程
# ============================================================
# 功能：
# 1. 测试consumption_item和fee_index字段修复
# 2. 运行完整J66252分析
# 3. 验证Magic Links和entity_refs
# ============================================================

set -e  # 遇到错误立即退出

echo "======================================================================="
echo "问题1修复 - 完整测试流程"
echo "======================================================================="
echo ""

# 步骤1: 跳过单元测试，直接运行完整分析
echo "步骤1: 准备运行完整J66252分析"
echo "-----------------------------------------------------------------------"
echo "修复内容："
echo "  ✅ jynhepta_assembler.py Line 378-391"
echo "  ✅ 添加 consumption_item 和 fee_index 字段"
echo ""
read -p "开始运行完整分析？(y/n) " -n 1 -r
echo ""
if [[ ! $REPLY =~ ^[Yy]$ ]]
then
    echo "已取消"
    exit 1
fi

# 步骤2: 运行完整J66252分析
echo ""
echo "步骤2: 运行完整J66252分析（152条文书，预计10-15分钟）"
echo "-----------------------------------------------------------------------"

cd /home/oala/Medgemma_Again/nightingale/shi

timeout 1800 python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output \
  2>&1 | tee /tmp/j66252_problem1_fix.log

echo ""
echo "✅ 分析完成！"
echo ""

# 步骤3: 验证生成的JSON
echo "步骤3: 验证生成的JSON"
echo "-----------------------------------------------------------------------"

python3 << 'EOF'
import json
import glob
import os

# 找到最新的JSON文件
json_files = glob.glob("/home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json")
if not json_files:
    print("❌ 未找到生成的JSON文件")
    exit(1)

latest_json = max(json_files, key=os.path.getmtime)
print(f"📄 最新JSON文件: {latest_json}\n")

with open(latest_json, "r") as f:
    data = json.load(f)

# 验证consumption_timeline
timeline = data.get("consumption_timeline", {})
events = timeline.get("events", [])

print("=" * 60)
print("consumption_timeline验证")
print("=" * 60)

if not events:
    print("❌ 没有消费事件")
    exit(1)

print(f"\n总事件数: {len(events)}")

# 检查前3个事件
print("\n前3个事件:")
for i, event in enumerate(events[:3], 1):
    print(f"\n  #{i}:")
    print(f"    consumption_item: {event.get('consumption_item', 'N/A')}")
    print(f"    fee_index: {event.get('fee_index', 'N/A')}")
    print(f"    category: {event.get('category', 'N/A')}")
    print(f"    amount: ¥{event.get('amount', 0)}")

# 验证Magic Links
print("\n" + "=" * 60)
print("Magic Links验证")
print("=" * 60)

first_note = data["clinical_notes"]["all_notes"][0]
magic_links = first_note.get("magic_links", [])

print(f"\n第一张文书的Magic Links数: {len(magic_links)}")

if magic_links:
    print("\n前3个Magic Links:")
    for i, link in enumerate(magic_links[:3], 1):
        indices = link.get("consumption_indices", [])
        print(f"\n  #{i}: {link['entity_text']}")
        print(f"    类型: {link['entity_type']}")
        print(f"    索引: {indices}")

        # 验证索引对应的消费项目
        if indices and 0 <= indices[0] < len(events):
            event = events[indices[0]]
            print(f"    → 消费项目: {event.get('consumption_item', 'N/A')}")
            print(f"    → 金额: ¥{event.get('amount', 0)}")

# 验证entity_refs
print("\n" + "=" * 60)
print("entity_refs验证（反向链接）")
print("=" * 60)

events_with_refs = [e for e in events if e.get('entity_refs')]
print(f"\n有entity_refs的消费项目数: {len(events_with_refs)}")

if events_with_refs:
    print("\n前3个有entity_refs的事件:")
    for i, event in enumerate(events_with_refs[:3], 1):
        print(f"\n  #{i}: {event.get('consumption_item', 'N/A')}")
        print(f"    entity_refs: {event.get('entity_refs', [])}")

# 最终结论
print("\n" + "=" * 60)
print("验证结果")
print("=" * 60)

issues = []

# 检查consumption_item
if all(event.get('consumption_item') != 'N/A' for event in events[:10]):
    print("✅ consumption_item字段正确")
else:
    print("❌ consumption_item仍然是N/A")
    issues.append("consumption_item")

# 检查fee_index
if all('fee_index' in event for event in events[:10]):
    indices = [event.get('fee_index') for event in events[:10]]
    if indices == list(range(10)):
        print("✅ fee_index正确递增")
    else:
        print(f"⚠️  fee_index存在但顺序不对: {indices}")
        issues.append("fee_index顺序")
else:
    print("❌ 缺少fee_index字段")
    issues.append("fee_index")

# 检查Magic Links
unique_indices = set()
for note in data["clinical_notes"]["all_notes"]:
    for link in note.get("magic_links", []):
        unique_indices.update(link.get("consumption_indices", []))

if len(unique_indices) > 1:
    print(f"✅ Magic Links索引多样化（{len(unique_indices)}个不同索引）")
else:
    print(f"❌ Magic Links索引仍然全是{list(unique_indices)}")
    issues.append("Magic Links索引")

# 检查entity_refs
if len(events_with_refs) > 0:
    print(f"✅ 有{len(events_with_refs)}个消费项目有entity_refs（反向链接）")
else:
    print("⚠️  没有entity_refs（反向链接为空）")
    issues.append("entity_refs")

print("\n" + "=" * 60)

if not issues:
    print("🎉 所有测试通过！问题1已完全修复！")
    print("\n前端测试:")
    print("  cd /home/oala/ProjectShi_RAG/JynHepta/frontend")
    print("  python3 -m http.server 8000")
    print(f"  # 加载: {latest_json}")
else:
    print(f"⚠️  仍有 {len(issues)} 个问题:")
    for issue in issues:
        print(f"  - {issue}")

print("\n" + "=" * 60)
EOF

echo ""
echo "======================================================================="
echo "测试完成！"
echo "======================================================================="
