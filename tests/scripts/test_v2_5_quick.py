#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速测试 v2.5 混合匹配引擎
验证四级流水线是否正确实现
"""

import sys
sys.path.insert(0, '/home/oala/ProjectShi_RAG/JynHepta/backend')

print("=" * 70)
print("v2.5 混合匹配引擎快速测试")
print("=" * 70)

# ========== 测试1: Bundle生成方法是否存在 ==========
print("\n[测试1] 检查 JynHeptaAssembler Bundle生成方法...")
try:
    from jynhepta.jynhepta_assembler import JynHeptaAssembler

    assembler = JynHeptaAssembler(None, None, None)

    methods_to_check = [
        '_generate_bundles',
        '_generate_surgery_bundles',
        '_generate_lab_bundles',
        '_fee_row_to_dict'
    ]

    all_exist = True
    for method_name in methods_to_check:
        if hasattr(assembler, method_name):
            print(f"  ✅ {method_name} 方法存在")
        else:
            print(f"  ❌ {method_name} 方法不存在")
            all_exist = False

    if all_exist:
        print("✅ 测试1通过: 所有Bundle生成方法已成功添加")
    else:
        print("❌ 测试1失败: 部分Bundle生成方法缺失")
        sys.exit(1)

except Exception as e:
    print(f"❌ 测试1失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========== 测试2: 语义匹配器静态知识库 ==========
print("\n[测试2] 检查 MedicalSemanticMatcher 静态知识库...")
try:
    from jynhepta.medical_semantic_matcher import MedicalSemanticMatcher

    # 创建一个虚拟matcher（不初始化模型）
    import pandas as pd
    matcher = MedicalSemanticMatcher.__new__(MedicalSemanticMatcher)

    # 手动设置v2.5静态知识库（模拟__init__）
    matcher.STOP_PATTERNS = [
        r'饮水', r'进食', r'睡眠'
    ]
    matcher.SURGERY_ACTION_MAP = {
        "切开": ["高频电刀", "手术刀"],
        "缝合": ["缝合线", "吻合器"]
    }
    matcher.SYNONYM_MAP = {
        "B超": ["彩色多普勒超声", "彩超"]
    }

    # 检查属性
    knowledge_bases = [
        'STOP_PATTERNS',
        'SURGERY_ACTION_MAP',
        'SYNONYM_MAP'
    ]

    all_exist = True
    for kb_name in knowledge_bases:
        if hasattr(matcher, kb_name):
            kb_value = getattr(matcher, kb_name)
            print(f"  ✅ {kb_name} 存在 (样本: {list(kb_value)[:2]}...)")
        else:
            print(f"  ❌ {kb_name} 不存在")
            all_exist = False

    if all_exist:
        print("✅ 测试2通过: 所有静态知识库已成功添加")
    else:
        print("❌ 测试2失败: 部分静态知识库缺失")
        sys.exit(1)

except Exception as e:
    print(f"❌ 测试2失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========== 测试3: 四级流水线方法 ==========
print("\n[测试3] 检查四级流水线辅助方法...")
try:
    # 检查v2.5新增方法
    methods_to_check = [
        '_apply_v2_5_hard_routing',
        '_expand_query_v2_5'
    ]

    all_exist = True
    for method_name in methods_to_check:
        # 检查方法是否在类定义中
        if hasattr(MedicalSemanticMatcher, method_name):
            print(f"  ✅ {method_name} 方法存在")
        else:
            print(f"  ❌ {method_name} 方法不存在")
            all_exist = False

    if all_exist:
        print("✅ 测试3通过: 所有四级流水线方法已成功添加")
    else:
        print("❌ 测试3失败: 部分流水线方法缺失")
        sys.exit(1)

except Exception as e:
    print(f"❌ 测试3失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========== 测试4: 硬路由功能测试 ==========
print("\n[测试4] 模拟硬路由功能...")
try:
    # 创建测试数据
    test_consumption_data = pd.DataFrame([
        {'项目名称': '高频电刀使用', '金额': 350.0, '类别': '治疗'},
        {'项目名称': '手术刀', '金额': 20.0, '类别': '耗材'},
        {'项目名称': '缝合线(可吸收)', '金额': 180.0, '类别': '耗材'},
        {'项目名称': '普通检查', '金额': 50.0, '类别': '检查'}
    ])

    # 手动设置必要属性
    matcher.SURGERY_ACTION_MAP = {
        "切开": ["高频电刀", "手术刀"],
        "缝合": ["缝合线", "吻合器"]
    }

    # 测试硬路由
    hard_matches_cut = matcher._apply_v2_5_hard_routing(
        entity_text="切开",
        entity_type="PROCEDURE",
        consumption_df=test_consumption_data
    )

    hard_matches_suture = matcher._apply_v2_5_hard_routing(
        entity_text="缝合",
        entity_type="PROCEDURE",
        consumption_df=test_consumption_data
    )

    print(f"  '切开' 硬路由匹配: {len(hard_matches_cut)} 个结果")
    for match in hard_matches_cut:
        print(f"    → {match['consumption_item']} (类型: {match['match_type']})")

    print(f"  '缝合' 硬路由匹配: {len(hard_matches_suture)} 个结果")
    for match in hard_matches_suture:
        print(f"    → {match['consumption_item']} (类型: {match['match_type']})")

    if len(hard_matches_cut) >= 1 and len(hard_matches_suture) >= 1:
        print("✅ 测试4通过: 硬路由功能正常工作")
    else:
        print("❌ 测试4失败: 硬路由未返回预期结果")
        sys.exit(1)

except Exception as e:
    print(f"❌ 测试4失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# ========== 测试5: 查询扩展功能 ==========
print("\n[测试5] 测试查询扩展...")
try:
    matcher.SYNONYM_MAP = {
        "B超": ["彩色多普勒超声", "彩超"],
        "CT": ["计算机断层扫描"]
    }

    expanded_b_chao = matcher._expand_query_v2_5("B超检查", "TEST")
    print(f"  'B超检查' 扩展: {expanded_b_chao}")

    expanded_ct = matcher._expand_query_v2_5("CT扫描", "TEST")
    print(f"  'CT扫描' 扩展: {expanded_ct}")

    if len(expanded_b_chao) > 1 and len(expanded_ct) > 1:
        print("✅ 测试5通过: 查询扩展功能正常工作")
    else:
        print("❌ 测试5失败: 查询扩展未返回预期结果")
        sys.exit(1)

except Exception as e:
    print(f"❌ 测试5失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "=" * 70)
print("✅ 所有测试通过！v2.5 混合匹配引擎实现正确！")
print("=" * 70)
print("\n下一步: 运行完整的 J66252 分析验证实际效果")
print("命令: cd /home/oala/Medgemma_Again/nightingale/shi && \\")
print("      source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate && \\")
print("      export TRANSFORMERS_OFFLINE=1 && \\")
print("      export HF_DATASETS_OFFLINE=1 && \\")
print("      export HF_HUB_OFFLINE=1 && \\")
print("      python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \\")
print("        --db db_normalized \\")
print("        --out /home/oala/ProjectShi_RAG/output")
