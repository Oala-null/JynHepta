#!/usr/bin/env python3
"""
直接修复已有的knowledge_schema.json
从费用CSV重新读取正确的费用名称
"""
import json
import pandas as pd
from pathlib import Path

print("=" * 70)
print("🔧 修复knowledge_schema.json的label")
print("=" * 70)

# 读取现有JSON
json_path = Path('output/knowledge_schema.json')
with open(json_path, 'r', encoding='utf-8') as f:
    data = json.load(f)

print(f"\n原始数据:")
print(f"  节点数: {len(data['nodes'])}")

# 读取费用数据
fees_df = pd.read_csv('data/fees_core.csv')
print(f"  费用记录: {len(fees_df)}")

# 创建费用名称映射
fee_mapping = {}
for idx, row in fees_df.iterrows():
    fee_name = row.get('项目名称', '')
    if pd.isna(fee_name) or not fee_name:
        continue
    fee_id = f"FEE_{idx}"
    fee_mapping[fee_id] = fee_name

print(f"  费用映射: {len(fee_mapping)}项")

# 修复节点label
fixed_count = 0
for node in data['nodes']:
    node_id = node['id']

    # 修复费用节点
    if node_id.startswith('FEE_'):
        if node_id in fee_mapping:
            old_label = node['label']
            new_label = fee_mapping[node_id]
            node['label'] = new_label
            if old_label != new_label:
                fixed_count += 1

    # 修复其他节点 - 使用node_id作为label
    elif node['label'] in ['手术/操作', '概念/动作', '耗材', '药物', '解剖部位']:
        old_label = node['label']
        node['label'] = node_id
        node['type_label'] = old_label  # 保留类型描述
        fixed_count += 1

print(f"\n修复了 {fixed_count} 个节点的label")

# 保存修复后的JSON
output_path = Path('output/knowledge_schema_FIXED.json')
with open(output_path, 'w', encoding='utf-8') as f:
    json.dump(data, f, ensure_ascii=False, indent=2)

print(f"✅ 已保存到: {output_path}")

# 验证
labels = [n['label'] for n in data['nodes']]
unique_labels = len(set(labels))
print(f"\n验证结果:")
print(f"  唯一label数: {unique_labels}/{len(labels)} ({unique_labels/len(labels)*100:.1f}%)")

generic_labels = ['手术/操作', '费用项目', '概念/动作', '药物', '解剖部位', '耗材']
nodes_with_generic = [n for n in data['nodes'] if n['label'] in generic_labels]
print(f"  通用label数: {len(nodes_with_generic)}")

print("\n前20个节点的label:")
for i, node in enumerate(data['nodes'][:20], 1):
    print(f"  {i:2d}. {node['label']}")

if len(nodes_with_generic) == 0 and unique_labels > len(labels) * 0.8:
    print("\n✅✅✅ 修复成功！")
else:
    print(f"\n⚠️  仍有问题")

print("=" * 70)
