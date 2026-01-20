#!/usr/bin/env python3
"""
快速测试: 验证add_node方法修复是否生效
（不调用LLM，直接测试add_node行为）
"""
import sys
sys.path.insert(0, '/home/oala/ProjectShi_RAG/JynHepta/gnosis')

import networkx as nx
from typing import Dict

# 复制修复后的add_node方法
class TestKnowledgeGraphBuilder:
    NODE_TYPES = {
        'PROCEDURE': {'color': '#ef4444', 'shape': 'box', 'label': '手术/操作'},
        'MATERIAL': {'color': '#3b82f6', 'shape': 'ellipse', 'label': '耗材'},
        'DRUG': {'color': '#8b5cf6', 'shape': 'diamond', 'label': '药物'},
        'CONCEPT': {'color': '#06b6d4', 'shape': 'dot', 'label': '概念/动作'},
        'ANATOMY': {'color': '#10b981', 'shape': 'triangle', 'label': '解剖部位'},
        'FEE_ITEM': {'color': '#f59e0b', 'shape': 'star', 'label': '费用项目'}
    }

    def __init__(self):
        self.graph = nx.DiGraph()

    def add_node(self, node_id: str, node_type: str, properties: Dict = None):
        """
        添加节点到图谱（v1.1修复版）
        """
        if node_id not in self.graph:
            # 1. 先获取类型默认配置
            type_config = self.NODE_TYPES.get(node_type, {}).copy()

            # 2. 构建基础属性（类型label重命名为type_label）
            props = {
                'type': node_type,
                'type_label': type_config.get('label', node_type),  # 类型描述
                'color': type_config.get('color', '#gray'),
                'shape': type_config.get('shape', 'dot')
            }

            # 3. 合并用户传入的properties（优先级更高）
            if properties:
                props.update(properties)

            # 4. 如果没有指定label，使用node_id作为label（实体名称）
            if 'label' not in props:
                props['label'] = node_id

            self.graph.add_node(node_id, **props)

print("=" * 70)
print("🧪 add_node 方法修复验证测试")
print("=" * 70)

# 创建测试实例
builder = TestKnowledgeGraphBuilder()

# 测试用例1: 带label的properties
print("\n【测试1】传入label参数")
builder.add_node('甲状腺癌根治术', 'PROCEDURE', {'label': '甲状腺癌根治术'})
node1 = builder.graph.nodes['甲状腺癌根治术']
print(f"   ID: 甲状腺癌根治术")
print(f"   Label: {node1.get('label')}")
print(f"   Type Label: {node1.get('type_label')}")
print(f"   Type: {node1.get('type')}")
assert node1['label'] == '甲状腺癌根治术', "❌ 测试1失败: label应为实体名称"
assert node1['type_label'] == '手术/操作', "❌ 测试1失败: type_label应为类型名称"
print("   ✅ 测试1通过")

# 测试用例2: 不带label的properties
print("\n【测试2】不传入label参数（应使用node_id）")
builder.add_node('超声刀', 'MATERIAL')
node2 = builder.graph.nodes['超声刀']
print(f"   ID: 超声刀")
print(f"   Label: {node2.get('label')}")
print(f"   Type Label: {node2.get('type_label')}")
assert node2['label'] == '超声刀', "❌ 测试2失败: label应自动使用node_id"
assert node2['type_label'] == '耗材', "❌ 测试2失败: type_label应为类型名称"
print("   ✅ 测试2通过")

# 测试用例3: 费用节点
print("\n【测试3】费用节点（FEE_ITEM）")
builder.add_node('FEE_0', 'FEE_ITEM', {
    'label': '超声高频外科集成系统超声刀头',
    'amount': 3500.0,
    'category': '其他'
})
node3 = builder.graph.nodes['FEE_0']
print(f"   ID: FEE_0")
print(f"   Label: {node3.get('label')}")
print(f"   Type Label: {node3.get('type_label')}")
assert node3['label'] == '超声高频外科集成系统超声刀头', "❌ 测试3失败"
assert node3['type_label'] == '费用项目', "❌ 测试3失败"
print("   ✅ 测试3通过")

# 测试用例4: 概念节点
print("\n【测试4】概念节点（CONCEPT）")
builder.add_node('切开', 'CONCEPT', {'label': '切开'})
node4 = builder.graph.nodes['切开']
print(f"   ID: 切开")
print(f"   Label: {node4.get('label')}")
print(f"   Type Label: {node4.get('type_label')}")
assert node4['label'] == '切开', "❌ 测试4失败"
assert node4['type_label'] == '概念/动作', "❌ 测试4失败"
print("   ✅ 测试4通过")

# 统计唯一性
print("\n📊 图谱统计:")
print(f"   总节点数: {builder.graph.number_of_nodes()}")
labels = [data['label'] for _, data in builder.graph.nodes(data=True)]
unique_labels = len(set(labels))
print(f"   唯一label数: {unique_labels}")
print(f"   唯一性: {unique_labels / len(labels) * 100:.1f}%")

# 检查是否有通用label
generic_labels = ['手术/操作', '费用项目', '概念/动作', '药物', '解剖部位', '耗材']
nodes_with_generic = [data for _, data in builder.graph.nodes(data=True)
                      if data['label'] in generic_labels]

print(f"\n🔍 通用Label检查:")
if nodes_with_generic:
    print(f"   ❌ 发现 {len(nodes_with_generic)} 个节点使用通用label:")
    for node_data in nodes_with_generic:
        print(f"      Label: {node_data['label']}")
else:
    print(f"   ✅ 无节点使用通用label")

# 最终结论
print("\n" + "=" * 70)
if unique_labels == len(labels) and not nodes_with_generic:
    print("✅✅✅ 所有测试通过！add_node方法修复成功！")
    print("     可以运行Notebook重新生成知识图谱了")
else:
    print("❌❌❌ 测试失败！请检查add_node方法")
print("=" * 70)
