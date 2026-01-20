#!/usr/bin/env python3
"""
分析语义匹配的实际得分分布
目的：确定合理的阈值
"""

import sys
import os
import pandas as pd
import numpy as np

sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

# 必须先切换工作目录，再导入模块
os.chdir("/home/oala/Medgemma_Again/nightingale/shi")

from data_service.normalized_csv_database import NormalizedCSVDatabaseConnection
from medical_ner_engine import MedicalNEREngine
from medical_semantic_matcher import MedicalSemanticMatcher

print("=" * 70)
print("语义匹配得分分析 - 确定合理阈值")
print("=" * 70)

# 1. 加载患者数据
db_path = "/home/oala/Medgemma_Again/nightingale/shi/db_normalized"
patient_id = "J66252"

db = NormalizedCSVDatabaseConnection(db_path)
patient_data = db.load_patient_bundle(patient_id)

print(f"\n✅ 患者数据加载成功")
print(f"   文书数: {len(patient_data.get('case_notes', []))}")
print(f"   费用数: {len(patient_data.get('fees', []))}")

# 2. 初始化NER和语义匹配引擎
ner_engine = MedicalNEREngine()
semantic_matcher = MedicalSemanticMatcher()

# 3. 提取实体
notes_df = pd.DataFrame(patient_data.get("case_notes", []))
entities = ner_engine.extract_entities(notes_df)
print(f"\n✅ 提取实体: {len(entities)} 个")

# 4. 加载消费数据
fees_raw = patient_data.get("fees", [])
consumption_df = pd.DataFrame(fees_raw)
print(f"✅ 加载消费数据: {len(consumption_df)} 条")

# 5. 执行语义匹配
print("\n🔍 执行语义匹配...")
entity_matches = semantic_matcher.match_all_entities(
    entities,
    consumption_df,
    top_k=5
)

# 6. 分析得分分布
print("\n" + "=" * 70)
print("得分分布分析")
print("=" * 70)

all_scores = []
index_0_scores = []
non_index_0_scores = []

for entity_text, matches in entity_matches.items():
    for match in matches:
        score = match['match_score']
        fee_index = match['fee_index']

        all_scores.append(score)

        if fee_index == 0:
            index_0_scores.append(score)
        else:
            non_index_0_scores.append(score)

print(f"\n总匹配数: {len(all_scores)}")
print(f"index 0 匹配数: {len(index_0_scores)}")
print(f"非index 0 匹配数: {len(non_index_0_scores)}")

print("\n所有匹配的得分统计:")
print(f"  最小值: {np.min(all_scores):.3f}")
print(f"  25分位: {np.percentile(all_scores, 25):.3f}")
print(f"  中位数: {np.median(all_scores):.3f}")
print(f"  75分位: {np.percentile(all_scores, 75):.3f}")
print(f"  最大值: {np.max(all_scores):.3f}")
print(f"  平均值: {np.mean(all_scores):.3f}")

print("\nindex 0 (住院诊疗费) 的得分统计:")
if index_0_scores:
    print(f"  最小值: {np.min(index_0_scores):.3f}")
    print(f"  中位数: {np.median(index_0_scores):.3f}")
    print(f"  最大值: {np.max(index_0_scores):.3f}")
    print(f"  平均值: {np.mean(index_0_scores):.3f}")

print("\n非index 0 的得分统计:")
if non_index_0_scores:
    print(f"  最小值: {np.min(non_index_0_scores):.3f}")
    print(f"  25分位: {np.percentile(non_index_0_scores, 25):.3f}")
    print(f"  中位数: {np.median(non_index_0_scores):.3f}")
    print(f"  75分位: {np.percentile(non_index_0_scores, 75):.3f}")
    print(f"  最大值: {np.max(non_index_0_scores):.3f}")
    print(f"  平均值: {np.mean(non_index_0_scores):.3f}")

# 7. 分析不同阈值的效果
print("\n" + "=" * 70)
print("不同阈值的过滤效果（排除index 0后）")
print("=" * 70)

thresholds = [0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70]

for threshold in thresholds:
    count_above = sum(1 for score in non_index_0_scores if score >= threshold)
    percentage = (count_above / len(non_index_0_scores) * 100) if non_index_0_scores else 0
    print(f"  阈值 {threshold:.2f}: {count_above} 个匹配 ({percentage:.1f}%)")

# 8. 找到最佳匹配的实例
print("\n" + "=" * 70)
print("示例：前10个实体的最佳匹配（排除index 0）")
print("=" * 70)

sample_count = 0
for entity_text, matches in entity_matches.items():
    if sample_count >= 10:
        break

    # 过滤掉index 0
    valid_matches = [m for m in matches if m['fee_index'] != 0]

    if valid_matches:
        best_match = max(valid_matches, key=lambda x: x['match_score'])
        print(f"\n实体: '{entity_text}'")
        print(f"  → 最佳匹配 (排除index 0):")
        print(f"     fee_index: {best_match['fee_index']}")
        print(f"     项目: {best_match['consumption_item']}")
        print(f"     得分: {best_match['match_score']:.3f}")
        sample_count += 1

# 9. 阈值推荐
print("\n" + "=" * 70)
print("阈值推荐")
print("=" * 70)

if non_index_0_scores:
    median_score = np.median(non_index_0_scores)
    percentile_60 = np.percentile(non_index_0_scores, 60)
    percentile_70 = np.percentile(non_index_0_scores, 70)

    print(f"\n基于数据分析的推荐阈值:")
    print(f"  - 保守策略（高精度）: {percentile_70:.2f} (保留前30%最佳匹配)")
    print(f"  - 平衡策略（精度/召回平衡）: {percentile_60:.2f} (保留前40%最佳匹配)")
    print(f"  - 激进策略（高召回）: {median_score:.2f} (保留前50%最佳匹配)")

    # 计算0.60阈值会保留多少匹配
    count_above_60 = sum(1 for score in non_index_0_scores if score >= 0.60)
    percentage_60 = (count_above_60 / len(non_index_0_scores) * 100)

    print(f"\n当前阈值0.60分析:")
    print(f"  保留匹配数: {count_above_60} / {len(non_index_0_scores)} ({percentage_60:.1f}%)")

    if percentage_60 < 10:
        print(f"  ⚠️  警告：阈值0.60过于严格，只保留{percentage_60:.1f}%的匹配！")
        print(f"  建议：降低到 {percentile_60:.2f} 或 {median_score:.2f}")
    elif percentage_60 < 30:
        print(f"  ⚠️  注意：阈值0.60较为严格，保留{percentage_60:.1f}%的匹配")
        print(f"  考虑：可能需要根据效果调整")
    else:
        print(f"  ✅ 阈值0.60合理，保留{percentage_60:.1f}%的匹配")

print("\n" + "=" * 70)
