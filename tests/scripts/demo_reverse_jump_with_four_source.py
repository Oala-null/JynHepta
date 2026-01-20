#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
反向跳转 + 四源匹配 Demo
========================

演示：从消费项目反向跳转到文书证据段落，并显示四源匹配内容
"""

import json

def create_demo_data_with_reverse_jump():
    """创建包含反向跳转和四源匹配的演示数据"""

    # 模拟临床文书（完整内容）
    clinical_notes = [
        {
            "note_id": 0,
            "title": "入院记录",
            "category": "病史采集",
            "time": "2024-07-01 14:00",
            "sections": [
                {
                    "section_id": "s0_0",
                    "section_title": "主诉",
                    "content": "发现甲状腺结节2年，拟行手术治疗入院。"
                },
                {
                    "section_id": "s0_1",
                    "section_title": "现病史",
                    "content": "患者2年前体检时发现甲状腺结节，当时未予重视。近半年复查超声检查提示结节增大，建议手术治疗。患者为求进一步诊治来我院。"
                }
            ]
        },
        {
            "note_id": 1,
            "title": "辅助检查记录",
            "category": "辅助检查",
            "time": "2024-07-02 09:00",
            "sections": [
                {
                    "section_id": "s1_0",
                    "section_title": "超声检查",
                    "content": "患者甲状腺超声检查显示：左叶低回声结节，大小约1.2x0.8cm，边界不清晰，内部回声不均匀，CDFI显示血流信号丰富。颈部淋巴结未见明显肿大。超声诊断：甲状腺左叶结节，TI-RADS 4c类，建议穿刺活检或手术治疗。"
                },
                {
                    "section_id": "s1_1",
                    "section_title": "血常规",
                    "content": "血常规检查结果：白细胞 6.8×10^9/L，红细胞 4.5×10^12/L，血红蛋白 135g/L，血小板 220×10^9/L。各项指标均在正常范围内，可以耐受手术。"
                },
                {
                    "section_id": "s1_2",
                    "section_title": "心电图",
                    "content": "心电图检查：窦性心律，心率72次/分，PR间期0.16s，QRS时限0.08s，各导联未见明显ST-T改变。结论：心电图正常，无手术禁忌。"
                }
            ]
        },
        {
            "note_id": 2,
            "title": "手术记录",
            "category": "手术记录",
            "time": "2024-07-07 10:00",
            "sections": [
                {
                    "section_id": "s2_0",
                    "section_title": "手术经过",
                    "content": "患者全麻满意后，取仰卧位，颈部垫枕，常规消毒铺巾。于颈前做横弧形切口，逐层切开皮肤、皮下组织及颈阔肌。分离颈前肌群，显露甲状腺。探查发现左叶结节，质地较硬，与周围组织粘连。游离左侧喉返神经，保护甲状旁腺。完整切除左叶甲状腺及峡部，术中快速冷冻切片病理检查提示：甲状腺乳头状癌。遂行中央区淋巴结清扫术。"
                }
            ]
        }
    ]

    # 消费项目列表
    consumption_items = [
        {
            "fee_index": 0,
            "项目名称": "甲状腺超声检查",
            "类别": "检查",
            "金额": 120.00,
            "执行时间": "2024-07-02 09:30",
            "执行科室": "超声科",
            "数量": 1,
            "单价": 120.00
        },
        {
            "fee_index": 1,
            "项目名称": "血常规检查",
            "类别": "检查",
            "金额": 50.00,
            "执行时间": "2024-07-02 08:00",
            "执行科室": "检验科",
            "数量": 1,
            "单价": 50.00
        },
        {
            "fee_index": 2,
            "项目名称": "心电图检查",
            "类别": "检查",
            "金额": 80.00,
            "执行时间": "2024-07-02 10:00",
            "执行科室": "心电图室",
            "数量": 1,
            "单价": 80.00
        },
        {
            "fee_index": 3,
            "项目名称": "甲状腺全切除术",
            "类别": "手术",
            "金额": 8000.00,
            "执行时间": "2024-07-07 10:00",
            "执行科室": "外科",
            "数量": 1,
            "单价": 8000.00
        }
    ]

    # Magic Links（包含四源匹配和反向跳转信息）
    magic_links = {
        "entities_matched": 3,

        # 正向链接：文书实体 → 消费项目
        "forward_links": {
            "超声检查": [{
                "fee_index": 0,
                "match_score": 0.92,
                "match_type": "semantic"
            }],
            "血常规": [{
                "fee_index": 1,
                "match_score": 0.88,
                "match_type": "semantic"
            }],
            "心电图": [{
                "fee_index": 2,
                "match_score": 0.95,
                "match_type": "semantic"
            }]
        },

        # 反向链接：消费项目 → 文书段落 + 四源匹配
        "backward_links": {
            "0": {  # 甲状腺超声检查
                "entity_refs": ["超声检查"],

                # 🆕 文书证据段落引用（用于反向跳转）
                "note_evidence_sections": [
                    {
                        "note_id": 1,
                        "section_id": "s1_0",
                        "note_title": "辅助检查记录",
                        "section_title": "超声检查",
                        "excerpt": "患者甲状腺超声检查显示：左叶低回声结节，大小约1.2x0.8cm，边界不清晰，内部回声不均匀，CDFI显示血流信号丰富。颈部淋巴结未见明显肿大。",
                        "time": "2024-07-02 09:00",
                        "relevance_score": 0.95
                    },
                    {
                        "note_id": 0,
                        "section_id": "s0_1",
                        "note_title": "入院记录",
                        "section_title": "现病史",
                        "excerpt": "近半年复查超声检查提示结节增大，建议手术治疗。",
                        "time": "2024-07-01 14:00",
                        "relevance_score": 0.72
                    }
                ],

                # 🆕 四源匹配分析
                "four_source_analysis": {
                    "source_1_guideline": {
                        "推荐等级": "必做项目",
                        "指南描述": "术前必须进行超声检查以评估甲状腺结节的性质、大小、位置及周围淋巴结情况",
                        "注意事项": "重点观察结节的边界、回声特征、血流信号，评估TI-RADS分级"
                    },
                    "source_2_standard": {
                        "标准名称": "甲状腺超声检查",
                        "标准费用": 120.00,
                        "类别": "检查",
                        "编码": "B超-001"
                    },
                    "source_3_actual": {
                        "项目名称": "甲状腺超声检查",
                        "实际费用": 120.00,
                        "执行时间": "2024-07-02 09:30",
                        "执行科室": "超声科",
                        "数量": 1.0,
                        "单价": 120.00
                    },
                    "source_4_note_evidence": [
                        {
                            "content": "患者甲状腺超声检查显示：左叶低回声结节，大小约1.2x0.8cm，边界不清晰，内部回声不均匀，CDFI显示血流信号丰富。超声诊断：甲状腺左叶结节，TI-RADS 4c类。",
                            "note_title": "辅助检查记录",
                            "section_title": "超声检查",
                            "time": "2024-07-02 09:00"
                        }
                    ],
                    "ai_summary": "该'甲状腺超声检查'为指南必做项目。标准费用¥120.00，实际费用¥120.00，费用符合标准。文书记录详细，包含结节大小、边界、回声特征及TI-RADS分级，符合诊疗规范。"
                }
            },

            "1": {  # 血常规检查
                "entity_refs": ["血常规"],
                "note_evidence_sections": [
                    {
                        "note_id": 1,
                        "section_id": "s1_1",
                        "note_title": "辅助检查记录",
                        "section_title": "血常规",
                        "excerpt": "血常规检查结果：白细胞 6.8×10^9/L，红细胞 4.5×10^12/L，血红蛋白 135g/L，血小板 220×10^9/L。各项指标均在正常范围内。",
                        "time": "2024-07-02 09:00",
                        "relevance_score": 0.98
                    }
                ],
                "four_source_analysis": {
                    "source_1_guideline": {
                        "推荐等级": "必做项目",
                        "指南描述": "术前常规检查，评估患者一般状况及手术耐受性",
                        "注意事项": "注意血红蛋白、白细胞、血小板计数是否在正常范围"
                    },
                    "source_2_standard": {
                        "标准名称": "血常规检查",
                        "标准费用": 50.00,
                        "类别": "检查"
                    },
                    "source_3_actual": {
                        "项目名称": "血常规检查",
                        "实际费用": 50.00,
                        "执行时间": "2024-07-02 08:00",
                        "执行科室": "检验科",
                        "数量": 1.0,
                        "单价": 50.00
                    },
                    "source_4_note_evidence": [
                        {
                            "content": "血常规检查结果：白细胞 6.8×10^9/L，红细胞 4.5×10^12/L，血红蛋白 135g/L，血小板 220×10^9/L。各项指标均在正常范围内，可以耐受手术。",
                            "note_title": "辅助检查记录",
                            "section_title": "血常规",
                            "time": "2024-07-02 09:00"
                        }
                    ],
                    "ai_summary": "该'血常规检查'为指南必做项目。标准费用¥50.00，实际费用¥50.00，费用符合标准。检查结果显示各项指标正常，患者可耐受手术。"
                }
            },

            "3": {  # 甲状腺全切除术
                "entity_refs": ["甲状腺全切除术", "手术"],
                "note_evidence_sections": [
                    {
                        "note_id": 2,
                        "section_id": "s2_0",
                        "note_title": "手术记录",
                        "section_title": "手术经过",
                        "excerpt": "完整切除左叶甲状腺及峡部，术中快速冷冻切片病理检查提示：甲状腺乳头状癌。遂行中央区淋巴结清扫术。",
                        "time": "2024-07-07 10:00",
                        "relevance_score": 0.93
                    }
                ],
                "four_source_analysis": {
                    "source_1_guideline": {
                        "推荐等级": "根据病情决定",
                        "指南描述": "对于甲状腺癌患者，推荐行甲状腺全切除术或近全切除术",
                        "注意事项": "术中注意保护喉返神经和甲状旁腺，必要时行淋巴结清扫"
                    },
                    "source_2_standard": {
                        "标准名称": "甲状腺全切除术",
                        "标准费用": 8000.00,
                        "类别": "手术"
                    },
                    "source_3_actual": {
                        "项目名称": "甲状腺全切除术",
                        "实际费用": 8000.00,
                        "执行时间": "2024-07-07 10:00",
                        "执行科室": "外科",
                        "数量": 1.0,
                        "单价": 8000.00
                    },
                    "source_4_note_evidence": [
                        {
                            "content": "游离左侧喉返神经，保护甲状旁腺。完整切除左叶甲状腺及峡部，术中快速冷冻切片病理检查提示：甲状腺乳头状癌。遂行中央区淋巴结清扫术。",
                            "note_title": "手术记录",
                            "section_title": "手术经过",
                            "time": "2024-07-07 10:00"
                        }
                    ],
                    "ai_summary": "该'甲状腺全切除术'符合指南推荐。术中病理提示乳头状癌，行全切除术及淋巴结清扫符合规范。标准费用¥8000.00，实际费用¥8000.00，费用合理。手术记录详细，包含神经保护、腺体保护等关键步骤。"
                }
            }
        }
    }

    return {
        "project_name": "JynHepta",
        "patient_id": "DEMO_REVERSE",
        "clinical_notes": {
            "all_notes": clinical_notes,
            "total_count": len(clinical_notes)
        },
        "consumption_timeline": {
            "events": consumption_items,
            "total_count": len(consumption_items)
        },
        "magic_links": magic_links
    }


def print_reverse_jump_demo():
    """演示反向跳转功能"""

    data = create_demo_data_with_reverse_jump()

    print("=" * 80)
    print("反向跳转 + 四源匹配 Demo")
    print("=" * 80)

    print("\n📊 场景演示：从消费项目跳转到文书证据段落\n")

    # 演示反向跳转
    for fee_idx, backward in data["magic_links"]["backward_links"].items():
        fee_item = data["consumption_timeline"]["events"][int(fee_idx)]

        print("─" * 80)
        print(f"💰 点击消费项目：{fee_item['项目名称']} (¥{fee_item['金额']:.2f})")
        print("─" * 80)

        print(f"\n关联实体: {', '.join(backward['entity_refs'])}")

        # 显示文书证据段落（反向跳转目标）
        print(f"\n📝 跳转到文书证据段落 ({len(backward['note_evidence_sections'])} 处):\n")

        for i, section in enumerate(backward['note_evidence_sections'], 1):
            print(f"  {i}. [{section['note_title']}] {section['section_title']}")
            print(f"     时间: {section['time']}")
            print(f"     相关度: {section['relevance_score']:.0%}")
            print(f"     内容: {section['excerpt'][:100]}...")
            print()

        # 同时显示四源匹配内容（弹窗）
        print("\n🔍 弹窗显示四源匹配分析:\n")

        four_source = backward['four_source_analysis']

        print("  📖 Source 1: 指南要求")
        print(f"     推荐等级: {four_source['source_1_guideline']['推荐等级']}")
        print(f"     指南描述: {four_source['source_1_guideline']['指南描述'][:60]}...")

        print("\n  📋 Source 2: 标准清单")
        print(f"     标准名称: {four_source['source_2_standard']['标准名称']}")
        print(f"     标准费用: ¥{four_source['source_2_standard']['标准费用']:.2f}")

        print("\n  💰 Source 3: 实际消费")
        print(f"     项目名称: {four_source['source_3_actual']['项目名称']}")
        print(f"     实际费用: ¥{four_source['source_3_actual']['实际费用']:.2f}")
        print(f"     执行科室: {four_source['source_3_actual']['执行科室']}")

        print("\n  📝 Source 4: 文书证据")
        for evidence in four_source['source_4_note_evidence']:
            print(f"     [{evidence['note_title']}] {evidence['section_title']}")
            print(f"     {evidence['content'][:80]}...")

        print(f"\n  🤖 AI总结:")
        print(f"     {four_source['ai_summary']}")

        print("\n" + "=" * 80 + "\n")

    # 保存JSON
    output_file = "/tmp/demo_reverse_jump_four_source.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    print(f"✅ Demo JSON 已保存到: {output_file}")
    print("\n💡 前端实现要点:")
    print("  1. 点击消费项目 → 读取 backward_links[fee_index]")
    print("  2. 显示四源匹配模态框")
    print("  3. Source 4 中的每个文书证据可点击")
    print("  4. 点击文书证据 → 跳转到对应的 note_id + section_id")
    print("  5. 高亮显示该段落")


if __name__ == "__main__":
    print_reverse_jump_demo()
