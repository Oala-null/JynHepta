#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快速NER测试 - 直接使用guideline_rag_v6_3_jynhepta的初始化逻辑
只测试前5条文书
"""

import sys
import json

# 添加路径
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

def main():
    print("="*70)
    print("快速NER测试 - J66252患者（仅前5条文书）")
    print("="*70)

    # 加载患者数据
    print("\n[1/4] 加载患者数据...")
    from data_service.normalized_csv_database_connection import NormalizedCSVDatabaseConnection
    db = NormalizedCSVDatabaseConnection("/home/oala/Medgemma_Again/nightingale/shi/db_normalized")
    patient_data = db.load_patient_bundle("J66252")
    notes = patient_data.get("case_notes", [])[:5]  # 只取前5条
    fees = patient_data.get("fees", [])[:50]  # 只取前50条费用
    print(f"   ✅ 文书数: {len(notes)}, 费用数: {len(fees)}")

    # 初始化NER引擎（使用guideline_rag_v6_3_jynhepta的逻辑）
    print("\n[2/4] 初始化NER和语义匹配引擎...")
    try:
        from sentence_transformers import SentenceTransformer
        from medical_ner_engine import MedicalNEREngine
        from medical_semantic_matcher import MedicalSemanticMatcher
        from utils.medgemma_client import MedGemmaClient

        medgemma = MedGemmaClient()  # 无参数调用，自动从配置加载

        embedder = SentenceTransformer("pritamdeka/PubMedBERT-mnli-snli-scinli-scitail-mednli-stsb")
        ner_engine = MedicalNEREngine(medgemma, embedder)
        semantic_matcher = MedicalSemanticMatcher(embedder)

        print("   ✅ 引擎初始化成功")
    except Exception as e:
        print(f"   ❌ 初始化失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # 提取实体
    print("\n[3/4] 提取医学实体...")
    import pandas as pd
    notes_df = pd.DataFrame(notes)

    try:
        entities = ner_engine.extract_entities(notes_df, batch_size=5)
        print(f"   ✅ 提取了 {len(entities)} 个实体")

        # 显示前10个
        print(f"\n   实体示例（前10个）:")
        for i, entity in enumerate(entities[:10], 1):
            print(f"      {i}. {entity['text']} [{entity['type']}] (频次:{entity['frequency']})")

    except Exception as e:
        print(f"   ❌ 提取失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # 语义匹配
    print(f"\n[4/4] 语义匹配...")
    try:
        consumption_df = pd.DataFrame(fees)
        semantic_matcher.precompute_consumption_embeddings(consumption_df)

        entity_matches = semantic_matcher.match_all_entities(entities, consumption_df, top_k=3)
        print(f"   ✅ {len(entity_matches)} 个实体有匹配结果")

        # 显示前5个匹配
        print(f"\n   匹配示例（前5个）:")
        for i, (entity_text, matches) in enumerate(list(entity_matches.items())[:5], 1):
            if matches:
                best = matches[0]
                print(f"      {i}. {entity_text} → {best['consumption_item']}")
                print(f"         分数: {best['match_score']:.3f}, 类型: {best['match_type']}")

        # 双向链接
        forward_links, backward_links = semantic_matcher.build_bidirectional_links(
            entity_matches, entities, consumption_df
        )
        print(f"\n   ✅ 双向链接: {len(forward_links)} 正向, {len(backward_links)} 反向")

    except Exception as e:
        print(f"   ❌ 匹配失败: {e}")
        import traceback
        traceback.print_exc()
        return

    print("\n" + "="*70)
    print("✅ 测试成功！NER系统工作正常")
    print("="*70)

if __name__ == "__main__":
    main()
