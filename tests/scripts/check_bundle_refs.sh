#!/bin/bash
# 检查最新生成的JSON文件中的bundle_refs

LATEST_FILE=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json | head -1)

echo "=================================================="
echo "检查最新JSON文件的bundle_refs功能"
echo "=================================================="
echo ""
echo "📄 文件: $LATEST_FILE"
echo "📅 生成时间: $(stat -c %y "$LATEST_FILE" | cut -d'.' -f1)"
echo ""

# 检查是否包含context_bundles
echo "🔍 检查 context_bundles 字段..."
if python3 -c "import json; d=json.load(open('$LATEST_FILE')); exit(0 if 'context_bundles' in d else 1)"; then
    BUNDLE_COUNT=$(python3 -c "import json; d=json.load(open('$LATEST_FILE')); print(len(d.get('context_bundles', [])))")
    echo "   ✅ context_bundles 存在: $BUNDLE_COUNT 个上下文块"
else
    echo "   ❌ context_bundles 不存在（需要v2.2或更高版本）"
    exit 1
fi

# 检查consumption_timeline中的bundle_refs
echo ""
echo "🔍 检查 consumption_timeline.events 中的 bundle_refs..."
python3 << 'EOF'
import json
import sys

with open('$LATEST_FILE', 'r', encoding='utf-8') as f:
    data = json.load(f)

events = data.get('consumption_timeline', {}).get('events', [])
if not events:
    print("   ❌ 无消费事件")
    sys.exit(1)

# 统计bundle_refs
events_with_refs = [e for e in events if e.get('bundle_refs') and len(e['bundle_refs']) > 0]
total_events = len(events)
events_with_refs_count = len(events_with_refs)

print(f"   ✅ 总消费事件数: {total_events}")
print(f"   ✅ 包含bundle_refs的事件: {events_with_refs_count} ({events_with_refs_count*100//total_events}%)")

# 显示前5个示例
print("\n📋 示例消费项目及其bundle_refs:")
print("=" * 80)
for i, event in enumerate(events[:5]):
    item_name = event.get('consumption_item', event.get('event_name', '未知'))
    bundle_refs = event.get('bundle_refs', [])
    entity_refs = event.get('entity_refs', [])

    print(f"\n{i+1}. {item_name}")
    print(f"   • fee_index: {event.get('fee_index', 'N/A')}")
    print(f"   • bundle_refs: {bundle_refs} ({len(bundle_refs)} 个)")
    print(f"   • entity_refs: {entity_refs} ({len(entity_refs)} 个)")

    # 显示跳转策略
    if bundle_refs:
        print(f"   → 可跳转到消费套餐视图 ✨ (v3.0.1)")
    elif entity_refs:
        print(f"   → 可跳转到临床医师视图 (v1.1)")
    else:
        print(f"   → 无双向链接")

print("\n" + "=" * 80)

# 验证bundle_refs的有效性
print("\n🔍 验证 bundle_refs 的有效性...")
context_bundles = data.get('context_bundles', [])
bundle_ids = set(b.get('context_id') for b in context_bundles)

invalid_refs = []
for event in events_with_refs:
    for ref in event.get('bundle_refs', []):
        if ref not in bundle_ids:
            invalid_refs.append((event.get('consumption_item'), ref))

if invalid_refs:
    print(f"   ⚠️  发现 {len(invalid_refs)} 个无效的bundle_refs:")
    for item, ref in invalid_refs[:3]:
        print(f"      • {item} -> {ref}")
else:
    print("   ✅ 所有bundle_refs都有效！")

EOF

echo ""
echo "=================================================="
echo "✅ 检查完成！"
echo "=================================================="
