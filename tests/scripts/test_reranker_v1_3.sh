#!/usr/bin/bash
# 测试 Cross-Encoder Reranker v1.3 优化效果

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

echo "============================================================"
echo "Cross-Encoder Reranker v1.3 测试"
echo "============================================================"

echo -e "\nv1.3 新功能:"
echo "  1. 两阶段匹配架构: 粗筛(Bi-Encoder) + 精判(Cross-Encoder)"
echo "  2. BAAI/bge-reranker-base 模型: 逻辑蕴含打分"
echo "  3. 解决语义漂移问题 (如'复诊挂号'错配'肌电图监测')"

echo -e "\n[1/3] 快速测试 (5条文书)..."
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

print("\n初始化语义匹配引擎 v1.3 (启用Reranker)...")
matcher_v13 = MedicalSemanticMatcher(embedder, use_reranker=True)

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

print("\n开始语义匹配 (v1.3 Reranker)...")
entity_matches = matcher_v13.match_all_entities(entities, consumption_df, top_k=5)

print(f"\n{'='*80}")
print("v1.3 匹配结果")
print(f"{'='*80}\n")

summary = matcher_v13.get_matching_summary(entity_matches)

print(f"匹配成功的实体: {summary['total_entities_matched']}")
print(f"总匹配对数: {summary['total_match_pairs']}")
print(f"平均每个实体匹配数: {summary['avg_matches_per_entity']:.1f}")

print(f"\n匹配类型分布:")
for match_type, count in summary['match_type_distribution'].items():
    print(f"  • {match_type}: {count}次")

print(f"\n匹配分数统计:")
print(f"  平均分: {summary['score_stats']['mean']:.3f}")
print(f"  中位数: {summary['score_stats']['median']:.3f}")
print(f"  最高分: {summary['score_stats']['max']:.3f}")
print(f"  最低分: {summary['score_stats']['min']:.3f}")

# 显示前5个匹配示例
print(f"\n匹配示例 (前5个):")
for i, (entity_text, matches) in enumerate(list(entity_matches.items())[:5], 1):
    print(f"\n{i}. 实体: '{entity_text}'")
    for j, match in enumerate(matches[:2], 1):
        print(f"   {j}) {match['consumption_item']}")
        print(f"      类型: {match['match_type']}")
        print(f"      综合分数: {match['match_score']:.3f}")
        if 'bi_encoder_score' in match:
            print(f"      Bi-Encoder: {match['bi_encoder_score']:.3f}")
        if 'reranker_score' in match:
            print(f"      Reranker: {match['reranker_score']:.3f}")

# 构建双向链接
forward_links, backward_links = matcher_v13.build_bidirectional_links(
    entity_matches, entities, consumption_df
)

print(f"\n{'='*80}")
print("双向链接统计")
print(f"{'='*80}\n")

print(f"正向链接: {len(forward_links)} 个实体")
print(f"反向链接: {len(backward_links)} 个消费项目")

print("\n✅ 测试完成")
EOF

echo -e "\n============================================================"
echo "提示: 若要对比v1.2和v1.3效果，请查看:"
echo "  - v1.3 (Reranker): 应该减少跨语义域的错误匹配"
echo "  - 示例: '复诊挂号'应该不再匹配到'肌电图监测'"
echo "============================================================"
