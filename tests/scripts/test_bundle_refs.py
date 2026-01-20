#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速测试 v3.0.1 bundle_refs 反向链接功能

目的: 验证 _add_bundle_refs_to_consumption 方法是否正确添加反向链接
"""

import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend")

from jynhepta.jynhepta_assembler import JynHeptaAssembler

# 模拟测试数据
def test_add_bundle_refs():
    print("=" * 60)
    print("测试: _add_bundle_refs_to_consumption 方法")
    print("=" * 60)

    assembler = JynHeptaAssembler(patient_id="TEST001")

    # 模拟 consumption_events (消费时间树)
    consumption_events = [
        {'fee_index': 0, 'consumption_item': '甲状腺癌根治术', 'amount': 4232.0},
        {'fee_index': 1, 'consumption_item': '超声刀', 'amount': 3500.0},
        {'fee_index': 2, 'consumption_item': '病理检查', 'amount': 800.0},
        {'fee_index': 3, 'consumption_item': '丙泊酚', 'amount': 150.0},
    ]

    # 模拟 context_bundles (上下文消费束)
    context_bundles = [
        {
            'context_id': 'ctx_0',
            'note_title': '手术记录',
            'consumption_bundle': [
                {'item_name': '甲状腺癌根治术', 'fee_index': 0},
                {'item_name': '超声刀', 'fee_index': 1},
            ]
        },
        {
            'context_id': 'ctx_1',
            'note_title': '麻醉记录',
            'consumption_bundle': [
                {'item_name': '丙泊酚', 'fee_index': 3},
            ]
        },
        {
            'context_id': 'ctx_2',
            'note_title': '手术记录',
            'section_subtitle': '术后病理',
            'consumption_bundle': [
                {'item_name': '病理检查', 'fee_index': 2},
            ]
        },
    ]

    # 调用测试方法
    updated_events = assembler._add_bundle_refs_to_consumption(
        consumption_events,
        context_bundles
    )

    # 验证结果
    print("\n✅ 测试结果:\n")
    for event in updated_events:
        bundle_refs = event.get('bundle_refs', [])
        print(f"消费项目: {event['consumption_item']}")
        print(f"  fee_index: {event['fee_index']}")
        print(f"  bundle_refs: {bundle_refs}")
        print(f"  关联的上下文块数量: {len(bundle_refs)}")
        print()

    # 验证逻辑
    assert updated_events[0]['bundle_refs'] == ['ctx_0'], "fee_index=0 应该关联到 ctx_0"
    assert updated_events[1]['bundle_refs'] == ['ctx_0'], "fee_index=1 应该关联到 ctx_0"
    assert updated_events[2]['bundle_refs'] == ['ctx_2'], "fee_index=2 应该关联到 ctx_2"
    assert updated_events[3]['bundle_refs'] == ['ctx_1'], "fee_index=3 应该关联到 ctx_1"

    print("=" * 60)
    print("✅ 所有断言通过！bundle_refs 反向链接功能正常")
    print("=" * 60)

if __name__ == '__main__':
    test_add_bundle_refs()
