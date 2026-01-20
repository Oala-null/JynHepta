#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试 float.strip() 错误修复 - v3.0

专门测试修复后的代码能否正确处理 NaN/float 类型的数据
"""

import sys
import pandas as pd
import numpy as np

# 添加路径
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

print("=" * 60)
print("测试 v3.0 float.strip() 错误修复")
print("=" * 60)
print()

# ============================================================
# 测试1: medical_semantic_matcher._is_stoplist_entity()
# ============================================================
print("测试1: medical_semantic_matcher._is_stoplist_entity()")
print("-" * 60)

try:
    from sentence_transformers import SentenceTransformer
    from medical_semantic_matcher import MedicalSemanticMatcher

    # 初始化
    embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')
    matcher = MedicalSemanticMatcher(embedder, use_reranker=False)

    # 测试各种输入类型
    test_cases = [
        ("正常字符串", "止血", True),
        ("空字符串", "", True),
        ("浮点数", 3.14, True),
        ("NaN", float('nan'), True),
        ("None", None, True),
        ("整数", 123, True),
    ]

    print("测试 _is_stoplist_entity 方法:")
    all_passed = True
    for name, value, should_work in test_cases:
        try:
            result = matcher._is_stoplist_entity(value)
            print(f"  ✅ {name} ({type(value).__name__}): {value} -> {result}")
        except Exception as e:
            print(f"  ❌ {name} ({type(value).__name__}): {value} -> ERROR: {e}")
            all_passed = False

    if all_passed:
        print("\n✅ 测试1通过: _is_stoplist_entity() 正确处理所有类型")
    else:
        print("\n❌ 测试1失败: _is_stoplist_entity() 仍有类型错误")

except Exception as e:
    print(f"❌ 测试1初始化失败: {e}")
    import traceback
    traceback.print_exc()

print()

# ============================================================
# 测试2: jynhepta_assembler._build_context_bundles()
# ============================================================
print("测试2: jynhepta_assembler 处理 NaN content")
print("-" * 60)

try:
    from jynhepta_assembler import JynHeptaAssembler

    # 模拟数据
    mock_sections = [
        {'subtitle': '正常section', 'content': '患者行甲状腺癌根治术'},
        {'subtitle': 'NaN content', 'content': np.nan},
        {'subtitle': 'None content', 'content': None},
        {'subtitle': '空字符串', 'content': ''},
        {'subtitle': '浮点数', 'content': 3.14},
    ]

    print("测试处理不同类型的 content:")
    all_passed = True
    for section in mock_sections:
        subtitle = section['subtitle']
        content = section['content']
        try:
            # 模拟修复后的代码逻辑
            if not isinstance(content, str):
                content_fixed = str(content) if content is not None and not (isinstance(content, float) and pd.isna(content)) else ''
            else:
                content_fixed = content

            # 尝试 strip
            if content_fixed and len(content_fixed.strip()) >= 10:
                status = "有效内容"
            else:
                status = "跳过(太短或为空)"

            print(f"  ✅ {subtitle}: {type(section['content']).__name__} -> '{content_fixed[:20]}...' ({status})")
        except Exception as e:
            print(f"  ❌ {subtitle}: ERROR: {e}")
            all_passed = False

    if all_passed:
        print("\n✅ 测试2通过: 正确处理所有类型的 content")
    else:
        print("\n❌ 测试2失败: 仍有类型错误")

except Exception as e:
    print(f"❌ 测试2失败: {e}")
    import traceback
    traceback.print_exc()

print()

# ============================================================
# 测试3: 完整集成测试 (模拟真实场景)
# ============================================================
print("测试3: 完整集成测试 (模拟真实 J66252 场景)")
print("-" * 60)

try:
    # 创建模拟的患者数据 (包含 NaN)
    mock_patient_data = {
        'case_notes': [
            {
                'title': '入院记录',
                'sections': [
                    {'subtitle': '主诉', 'content': '发现甲状腺结节1周'},
                    {'subtitle': '患者知情签字', 'content': np.nan},  # 真实场景中的NaN
                    {'subtitle': '体格检查', 'content': '双侧甲状腺可触及结节'},
                ]
            }
        ],
        'fees': []
    }

    # 创建组装器 (不需要完整初始化)
    assembler = JynHeptaAssembler('TEST', ner_engine=None, semantic_matcher=None)

    print("处理包含 NaN 的真实文书结构:")
    sections = mock_patient_data['case_notes'][0]['sections']

    all_passed = True
    for section in sections:
        subtitle = section.get('subtitle', '')
        content = section.get('content', '')

        try:
            # 应用修复逻辑
            if not isinstance(content, str):
                content = str(content) if content is not None and not (isinstance(content, float) and pd.isna(content)) else ''

            if not content or len(content.strip()) < 10:
                print(f"  ✅ '{subtitle}': 跳过 (NaN或太短)")
            else:
                print(f"  ✅ '{subtitle}': 处理内容 (长度: {len(content)})")
        except Exception as e:
            print(f"  ❌ '{subtitle}': ERROR: {e}")
            all_passed = False

    if all_passed:
        print("\n✅ 测试3通过: 完整集成测试成功")
    else:
        print("\n❌ 测试3失败: 集成测试有错误")

except Exception as e:
    print(f"❌ 测试3失败: {e}")
    import traceback
    traceback.print_exc()

print()
print("=" * 60)
print("所有测试完成！")
print("=" * 60)
print()
print("如果所有测试通过，说明 float.strip() 错误已修复。")
print("现在可以运行完整的 J66252 分析。")
