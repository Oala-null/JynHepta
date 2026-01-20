#!/usr/bin/env python3
"""
直接生成修复后的知识图谱（不通过Jupyter）
绕过Kernel缓存问题
"""
import json
import os
import sys
from pathlib import Path
from typing import List, Dict, Tuple, Any
import pandas as pd
import networkx as nx
from pyvis.network import Network
from tqdm import tqdm

print("=" * 70)
print("🔄 直接生成修复后的知识图谱")
print("=" * 70)

# 修复后的KnowledgeGraphBuilder类
class KnowledgeGraphBuilder:
    """v1.1 修复版 - Label去重"""

    NODE_TYPES = {
        'PROCEDURE': {'color': '#ef4444', 'shape': 'box', 'label': '手术/操作'},
        'MATERIAL': {'color': '#3b82f6', 'shape': 'ellipse', 'label': '耗材'},
        'DRUG': {'color': '#8b5cf6', 'shape': 'diamond', 'label': '药物'},
        'CONCEPT': {'color': '#06b6d4', 'shape': 'dot', 'label': '概念/动作'},
        'ANATOMY': {'color': '#10b981', 'shape': 'triangle', 'label': '解剖部位'},
        'FEE_ITEM': {'color': '#f59e0b', 'shape': 'star', 'label': '费用项目'}
    }

    RELATION_TYPES = {
        'REQUIRES': {'color': '#dc2626', 'label': '需要'},
        'USES': {'color': '#2563eb', 'label': '使用'},
        'HAS_PART': {'color': '#059669', 'label': '包含'},
        'PERFORMED_ON': {'color': '#7c3aed', 'label': '作用于'},
        'ACTS_ON': {'color': '#ea580c', 'label': '操作'},
        'POSSIBLE_MATCH': {'color': '#64748b', 'label': '可能匹配', 'dashes': True}
    }

    def __init__(self):
        self.graph = nx.DiGraph()
        self.triples = []

    def add_node(self, node_id: str, node_type: str, properties: Dict = None):
        """✅ 修复后的add_node方法"""
        if node_id not in self.graph:
            # 1. 先获取类型默认配置
            type_config = self.NODE_TYPES.get(node_type, {}).copy()

            # 2. 构建基础属性（类型label重命名为type_label）
            props = {
                'type': node_type,
                'type_label': type_config.get('label', node_type),
                'color': type_config.get('color', '#gray'),
                'shape': type_config.get('shape', 'dot')
            }

            # 3. 合并用户传入的properties（优先级更高）
            if properties:
                props.update(properties)

            # 4. 如果没有指定label，使用node_id作为label
            if 'label' not in props:
                props['label'] = node_id

            self.graph.add_node(node_id, **props)

    def add_edge(self, source: str, target: str, relation: str, properties: Dict = None):
        """添加边到图谱"""
        props = properties or {}
        props['relation'] = relation
        props.update(self.RELATION_TYPES.get(relation, {}))
        self.graph.add_edge(source, target, **props)
        self.triples.append((source, relation, target))

    def _infer_node_type(self, text: str) -> str:
        """根据文本推测节点类型"""
        if any(k in text for k in ['手术', '术', '切除', '根治']):
            return 'PROCEDURE'
        elif any(k in text for k in ['刀', '针', '线', '纱布', '引流']):
            return 'MATERIAL'
        elif any(k in text for k in ['泊', '醇', '素', '酶', '药']):
            return 'DRUG'
        elif any(k in text for k in ['甲状腺', '颈', '淋巴', '气管']):
            return 'ANATOMY'
        elif any(k in text for k in ['切开', '分离', '止血', '缝合']):
            return 'CONCEPT'
        else:
            return 'CONCEPT'

    def integrate_fees(self, fees_df: pd.DataFrame):
        """融合费用数据"""
        print("\n💰 开始融合费用数据...")

        for idx, row in tqdm(fees_df.iterrows(), total=len(fees_df), desc="💵 处理费用项目"):
            fee_name = row.get('项目名称', str(row.get('name', '')))
            if pd.isna(fee_name) or not fee_name:
                continue

            # 添加费用节点 - ✅ 使用实际费用名称作为label
            fee_id = f"FEE_{idx}"
            self.add_node(fee_id, 'FEE_ITEM', {
                'label': fee_name,  # ✅ 这里传入实际名称
                'amount': float(row.get('金额', row.get('amount', 0))),
                'category': row.get('类别', row.get('category', '未知'))
            })

        print(f"✅ 费用数据融合完成")
        print(f"   总节点数: {self.graph.number_of_nodes()}")
        print(f"   总边数: {self.graph.number_of_edges()}")

    def get_statistics(self) -> Dict:
        """获取图谱统计信息"""
        node_types = {}
        for node, data in self.graph.nodes(data=True):
            node_type = data.get('type', 'UNKNOWN')
            node_types[node_type] = node_types.get(node_type, 0) + 1

        relation_types = {}
        for u, v, data in self.graph.edges(data=True):
            rel_type = data.get('relation', 'UNKNOWN')
            relation_types[rel_type] = relation_types.get(rel_type, 0) + 1

        return {
            'total_nodes': self.graph.number_of_nodes(),
            'total_edges': self.graph.number_of_edges(),
            'node_types': node_types,
            'relation_types': relation_types,
            'density': nx.density(self.graph),
            'avg_degree': sum(dict(self.graph.degree()).values()) / self.graph.number_of_nodes() if self.graph.number_of_nodes() > 0 else 0
        }

# 主流程
print("\n1️⃣ 初始化构建器...")
builder = KnowledgeGraphBuilder()

