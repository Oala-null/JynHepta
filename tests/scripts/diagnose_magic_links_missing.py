#!/usr/bin/env python3
"""
诊断：为什么Magic Links在日志中显示113个，但JSON中是0个
"""

import json
import glob
import os

# 找到最新的J66252 JSON文件
json_files = glob.glob("/home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json")
if not json_files:
    print("❌ 未找到J66252 JSON文件")
    exit(1)

latest_json = max(json_files, key=os.path.getmtime)
print(f"📄 检查文件: {os.path.basename(latest_json)}\n")

with open(latest_json, "r") as f:
    data = json.load(f)

print("=" * 70)
print("问题诊断：113个Magic Links去哪了？")
print("=" * 70)

# 1. 检查clinical_notes结构
clinical_notes = data.get("clinical_notes", {})
all_notes = clinical_notes.get("all_notes", [])

print(f"\n1. 文书卡片数量: {len(all_notes)}")

if all_notes:
    print("\n2. 前3张卡片的结构:")
    for i, card in enumerate(all_notes[:3], 1):
        print(f"\n   卡片#{i}:")
        print(f"      title: {card.get('title', 'N/A')}")
        print(f"      sections数: {len(card.get('sections', []))}")
        print(f"      magic_links字段存在: {'magic_links' in card}")
        if 'magic_links' in card:
            print(f"      magic_links数量: {len(card['magic_links'])}")
        else:
            print(f"      ❌ 没有magic_links字段！")

# 3. 检查所有卡片的magic_links
print("\n" + "=" * 70)
print("3. 所有卡片的Magic Links统计:")
print("=" * 70)

for i, card in enumerate(all_notes):
    magic_links = card.get('magic_links', [])
    title = card.get('title', f'卡片{i}')
    if len(magic_links) > 0:
        print(f"   ✅ {title}: {len(magic_links)} 个链接")
    else:
        print(f"   ❌ {title}: 0 个链接")

# 4. 检查consumption_timeline
print("\n" + "=" * 70)
print("4. consumption_timeline检查:")
print("=" * 70)

timeline = data.get("consumption_timeline", {})
events = timeline.get("events", [])

print(f"   总消费项目数: {len(events)}")

# 检查有entity_refs的项目
events_with_refs = [e for e in events if e.get('entity_refs')]
print(f"   有entity_refs的项目数: {len(events_with_refs)}")

if events_with_refs:
    print(f"\n   前3个有entity_refs的项目:")
    for i, event in enumerate(events_with_refs[:3], 1):
        print(f"      #{i}: fee_index={event.get('fee_index')}, "
              f"项目={event.get('consumption_item')[:20]}..., "
              f"refs数={len(event.get('entity_refs', []))}")

# 5. 最终诊断
print("\n" + "=" * 70)
print("诊断结论:")
print("=" * 70)

total_magic_links = sum(len(card.get('magic_links', [])) for card in all_notes)

if total_magic_links == 0:
    print("❌ 所有文书卡片都没有magic_links字段或字段为空")
    print("\n可能原因：")
    print("   1. _add_magic_links_to_notes() 没有被调用")
    print("   2. entities 或 forward_links 为空（被条件判断跳过）")
    print("   3. entity的source_stages与卡片的title不匹配")
    print("\n建议：")
    print("   - 检查日志中是否有 \"为文书卡片添加Magic Links...\"")
    print("   - 检查日志中entities和forward_links的数量")
    print("   - 检查NER提取的entities的source_stages字段")
else:
    print(f"✅ 找到 {total_magic_links} 个Magic Links")

if len(events_with_refs) == 0:
    print("\n❌ 所有消费项目都没有entity_refs（反向链接）")
    print("\n可能原因：")
    print("   - backward_links为空（阈值过高，没有匹配成功）")
else:
    print(f"\n✅ 有 {len(events_with_refs)} 个消费项目有entity_refs")

print("\n" + "=" * 70)
