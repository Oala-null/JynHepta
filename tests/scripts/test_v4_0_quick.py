#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
JynHepta v4.0 快速测试脚本
测试新增的v4.0功能
"""

import sys
import json
import logging
from pathlib import Path

# 添加路径
sys.path.insert(0, '/home/oala/ProjectShi_RAG/JynHepta')
sys.path.insert(0, '/home/oala/Medgemma_Again/nightingale/shi')

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def test_gnosis_import():
    """测试Gnosis模块导入"""
    print("\n=== 测试1: Gnosis模块导入 ===")
    try:
        from gnosis.knowledge_graph import MedicalGraphManager, NodeLabel, RelType
        print("✓ Gnosis模块导入成功")

        # 初始化图谱
        graph = MedicalGraphManager(auto_initialize=True)
        print(f"✓ 知识图谱初始化成功: {graph.stats['node_count']} 节点, {graph.stats['edge_count']} 边")

        # 测试查询扩展
        results = graph.get_expanded_concepts("切开", hops=2)
        print(f"✓ 图谱查询成功: '切开' → {len(results)} 个相关概念")
        if results:
            print(f"  示例: {results[0]['name']} ({results[0]['type']}, distance={results[0]['distance']})")

        return graph
    except Exception as e:
        print(f"✗ Gnosis模块测试失败: {e}")
        import traceback
        traceback.print_exc()
        return None

def test_search_index_generation(graph):
    """测试搜索索引生成"""
    print("\n=== 测试2: 搜索索引生成 ===")

    if not graph:
        print("✗ 跳过测试（图谱未初始化）")
        return

    try:
        from backend.jynhepta.jynhepta_assembler import JynHeptaAssembler

        # 创建Assembler实例
        assembler = JynHeptaAssembler(
            patient_id="J66252",
            graph_manager=graph
        )

        # 模拟实体和文书数据
        mock_entities = [
            {'text': '切开', 'type': 'CONCEPT'},
            {'text': '止血', 'type': 'CONCEPT'},
            {'text': '甲状腺癌根治术', 'type': 'PROCEDURE'}
        ]

        mock_forward_links = {
            '切开': [100, 101],
            '止血': [102, 103],
            '甲状腺癌根治术': [98]
        }

        mock_notes = [
            {
                'note_id': 'N010',
                'sections': [
                    {'content': '患者行甲状腺癌根治术，术中切开组织...'}
                ]
            }
        ]

        # 生成搜索索引
        search_index = assembler._build_frontend_search_index(
            mock_entities,
            mock_forward_links,
            mock_notes
        )

        print(f"✓ 搜索索引生成成功: {len(search_index)} 个关键词")

        # 显示示例
        for keyword, data in list(search_index.items())[:2]:
            print(f"\n  '{keyword}':")
            print(f"    - 出现文书: {data['docs']}")
            print(f"    - 关联费用: {data['fees']}")
            print(f"    - 扩展词数: {len(data['expanded_terms'])}")
            if data['hint']:
                print(f"    - 提示: {data['hint'][:60]}...")

        return True
    except Exception as e:
        print(f"✗ 搜索索引测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_hard_routing(graph):
    """测试图谱硬路由"""
    print("\n=== 测试3: 图谱硬路由 ===")

    if not graph:
        print("✗ 跳过测试（图谱未初始化）")
        return

    try:
        from gnosis.knowledge_graph import RelType, NodeLabel

        # 测试动作→实物映射
        test_actions = ['切开', '止血', '缝合']

        for action in test_actions:
            related_materials = graph.get_related_concepts(
                action,
                relation_types=[RelType.USUALLY_USES],
                target_labels=[NodeLabel.MATERIAL, NodeLabel.DRUG],
                max_hops=1,
                include_synonyms=True
            )

            if related_materials:
                material_names = [m['name'] for m in related_materials]
                print(f"✓ '{action}' → {material_names}")
            else:
                print(f"⚠ '{action}' → 无映射")

        return True
    except Exception as e:
        print(f"✗ 硬路由测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_json_integration():
    """测试完整JSON输出"""
    print("\n=== 测试4: JSON集成验证 ===")

    # 读取最新的JSON
    output_dir = Path('/home/oala/ProjectShi_RAG/output')
    json_files = list(output_dir.glob('JynHepta_Analysis_J66252_*.json'))

    if not json_files:
        print("✗ 未找到输出文件")
        return False

    latest_file = max(json_files, key=lambda p: p.stat().st_mtime)
    print(f"📄 最新文件: {latest_file.name}")

    with open(latest_file, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 检查v4.0字段
    print("\nv4.0字段检查:")

    # consumption_bundles (字典形式)
    if 'consumption_bundles' in data and isinstance(data['consumption_bundles'], dict):
        print(f"  ✓ consumption_bundles (dict): {len(data['consumption_bundles'])} 个套餐")
    else:
        print(f"  ⚠ consumption_bundles: 需要字典形式")

    # frontend_search_index
    if 'meta' in data and 'frontend_search_index' in data.get('meta', {}):
        index_count = len(data['meta']['frontend_search_index'])
        print(f"  ✓ frontend_search_index: {index_count} 个关键词")

        # 显示示例
        sample_key = list(data['meta']['frontend_search_index'].keys())[0]
        sample_data = data['meta']['frontend_search_index'][sample_key]
        print(f"\n  示例关键词: '{sample_key}'")
        print(f"    - expanded_terms: {len(sample_data.get('expanded_terms', []))} 个")
        print(f"    - hint: {sample_data.get('hint', 'N/A')[:60]}...")
    else:
        print(f"  ✗ frontend_search_index: 不存在 (需要重新生成)")

    return True

def main():
    """主测试流程"""
    print("=" * 70)
    print("JynHepta v4.0 功能快速测试")
    print("=" * 70)

    # 测试1: Gnosis导入
    graph = test_gnosis_import()

    # 测试2: 搜索索引生成
    if graph:
        test_search_index_generation(graph)

    # 测试3: 图谱硬路由
    if graph:
        test_hard_routing(graph)

    # 测试4: JSON集成
    test_json_integration()

    print("\n" + "=" * 70)
    print("测试完成")
    print("=" * 70)

if __name__ == '__main__':
    main()