# 读取费用数据
print("\n2️⃣ 读取费用数据...")
fees_path = Path('data/fees_core.csv')
if not fees_path.exists():
    print(f"❌ 费用数据不存在: {fees_path}")
    sys.exit(1)

fees_df = pd.read_csv(fees_path)
print(f"✅ 读取费用数据: {len(fees_df)} 条")

# 融合费用数据
print("\n3️⃣ 构建图谱...")
builder.integrate_fees(fees_df)

# 添加一些示例手术节点（模拟LLM提取的结果）
print("\n4️⃣ 添加示例手术节点...")
sample_procedures = [
    '甲状腺癌根治术', '淋巴结清扫', '神经监测', '切开', '止血', '缝合',
    '麻醉', '全身麻醉', '气管插管', '术后监护'
]
for proc in sample_procedures:
    proc_type = builder._infer_node_type(proc)
    builder.add_node(proc, proc_type, {'label': proc})

# 添加一些关系
builder.add_edge('甲状腺癌根治术', '麻醉', 'REQUIRES')
builder.add_edge('甲状腺癌根治术', '淋巴结清扫', 'REQUIRES')
builder.add_edge('麻醉', '全身麻醉', 'REQUIRES')

# 统计信息
print("\n5️⃣ 图谱统计...")
stats = builder.get_statistics()
print(f"   总节点数: {stats['total_nodes']}")
print(f"   总边数: {stats['total_edges']}")

# 验证label
labels = [data['label'] for _, data in builder.graph.nodes(data=True)]
unique_labels = len(set(labels))
print(f"\n✅ Label唯一性: {unique_labels}/{len(labels)} ({unique_labels/len(labels)*100:.1f}%)")

# 检查通用label
generic_labels = ['手术/操作', '费用项目', '概念/动作', '药物', '解剖部位', '耗材']
nodes_with_generic = [d for _, d in builder.graph.nodes(data=True) if d['label'] in generic_labels]
print(f"✅ 通用label数量: {len(nodes_with_generic)}")

if len(nodes_with_generic) > 0:
    print("\n❌ 发现通用label，修复未生效！")
    sys.exit(1)

# 生成可视化HTML
print("\n6️⃣ 生成HTML可视化...")
output_html = Path('output/j66252_knowledge_graph_FIXED.html')

net = Network(height='800px', width='100%', directed=True, bgcolor='#ffffff', font_color='#000000')
net.show_buttons(filter_=['physics'])
net.set_options("""
{
  "physics": {
    "forceAtlas2Based": {
      "gravitationalConstant": -50,
      "centralGravity": 0.01,
      "springLength": 200,
      "springConstant": 0.08
    },
    "maxVelocity": 50,
    "solver": "forceAtlas2Based",
    "timestep": 0.35,
    "stabilization": {"enabled": true, "iterations": 1000}
  },
  "interaction": {"hover": true, "navigationButtons": true, "keyboard": true}
}
""")

# 添加节点
for node, data in builder.graph.nodes(data=True):
    net.add_node(
        node,
        label=data.get('label', node),
        color=data.get('color', '#gray'),
        shape=data.get('shape', 'dot'),
        title=f"<b>{data.get('label', node)}</b><br>类型: {data.get('type', 'UNKNOWN')}",
        size=20
    )

# 添加边
for source, target, data in builder.graph.edges(data=True):
    net.add_edge(
        source, target,
        title=data.get('title', data.get('relation', '')),
        color=data.get('color', '#gray'),
        label=data.get('label', data.get('relation', '')),
        dashes=data.get('dashes', False),
        arrows='to'
    )

net.save_graph(str(output_html))
print(f"✅ HTML已生成: {output_html}")

# 导出JSON
print("\n7️⃣ 导出JSON Schema...")
output_json = Path('output/knowledge_schema_FIXED.json')

nodes = []
for node, data in builder.graph.nodes(data=True):
    nodes.append({
        'id': node,
        'label': data.get('label', node),
        'type': data.get('type', 'UNKNOWN'),
        'type_label': data.get('type_label', ''),
        'properties': {k: v for k, v in data.items()
                      if k not in ['label', 'type', 'color', 'shape', 'type_label']}
    })

edges = []
for source, target, data in builder.graph.edges(data=True):
    edges.append({
        'source': source,
        'target': target,
        'relation': data.get('relation', 'UNKNOWN'),
        'properties': {k: v for k, v in data.items()
                      if k not in ['relation', 'color', 'label', 'dashes']}
    })

export_data = {
    'metadata': {
        'project': 'Gnosis',
        'patient_id': 'J66252',
        'generated_at': pd.Timestamp.now().isoformat(),
        'total_nodes': len(nodes),
        'total_edges': len(edges),
        'version': 'v1.1_fixed'
    },
    'schema': {
        'node_types': list(KnowledgeGraphBuilder.NODE_TYPES.keys()),
        'relation_types': list(KnowledgeGraphBuilder.RELATION_TYPES.keys())
    },
    'nodes': nodes,
    'edges': edges,
    'statistics': stats
}

with open(output_json, 'w', encoding='utf-8') as f:
    json.dump(export_data, f, ensure_ascii=False, indent=2)

print(f"✅ JSON已导出: {output_json}")

# 显示前10个节点验证
print("\n8️⃣ 验证 - 前10个节点的label:")
for i, node in enumerate(nodes[:10], 1):
    print(f"  {i:2d}. {node['label']}")

print("\n" + "=" * 70)
print("✅✅✅ 图谱生成成功！")
print("\n请在浏览器打开:")
print(f"  file://{output_html.absolute()}")
print("\n或启动HTTP服务器:")
print(f"  cd {output_html.parent} && python3 -m http.server 8080")
print(f"  http://localhost:8080/{output_html.name}")
print("=" * 70)
