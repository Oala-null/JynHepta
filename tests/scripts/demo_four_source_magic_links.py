#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
四源匹配 Magic Links Demo
========================

快速演示四源匹配功能（不完整实现，仅用于演示）
"""

import json
import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")

from pathlib import Path

# 模拟的四源数据
DEMO_GUIDELINE = {
    "超声检查": {
        "推荐等级": "必做项目",
        "指南描述": "术前必须进行超声检查以评估甲状腺结节的性质、大小、位置及周围淋巴结情况",
        "注意事项": "重点观察结节的边界、回声特征、血流信号"
    },
    "血常规": {
        "推荐等级": "必做项目",
        "指南描述": "术前常规检查，评估患者一般状况",
        "注意事项": "注意血红蛋白、白细胞、血小板计数"
    },
    "心电图": {
        "推荐等级": "必做项目",
        "指南描述": "术前心脏功能评估",
        "注意事项": "排除心律失常和心肌缺血"
    }
}

DEMO_STANDARD_FEES = {
    "甲状腺超声检查": {"标准费用": 120.00, "类别": "检查"},
    "血常规检查": {"标准费用": 50.00, "类别": "检查"},
    "心电图检查": {"标准费用": 80.00, "类别": "检查"},
    "甲状腺全切除术": {"标准费用": 8000.00, "类别": "手术"},
}

DEMO_NOTES = [
    {
        "content": "患者甲状腺超声检查显示：左叶低回声结节，大小约1.2x0.8cm，边界不清晰，内部回声不均匀，CDFI显示血流信号丰富。颈部淋巴结未见明显肿大。",
        "category": "辅助检查",
        "time": "2024-07-02 09:30"
    },
    {
        "content": "血常规检查结果：白细胞 6.8×10^9/L，红细胞 4.5×10^12/L，血红蛋白 135g/L，血小板 220×10^9/L。各项指标均在正常范围内。",
        "category": "辅助检查",
        "time": "2024-07-02 08:00"
    },
    {
        "content": "心电图检查：窦性心律，心率72次/分，各导联未见明显异常。",
        "category": "辅助检查",
        "time": "2024-07-02 10:00"
    }
]


def create_demo_magic_links():
    """创建演示用的 Magic Links（包含四源匹配）"""

    # 模拟的匹配结果
    demo_matches = [
        {
            "entity": "超声检查",
            "fee_index": 0,
            "item_name": "甲状腺超声检查",
            "actual_fee": 120.00,
            "time": "2024-07-02 09:30",
            "dept": "超声科",
            "match_score": 0.92
        },
        {
            "entity": "血常规",
            "fee_index": 1,
            "item_name": "血常规检查",
            "actual_fee": 50.00,
            "time": "2024-07-02 08:00",
            "dept": "检验科",
            "match_score": 0.88
        },
        {
            "entity": "心电图",
            "fee_index": 2,
            "item_name": "心电图检查",
            "actual_fee": 80.00,
            "time": "2024-07-02 10:00",
            "dept": "心电图室",
            "match_score": 0.95
        }
    ]

    # 构建增强的 Magic Links
    magic_links = {
        "entities_matched": 3,
        "forward_links": {},
        "backward_links": {}
    }

    for match in demo_matches:
        entity = match["entity"]

        # 构建四源分析
        four_source = build_four_source_analysis(match)

        # Forward link
        magic_links["forward_links"][entity] = [{
            "fee_index": match["fee_index"],
            "match_score": match["match_score"],
            "match_type": "semantic",
            "four_source_analysis": four_source
        }]

        # Backward link
        note_refs = find_note_references(match["item_name"], entity)
        magic_links["backward_links"][str(match["fee_index"])] = {
            "entity_refs": [entity],
            "note_references": note_refs
        }

    return magic_links


def build_four_source_analysis(match):
    """构建四源分析"""

    entity = match["entity"]
    item_name = match["item_name"]

    # Source 1: 指南要求
    guideline = DEMO_GUIDELINE.get(entity, {
        "推荐等级": "未在指南中明确提及",
        "指南描述": "",
        "注意事项": ""
    })

    # Source 2: 标准清单
    standard = DEMO_STANDARD_FEES.get(item_name, {
        "标准费用": 0.0,
        "类别": "未分类"
    })

    # Source 3: 实际消费
    actual = {
        "项目名称": item_name,
        "实际费用": match["actual_fee"],
        "执行时间": match["time"],
        "执行科室": match["dept"],
        "数量": 1.0,
        "单价": match["actual_fee"]
    }

    # Source 4: 文书证据
    evidence = retrieve_note_evidence(entity, item_name)

    # AI总结（简化版）
    compliance = "✅ 符合" if abs(actual["实际费用"] - standard["标准费用"]) < 0.01 else "⚠️ 存在差异"
    ai_summary = f"该'{item_name}'为{guideline['推荐等级']}。标准费用¥{standard['标准费用']:.2f}，实际费用¥{actual['实际费用']:.2f}。费用{compliance}指南要求。文书中找到{len(evidence)}条相关记录。"

    return {
        "source_1_guideline": guideline,
        "source_2_standard": {
            "标准名称": item_name,
            **standard
        },
        "source_3_actual": actual,
        "source_4_note_evidence": evidence,
        "ai_summary": ai_summary
    }


def retrieve_note_evidence(entity, item_name):
    """检索文书证据（简化版：关键词匹配）"""
    evidence = []

    keywords = [entity, item_name, item_name.replace("检查", "").replace("术", "")]

    for note in DEMO_NOTES:
        # 简单的关键词匹配
        if any(kw in note["content"] for kw in keywords if kw):
            evidence.append({
                "content": note["content"][:200] + ("..." if len(note["content"]) > 200 else ""),
                "category": note["category"],
                "time": note["time"],
                "score": 0.85  # 模拟相似度分数
            })

    return evidence


def find_note_references(item_name, entity):
    """查找文书引用（用于反向跳转）"""
    references = []

    keywords = [entity, item_name]

    for idx, note in enumerate(DEMO_NOTES):
        if any(kw in note["content"] for kw in keywords if kw):
            # 提取包含关键词的句子
            sentences = note["content"].split("。")
            excerpt = next((s for s in sentences if any(kw in s for kw in keywords)), sentences[0])

            references.append({
                "note_index": idx,
                "note_title": note["category"],
                "excerpt": excerpt + "。",
                "highlight_keywords": keywords,
                "score": 0.85,
                "time": note["time"]
            })

    return references


def print_demo_results(magic_links):
    """打印演示结果"""

    print("=" * 80)
    print("四源匹配 Magic Links Demo 结果")
    print("=" * 80)

    print(f"\n📊 统计信息:")
    print(f"  • 匹配的实体数: {magic_links['entities_matched']}")
    print(f"  • 正向链接数: {len(magic_links['forward_links'])}")
    print(f"  • 反向链接数: {len(magic_links['backward_links'])}")

    print(f"\n\n{'=' * 80}")
    print("正向链接详情（实体 → 消费项目）")
    print("=" * 80)

    for entity, matches in magic_links["forward_links"].items():
        print(f"\n{'─' * 80}")
        print(f"🔵 实体: {entity}")
        print(f"{'─' * 80}")

        for match in matches:
            four_source = match["four_source_analysis"]

            print(f"\n  匹配分数: {match['match_score']:.2f}")
            print(f"  匹配类型: {match['match_type']}")

            print(f"\n  📖 Source 1: 指南要求")
            print(f"     推荐等级: {four_source['source_1_guideline']['推荐等级']}")
            print(f"     指南描述: {four_source['source_1_guideline']['指南描述'][:60]}...")

            print(f"\n  📋 Source 2: 标准清单")
            print(f"     标准名称: {four_source['source_2_standard']['标准名称']}")
            print(f"     标准费用: ¥{four_source['source_2_standard']['标准费用']:.2f}")
            print(f"     类别: {four_source['source_2_standard']['类别']}")

            print(f"\n  💰 Source 3: 实际消费")
            print(f"     项目名称: {four_source['source_3_actual']['项目名称']}")
            print(f"     实际费用: ¥{four_source['source_3_actual']['实际费用']:.2f}")
            print(f"     执行时间: {four_source['source_3_actual']['执行时间']}")
            print(f"     执行科室: {four_source['source_3_actual']['执行科室']}")

            print(f"\n  📝 Source 4: 文书证据 ({len(four_source['source_4_note_evidence'])} 条)")
            for i, evidence in enumerate(four_source['source_4_note_evidence'][:2], 1):
                print(f"     {i}. [{evidence['category']}] {evidence['time']}")
                print(f"        {evidence['content'][:80]}...")

            print(f"\n  🤖 AI总结:")
            print(f"     {four_source['ai_summary']}")

    print(f"\n\n{'=' * 80}")
    print("反向链接详情（消费项目 → 文书段落）")
    print("=" * 80)

    for fee_idx, backward in magic_links["backward_links"].items():
        print(f"\n{'─' * 80}")
        print(f"📦 费用项目 #{fee_idx}")
        print(f"{'─' * 80}")

        print(f"\n  关联实体: {', '.join(backward['entity_refs'])}")

        print(f"\n  📝 文书引用 ({len(backward['note_references'])} 条):")
        for i, ref in enumerate(backward['note_references'], 1):
            print(f"\n     {i}. [{ref['note_title']}] {ref['time']}")
            print(f"        {ref['excerpt']}")
            print(f"        关键词: {', '.join(ref['highlight_keywords'])}")


def main():
    print("\n🚀 启动四源匹配 Magic Links Demo...\n")

    # 创建演示数据
    magic_links = create_demo_magic_links()

    # 打印结果
    print_demo_results(magic_links)

    # 保存 JSON（用于前端测试）
    output_file = "/tmp/demo_four_source_magic_links.json"
    demo_json = {
        "project_name": "JynHepta",
        "patient_id": "DEMO",
        "magic_links": magic_links,
        "clinical_notes": {
            "all_notes": [
                {
                    "title": note["category"],
                    "content": note["content"],
                    "time": note["time"]
                }
                for note in DEMO_NOTES
            ],
            "total_count": len(DEMO_NOTES)
        }
    }

    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(demo_json, f, ensure_ascii=False, indent=2)

    print(f"\n\n{'=' * 80}")
    print(f"✅ Demo JSON 已保存到: {output_file}")
    print(f"{'=' * 80}")

    print("\n💡 下一步:")
    print("  1. 查看生成的 JSON 文件")
    print("  2. 使用前端 JynHepta_Viewer.html 上传此 JSON 查看效果")
    print("  3. 点击蓝色 Magic Link 查看四源分析模态框")
    print("  4. 测试反向跳转功能")


if __name__ == "__main__":
    main()
