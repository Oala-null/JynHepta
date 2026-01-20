#!/usr/bin/env python3
"""
测试脚本: 验证Gnosis知识图谱label重复修复
"""
import json
from pathlib import Path

print("=" * 70)
print("🔍 Gnosis 知识图谱 Label 修复验证")
print("=" * 70)

# 读取最新生成的知识图谱JSON
json_path = Path('/home/oala/ProjectShi_RAG/JynHepta/gnosis/output/knowledge_schema.json')

if not json_path.exists():
    print("❌ 未找到knowledge_schema.json，请先运行Notebook生成图谱")
    exit(1)

with open(json_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"\n📊 基础统计:")
print(f"   总节点数: {len(data['nodes'])}")
print(f"   总边数: {len(data['edges'])}")

# 分析label
labels = [n['label'] for n in data['nodes']]
unique_labels = len(set(labels))
unique_ratio = unique_labels / len(labels) * 100 if labels else 0

print(f"\n🏷️  Label 唯一性分析:")
print(f"   唯一Label数: {unique_labels}")
print(f"   总节点数: {len(labels)}")
print(f"   唯一性比例: {unique_ratio:.1f}%")

# 检查通用label（应该消失）
generic_labels = ['手术/操作', '费用项目', '概念/动作', '药物', '解剖部位', '耗材']
nodes_with_generic_labels = [n for n in data['nodes'] if n['label'] in generic_labels]

print(f"\n❌ 通用Label检查:")
if nodes_with_generic_labels:
    print(f"   发现 {len(nodes_with_generic_labels)} 个节点仍使用通用label:")
    for node in nodes_with_generic_labels[:10]:
        print(f"      - ID: {node['id']}, Label: {node['label']}, Type: {node['type']}")
    if len(nodes_with_generic_labels) > 10:
        print(f"      ... 还有 {len(nodes_with_generic_labels) - 10} 个")
else:
    print(f"   ✅ 无节点使用通用label（修复成功！）")

# 按类型统计label唯一性
print(f"\n📋 按类型统计:")
type_stats = {}
for node in data['nodes']:
    node_type = node['type']
    label = node['label']

    if node_type not in type_stats:
        type_stats[node_type] = {'total': 0, 'labels': set()}

    type_stats[node_type]['total'] += 1
    type_stats[node_type]['labels'].add(label)

for node_type, stats in sorted(type_stats.items(), key=lambda x: -x[1]['total']):
    total = stats['total']
    unique = len(stats['labels'])
    ratio = unique / total * 100 if total > 0 else 0

    status = "✅" if ratio > 80 else "⚠️" if ratio > 50 else "❌"
    print(f"   {status} {node_type:12s}: {total:3d}个节点, {unique:3d}个唯一label ({ratio:5.1f}%)")

# 展示修复后的节点示例
print(f"\n🎨 修复后的节点示例 (前10个):")
for i, node in enumerate(data['nodes'][:10], 1):
    type_label = node.get('properties', {}).get('type_label', 'N/A')
    print(f"   {i:2d}. ID='{node['id'][:30]}'")
    print(f"       Label='{node['label']}'")
    print(f"       Type={node['type']} (type_label='{type_label}')")

# 最终判断
print(f"\n" + "=" * 70)
if unique_ratio >= 90 and not nodes_with_generic_labels:
    print("✅ 修复成功！知识图谱label已全部正常化")
    print("   - 节点label显示实体名称")
    print("   - 唯一性比例 > 90%")
    print("   - 无通用label")
elif unique_ratio >= 70:
    print("⚠️  部分修复成功，但仍有改进空间")
    print(f"   - 唯一性比例: {unique_ratio:.1f}%")
    print(f"   - 通用label数: {len(nodes_with_generic_labels)}")
else:
    print("❌ 修复失败，请检查add_node方法")
    print(f"   - 唯一性比例: {unique_ratio:.1f}%")
    print(f"   - 通用label数: {len(nodes_with_generic_labels)}")
print("=" * 70)
