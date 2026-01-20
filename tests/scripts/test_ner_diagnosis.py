#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NER系统诊断脚本 - 快速验证J66252的NER功能
"""

import sys
import json
from pathlib import Path

# 添加路径
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

def main():
    print("="*70)
    print("NER系统诊断 - J66252患者")
    print("="*70)

    # 1. 加载J66252数据
    print("\n[1/6] 加载患者数据...")
    from data_service.normalized_csv_database_connection import NormalizedCSVDatabaseConnection

    db_path = "/home/oala/Medgemma_Again/nightingale/shi/db_normalized"
    db = NormalizedCSVDatabaseConnection(db_path)
    patient_data = db.load_patient_bundle("J66252")

    notes = patient_data.get("case_notes", [])
    fees = patient_data.get("fees", [])
    print(f"   ✅ 文书数: {len(notes)}, 费用数: {len(fees)}")

    # 2. 初始化MedGemma客户端
    print("\n[2/6] 初始化MedGemma客户端...")
    from utils.medgemma_client import MedGemmaClient
    from utils.config_loader import get_config

    cfg = get_config()
    medgemma = MedGemmaClient(
        model=cfg.ai_model,
        base_url=cfg.ollama_base_url
    )
    print(f"   ✅ MedGemma: {cfg.ai_model}")

    # 3. 初始化Embedder
    print("\n[3/6] 初始化PubMedBERT Embedder...")
    from sentence_transformers import SentenceTransformer

    embedder = SentenceTransformer("pritamdeka/PubMedBERT-mnli-snli-scinli-scitail-mednli-stsb")
    print(f"   ✅ Embedder加载成功")

    # 4. 初始化NER引擎
    print("\n[4/6] 初始化NER引擎...")
    from medical_ner_engine import MedicalNEREngine

    ner_engine = MedicalNEREngine(medgemma, embedder)
    print(f"   ✅ NER引擎初始化完成")

    # 5. 提取实体（只处理前3条文书作为测试）
    print("\n[5/6] 提取医学实体（测试模式：前3条文书）...")
    import pandas as pd

    notes_df = pd.DataFrame(notes[:3])  # 只测试前3条
    print(f"   • 输入文书数: {len(notes_df)}")

    try:
        entities = ner_engine.extract_entities(notes_df, batch_size=3)
        print(f"   ✅ 提取到 {len(entities)} 个实体")

        # 显示前10个实体
        print(f"\n   实体示例（前10个）:")
        for i, entity in enumerate(entities[:10], 1):
            print(f"      {i}. {entity['text']} [{entity['type']}] (频次:{entity['frequency']})")

        # 实体类型统计
        from collections import Counter
        type_counts = Counter([e['type'] for e in entities])
        print(f"\n   实体类型分布: {dict(type_counts)}")

    except Exception as e:
        print(f"   ❌ 实体提取失败: {e}")
        import traceback
        traceback.print_exc()
        return

    # 6. 语义匹配测试
    print("\n[6/6] 语义匹配测试...")
    from medical_semantic_matcher import MedicalSemanticMatcher

    matcher = MedicalSemanticMatcher(embedder)

    # 准备消费数据
    consumption_df = pd.DataFrame(fees)
    print(f"   • 消费项目数: {len(consumption_df)}")

    # 预计算embeddings
    matcher.precompute_consumption_embeddings(consumption_df)

    # 匹配所有实体
    entity_matches = matcher.match_all_entities(entities, consumption_df, top_k=5)
    print(f"   ✅ 匹配完成: {len(entity_matches)} 个实体有匹配结果")

    # 显示匹配示例
    print(f"\n   匹配示例（前5个）:")
    for i, (entity_text, matches) in enumerate(list(entity_matches.items())[:5], 1):
        best_match = matches[0] if matches else None
        if best_match:
            print(f"      {i}. {entity_text} → {best_match['consumption_item']}")
            print(f"         分数: {best_match['match_score']:.3f}, 类型: {best_match['match_type']}")

    # 7. 构建双向链接
    print(f"\n[7/7] 构建双向链接...")
    forward_links, backward_links = matcher.build_bidirectional_links(
        entity_matches, entities, consumption_df
    )

    print(f"   ✅ 正向链接: {len(forward_links)}")
    print(f"   ✅ 反向链接: {len(backward_links)}")

    # 8. 总结
    print("\n" + "="*70)
    print("诊断总结:")
    print("="*70)
    print(f"✅ NER引擎: 正常工作")
    print(f"✅ 实体提取: {len(entities)} 个实体（来自3条文书）")
    print(f"✅ 语义匹配: {len(entity_matches)} 个实体有匹配")
    print(f"✅ Magic Links: {len(forward_links)} 个正向链接")
    print(f"\n💡 结论: NER系统功能正常！")
    print(f"⚠️  但在完整运行中可能被异常捕获或初始化失败")
    print("="*70)

if __name__ == "__main__":
    main()
