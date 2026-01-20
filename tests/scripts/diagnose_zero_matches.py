#!/usr/bin/env python3
"""
诊断脚本: 分析为什么语义匹配返回0个匹配结果
"""
import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

import pandas as pd
from collections import Counter

print("=" * 80)
print("Phase 3 零匹配诊断脚本")
print("=" * 80)

# 1. 加载患者数据
print("\n[1] 加载患者数据...")
from data_service.db_accessor import DatabaseAccessor
db = DatabaseAccessor("/home/oala/Medgemma_Again/nightingale/shi/db_normalized")
patient_data = db.load_patient_bundle("J40485")

# 2. 模拟NER提取（简化版，直接读取已知实体）
print("\n[2] 检查文书数据...")
notes_raw = patient_data.get("case_notes", [])
notes_df = pd.DataFrame(notes_raw)
print(f"   文书数量: {len(notes_df)}")
print(f"   文书字段: {list(notes_df.columns)}")

# 3. 检查消费项目数据
print("\n[3] 检查消费项目数据...")
consumption_raw = patient_data.get("consumption_events_integrated", [])
consumption_df = pd.DataFrame(consumption_raw)
print(f"   消费项目数量: {len(consumption_df)}")
print(f"   消费项目字段: {list(consumption_df.columns)}")

if not consumption_df.empty:
    print(f"\n   前5个项目名称:")
    if '项目名称' in consumption_df.columns:
        for idx, name in enumerate(consumption_df['项目名称'].head(5), 1):
            print(f"   {idx}. {name}")
    else:
        print("   ⚠️ 未找到'项目名称'字段!")

    print(f"\n   类别分布:")
    if '类别' in consumption_df.columns:
        category_counts = consumption_df['类别'].value_counts()
        for cat, count in category_counts.items():
            print(f"   {cat}: {count}个")
    else:
        print("   ⚠️ 未找到'类别'字段!")

# 4. 加载实际NER引擎测试
print("\n[4] 初始化NER和语义匹配引擎...")
try:
    from ai.medgemma_client import MedGemmaClient
    from sentence_transformers import SentenceTransformer
    from medical_ner_engine import MedicalNEREngine
    from medical_semantic_matcher import MedicalSemanticMatcher

    llm = MedGemmaClient(base_url="http://192.168.31.196:11434")
    embedder = SentenceTransformer("neuml/pubmedbert-base-embeddings")

    ner_engine = MedicalNEREngine(llm, embedder)
    semantic_matcher = MedicalSemanticMatcher(embedder)

    print("   ✅ 引擎初始化成功")

    # 5. 提取实体（只处理前5条文书进行快速测试）
    print("\n[5] 提取医学实体（前5条文书快速测试）...")
    test_notes_df = notes_df.head(5).copy()
    entities = ner_engine.extract_entities(test_notes_df)

    print(f"   提取到 {len(entities)} 个唯一实体")

    # 统计实体类型
    type_counts = Counter([e['type'] for e in entities])
    print(f"\n   实体类型分布:")
    for etype, count in type_counts.most_common():
        print(f"   {etype}: {count}个")

    # 显示前10个实体
    print(f"\n   前10个实体:")
    for idx, entity in enumerate(entities[:10], 1):
        print(f"   {idx}. {entity['text']} [{entity['type']}] (频次: {entity['frequency']})")

    # 6. 执行语义匹配
    print("\n[6] 执行语义匹配...")
    entity_matches = semantic_matcher.match_all_entities(
        entities,
        consumption_df,
        top_k=5
    )

    print(f"   匹配成功的实体数: {len(entity_matches)}")

    if entity_matches:
        print(f"\n   匹配详情:")
        for entity_text, matches in list(entity_matches.items())[:3]:
            print(f"\n   实体: {entity_text}")
            for match in matches[:3]:
                print(f"      → {match['consumption_item']} (分数: {match['score']:.3f}, 类型: {match['match_type']})")
    else:
        print("   ⚠️ 没有找到任何匹配!")

        # 7. 详细诊断为什么没有匹配
        print("\n[7] 诊断零匹配原因...")

        # 检查是否所有实体都被过滤掉
        filtered_types = ['DIAGNOSIS', 'ANATOMY']
        filtered_count = sum(1 for e in entities if e['type'] in filtered_types)
        matchable_count = len(entities) - filtered_count

        print(f"   总实体数: {len(entities)}")
        print(f"   被过滤实体数 (DIAGNOSIS/ANATOMY): {filtered_count}")
        print(f"   可匹配实体数 (PROCEDURE/TEST/MEDICATION): {matchable_count}")

        if matchable_count == 0:
            print("\n   ❌ 问题根源: 所有实体都是DIAGNOSIS或ANATOMY类型,被匹配过滤器排除!")
            print("   解决方案: 调整medical_semantic_matcher.py中的过滤逻辑")
        else:
            print(f"\n   有 {matchable_count} 个可匹配实体,但仍然0匹配")
            print("   可能原因:")
            print("   1. 语义相似度阈值过高 (当前0.80)")
            print("   2. 实体名称和消费项目名称差异太大")
            print("   3. 消费项目embedding预计算有问题")

            # 手动测试一个实体的相似度
            if matchable_count > 0:
                test_entity = next(e for e in entities if e['type'] not in filtered_types)
                print(f"\n   手动测试实体: {test_entity['text']} [{test_entity['type']}]")

                entity_emb = test_entity['embedding']

                # 计算与所有消费项目的相似度
                from numpy.linalg import norm
                import numpy as np

                if '项目名称' in consumption_df.columns:
                    test_items = consumption_df['项目名称'].head(10).tolist()
                    print(f"\n   与前10个消费项目的相似度:")

                    for item_name in test_items:
                        item_emb = embedder.encode(str(item_name), normalize_embeddings=True)
                        similarity = float(np.dot(entity_emb, item_emb))
                        print(f"   {item_name}: {similarity:.4f}")

except Exception as e:
    import traceback
    print(f"   ❌ 错误: {e}")
    traceback.print_exc()

print("\n" + "=" * 80)
print("诊断完成")
print("=" * 80)
