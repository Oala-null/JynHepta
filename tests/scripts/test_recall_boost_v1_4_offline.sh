#!/bin/bash
# 测试 v1.4 召回率提升优化效果 (离线模式)

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

# 设置离线模式，避免HuggingFace连接警告
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1

echo "============================================================"
echo "医学语义匹配引擎 v1.4 - 召回率提升测试 (离线模式)"
echo "============================================================"

echo -e "\nv1.4 优化内容:"
echo "  1. 粗筛范围扩大: recall_top_k 15→30"
echo "  2. Rerank阈值降低: reranker_threshold 0.3→-1.5"
echo "  3. 规则兜底: B超/CT/病理/穿刺等核心检查关键词强制匹配"

echo -e "\n[1/3] 快速测试 (前5条文书)..."
python3 << 'EOF'
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")

import pandas as pd
from sentence_transformers import SentenceTransformer
from utils.medgemma_client import MedGemmaClient

# 导入NER引擎和语义匹配器
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")
from medical_ner_engine import MedicalNEREngine
from medical_semantic_matcher import MedicalSemanticMatcher

print("初始化引擎...")
llm = MedGemmaClient()
embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')

print("\n初始化NER引擎...")
ner_engine = MedicalNEREngine(llm, embedder)

print("\n初始化语义匹配引擎 v1.4 (宽进严出 + 规则兜底)...")
matcher = MedicalSemanticMatcher(embedder, use_reranker=True)

print("\n加载J66252文书数据（前5条）...")
notes_df = pd.read_csv(
    '/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J66252/case_notes.csv'
).head(5)

print(f"文书数量: {len(notes_df)}")

print("\n提取医学实体...")
entities = ner_engine.extract_entities(notes_df)
print(f"提取到 {len(entities)} 个唯一实体")

# 加载消费项目
consumption_df = pd.read_csv(
    '/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J66252/consumption_events_integrated.csv'
)
print(f"消费项目数量: {len(consumption_df)}")

print("\n开始语义匹配 (v1.4 宽进严出)...")
entity_matches = matcher.match_all_entities(entities, consumption_df, top_k=5)

print(f"\n{'='*80}")
print("v1.4 匹配结果统计")
print(f"{'='*80}\n")

summary = matcher.get_matching_summary(entity_matches)

print(f"匹配成功的实体: {summary['total_entities_matched']}")
print(f"总匹配对数: {summary['total_match_pairs']}")
print(f"平均每个实体匹配数: {summary['avg_matches_per_entity']:.1f}")

print(f"\n匹配类型分布:")
rescued_count = 0
for match_type, count in summary['match_type_distribution'].items():
    marker = ""
    if 'rescued' in match_type:
        marker = " 🔧 (规则兜底)"
        rescued_count += count
    print(f"  • {match_type}: {count}次{marker}")

if rescued_count > 0:
    print(f"\n🎯 规则兜底成功救回: {rescued_count} 个匹配")

print(f"\n匹配分数统计:")
print(f"  平均分: {summary['score_stats']['mean']:.3f}")
print(f"  中位数: {summary['score_stats']['median']:.3f}")
print(f"  最高分: {summary['score_stats']['max']:.3f}")
print(f"  最低分: {summary['score_stats']['min']:.3f}")

# 重点检查B超和病理相关实体
print(f"\n{'='*80}")
print("关键实体匹配检查 (B超、病理、CT、穿刺)")
print(f"{'='*80}\n")

key_entities = []
for entity_text in entity_matches.keys():
    if any(keyword in entity_text for keyword in ['B超', '超声', '病理', 'CT', '穿刺', '冷冻', '切片']):
        key_entities.append(entity_text)

if key_entities:
    for entity_text in key_entities:
        matches = entity_matches[entity_text]
        print(f"\n实体: '{entity_text}' → {len(matches)} 个匹配")
        for i, match in enumerate(matches[:3], 1):
            rescued = " 🔧" if 'rescued' in match['match_type'] else ""
            print(f"  {i}) {match['consumption_item']}{rescued}")
            print(f"     类型: {match['match_type']}")
            print(f"     综合分数: {match['match_score']:.3f}")
            if 'bi_encoder_score' in match:
                print(f"     Bi-Encoder: {match['bi_encoder_score']:.3f}")
            if 'reranker_score' in match:
                print(f"     Reranker: {match['reranker_score']:.3f}")
else:
    print("⚠️  前5条文书中未提取到B超/病理/CT/穿刺相关实体")
    print("提示: 可以尝试增加文书数量或使用完整数据集")

# 构建双向链接
forward_links, backward_links = matcher.build_bidirectional_links(
    entity_matches, entities, consumption_df
)

print(f"\n{'='*80}")
print("双向链接统计")
print(f"{'='*80}\n")

print(f"正向链接: {len(forward_links)} 个实体")
print(f"反向链接: {len(backward_links)} 个消费项目")

print("\n✅ v1.4 测试完成")
EOF

echo -e "\n============================================================"
echo "下一步建议:"
echo "  1. 检查上面的匹配结果，确认关键实体已被正确匹配"
echo "  2. 如果规则兜底救回的匹配数>0，说明优化有效"
echo "  3. 可以运行完整数据集测试来验证整体召回率提升"
echo "============================================================"
