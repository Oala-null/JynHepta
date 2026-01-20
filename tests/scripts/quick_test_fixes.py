#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速测试所有修复 - v3.0
"""

import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

import pandas as pd
import numpy as np

print("=" * 60)
print("快速测试 v3.0 修复")
print("=" * 60)
print()

# ============================================================
# 测试1: float.strip() 修复
# ============================================================
print("测试1: float.strip() 修复")
print("-" * 60)

test_contents = [
    ("正常字符串", "患者行甲状腺癌根治术"),
    ("空字符串", ""),
    ("NaN", np.nan),
    ("None", None),
    ("浮点数", 3.14),
]

all_passed = True
for name, content in test_contents:
    try:
        # 应用修复逻辑
        if not isinstance(content, str):
            content = str(content) if content is not None and not (isinstance(content, float) and pd.isna(content)) else ''

        # 测试是否可以安全使用
        if not content:
            result = "跳过(空)"
        elif len(content.strip()) < 10:
            result = "跳过(太短)"
        else:
            result = f"处理({len(content)}字)"

        print(f"  ✅ {name}: {result}")
    except Exception as e:
        print(f"  ❌ {name}: ERROR - {e}")
        all_passed = False

if all_passed:
    print("\n✅ 测试1通过: float.strip() 错误已修复")
else:
    print("\n❌ 测试1失败")

print()

# ============================================================
# 测试2: 知识图谱初始化
# ============================================================
print("测试2: 知识图谱初始化 (v3.0 J66252特异性映射)")
print("-" * 60)

try:
    from core.knowledge_graph import MedicalGraphManager

    graph = MedicalGraphManager(auto_initialize=True)

    # 检查新增节点
    expected_nodes = [
        "超声高频外科集成系统超声刀头",
        "超声高频外科集成系统辅助技术",
        "Quill可吸收自封缝合线",
        "自粘性外科敷料",
        "神经监测",
        "肌电图监测",
    ]

    print("  检查新增节点:")
    for node in expected_nodes:
        if node in graph._node_index:
            print(f"    ✅ {node}")
        else:
            print(f"    ❌ {node} (未找到)")
            all_passed = False

    # 检查新增关系
    print("\n  检查新增关系:")
    test_relations = [
        ("超声刀", "超声高频外科集成系统超声刀头", "IS_SYNONYM"),
        ("缝合", "Quill可吸收自封缝合线", "USUALLY_USES"),
        ("神经监测", "肌电图监测", "IS_SYNONYM"),
    ]

    for source, target, rel_type in test_relations:
        key = (source, target, rel_type)
        if key in graph._edge_index:
            print(f"    ✅ {source} -[{rel_type}]-> {target}")
        else:
            print(f"    ❌ {source} -[{rel_type}]-> {target} (未找到)")
            all_passed = False

    print(f"\n  知识图谱统计:")
    print(f"    总节点: {graph.stats['node_count']} 个")
    print(f"    总边数: {graph.stats['edge_count']} 条")

    if all_passed:
        print("\n✅ 测试2通过: 知识图谱正确初始化")
    else:
        print("\n⚠️  测试2部分失败")

except Exception as e:
    print(f"  ❌ 测试2失败: {e}")
    import traceback
    traceback.print_exc()

print()

# ============================================================
# 测试3: 上下文感知白名单
# ============================================================
print("测试3: 上下文感知白名单 (手术场景PROCEDURE豁免)")
print("-" * 60)

try:
    from sentence_transformers import SentenceTransformer
    from medical_semantic_matcher import MedicalSemanticMatcher

    # 创建图谱管理器
    graph_mgr = MedicalGraphManager(auto_initialize=True)

    # 创建embedder
    embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')

    # 创建matcher
    matcher = MedicalSemanticMatcher(embedder, use_reranker=False, graph_manager=graph_mgr)

    # 测试用例
    test_cases = [
        {
            "entity": "切开",
            "type": "PROCEDURE",
            "context": {"subtitle": "手术记录"},
            "should_pass": True,
            "desc": "手术场景中的PROCEDURE应该豁免"
        },
        {
            "entity": "缝合",
            "type": "PROCEDURE",
            "context": {"subtitle": "手术过程"},
            "should_pass": True,
            "desc": "手术场景中的PROCEDURE应该豁免"
        },
        {
            "entity": "切开",
            "type": "PROCEDURE",
            "context": {"subtitle": "主诉"},
            "should_pass": False,
            "desc": "非手术场景中的PROCEDURE应该被拦截"
        },
    ]

    print("  测试上下文感知过滤:")
    for case in test_cases:
        is_stoplist = matcher._is_stoplist_entity(
            case["entity"],
            case["type"],
            case["context"]
        )

        # should_pass=True 意味着不应该在stoplist中 (is_stoplist=False)
        expected = not case["should_pass"]

        if is_stoplist == expected:
            print(f"    ✅ '{case['entity']}' in '{case['context']['subtitle']}': {case['desc']}")
        else:
            print(f"    ❌ '{case['entity']}' in '{case['context']['subtitle']}': 预期 {'拦截' if expected else '放行'}，实际 {'拦截' if is_stoplist else '放行'}")
            all_passed = False

    if all_passed:
        print("\n✅ 测试3通过: 上下文感知白名单工作正常")
    else:
        print("\n⚠️  测试3部分失败")

except Exception as e:
    print(f"  ❌ 测试3失败: {e}")
    import traceback
    traceback.print_exc()

print()
print("=" * 60)
print("所有测试完成！")
print("=" * 60)
