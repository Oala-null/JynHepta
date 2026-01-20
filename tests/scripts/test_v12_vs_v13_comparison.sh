#!/usr/bin/bash
# v1.2 vs v1.3 对比测试
# 验证 Cross-Encoder Reranker 对"语义漂移"的改善效果

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

echo "============================================================"
echo "v1.2 (Bi-Encoder Only) vs v1.3 (+ Cross-Encoder Reranker)"
echo "============================================================"

echo -e "\n测试目标: 验证 Reranker 是否能够解决语义漂移问题"
echo "  • 问题示例: '复诊挂号' 错误匹配到 '肌电图监测'"
echo "  • 预期结果: v1.3 应过滤此类跨语义域的错误匹配"

python3 << 'EOF'
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")

import pandas as pd
from sentence_transformers import SentenceTransformer
from utils.medgemma_client import MedGemmaClient

sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")
from medical_ner_engine import MedicalNEREngine
from medical_semantic_matcher import MedicalSemanticMatcher

print("\n初始化引擎...")
llm = MedGemmaClient()
embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')
ner_engine = MedicalNEREngine(llm, embedder)

# 加载数据
notes_df = pd.read_csv(
    '/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J66252/case_notes.csv'
).head(10)  # 使用前10条文书

consumption_df = pd.read_csv(
    '/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J66252/consumption_events_integrated.csv'
)

print(f"数据加载: {len(notes_df)}条文书, {len(consumption_df)}个消费项目")

print("\n提取医学实体...")
entities = ner_engine.extract_entities(notes_df)
print(f"提取到 {len(entities)} 个唯一实体")

# ========== v1.2 测试 (不启用Reranker) ==========
print(f"\n{'='*80}")
print("【v1.2】Bi-Encoder Only 测试")
print(f"{'='*80}\n")

matcher_v12 = MedicalSemanticMatcher(embedder, use_reranker=False)
matches_v12 = matcher_v12.match_all_entities(entities, consumption_df, top_k=3)

summary_v12 = matcher_v12.get_matching_summary(matches_v12)

print(f"匹配成功的实体: {summary_v12['total_entities_matched']}")
print(f"总匹配对数: {summary_v12['total_match_pairs']}")
print(f"平均每实体匹配数: {summary_v12['avg_matches_per_entity']:.1f}")
print(f"平均分数: {summary_v12['score_stats']['mean']:.3f}")

# ========== v1.3 测试 (启用Reranker) ==========
print(f"\n{'='*80}")
print("【v1.3】Bi-Encoder + Cross-Encoder Reranker 测试")
print(f"{'='*80}\n")

matcher_v13 = MedicalSemanticMatcher(embedder, use_reranker=True)
matches_v13 = matcher_v13.match_all_entities(entities, consumption_df, top_k=3)

summary_v13 = matcher_v13.get_matching_summary(matches_v13)

print(f"匹配成功的实体: {summary_v13['total_entities_matched']}")
print(f"总匹配对数: {summary_v13['total_match_pairs']}")
print(f"平均每实体匹配数: {summary_v13['avg_matches_per_entity']:.1f}")
print(f"平均分数: {summary_v13['score_stats']['mean']:.3f}")

# ========== 对比分析 ==========
print(f"\n{'='*80}")
print("【对比分析】v1.2 vs v1.3")
print(f"{'='*80}\n")

# 统计差异
diff_entities = summary_v12['total_entities_matched'] - summary_v13['total_entities_matched']
diff_pairs = summary_v12['total_match_pairs'] - summary_v13['total_match_pairs']

print("数量对比:")
print(f"  匹配实体数变化: {diff_entities:+d} ({summary_v12['total_entities_matched']} → {summary_v13['total_entities_matched']})")
print(f"  匹配对数变化: {diff_pairs:+d} ({summary_v12['total_match_pairs']} → {summary_v13['total_match_pairs']})")

if diff_pairs > 0:
    reduction_rate = (diff_pairs / summary_v12['total_match_pairs']) * 100
    print(f"  减少率: {reduction_rate:.1f}% (说明Reranker过滤了低质量匹配)")
else:
    print(f"  增加率: {abs(diff_pairs / summary_v13['total_match_pairs']) * 100:.1f}%")

print("\n质量对比:")
print(f"  v1.2 平均分: {summary_v12['score_stats']['mean']:.3f}")
print(f"  v1.3 平均分: {summary_v13['score_stats']['mean']:.3f}")

if summary_v13['score_stats']['mean'] > summary_v12['score_stats']['mean']:
    print(f"  ✅ v1.3 平均分更高 (+{summary_v13['score_stats']['mean'] - summary_v12['score_stats']['mean']:.3f})")
else:
    print(f"  ⚠️  v1.3 平均分略低 ({summary_v13['score_stats']['mean'] - summary_v12['score_stats']['mean']:.3f})")

# 查找被v1.3过滤的匹配（可能是语义漂移）
print(f"\n被v1.3过滤的匹配示例 (可能是语义漂移):")
filtered_count = 0
for entity, matches_v12_list in matches_v12.items():
    matches_v13_list = matches_v13.get(entity, [])

    # 找到在v1.2中存在但在v1.3中被过滤的匹配
    v12_items = {m['consumption_item'] for m in matches_v12_list}
    v13_items = {m['consumption_item'] for m in matches_v13_list}

    filtered_items = v12_items - v13_items

    if filtered_items and filtered_count < 5:  # 只显示前5个
        for item in list(filtered_items)[:2]:  # 每个实体最多显示2个
            # 找到被过滤的匹配的原始分数
            for m in matches_v12_list:
                if m['consumption_item'] == item:
                    print(f"  • '{entity}' → '{item}'")
                    print(f"    v1.2分数: {m['match_score']:.3f}")
                    print(f"    v1.3: 被过滤 (可能语义不符)")
                    filtered_count += 1
                    break

if filtered_count == 0:
    print("  (无，v1.2和v1.3匹配结果一致)")

# v1.3新增的高质量匹配
print(f"\nv1.3新增的高质量匹配示例:")
added_count = 0
for entity, matches_v13_list in matches_v13.items():
    matches_v12_list = matches_v12.get(entity, [])

    v12_items = {m['consumption_item'] for m in matches_v12_list}
    v13_items = {m['consumption_item'] for m in matches_v13_list}

    added_items = v13_items - v12_items

    if added_items and added_count < 5:
        for item in list(added_items)[:2]:
            for m in matches_v13_list:
                if m['consumption_item'] == item:
                    print(f"  • '{entity}' → '{item}'")
                    print(f"    v1.3综合分数: {m['match_score']:.3f}")
                    if 'reranker_score' in m:
                        print(f"    Reranker分数: {m['reranker_score']:.3f}")
                    added_count += 1
                    break

if added_count == 0:
    print("  (无，v1.3未新增匹配)")

print(f"\n{'='*80}")
print("总结")
print(f"{'='*80}\n")

if diff_pairs > 0:
    print(f"✅ v1.3 Reranker 成功过滤了 {diff_pairs} 个低质量/语义漂移匹配")
    print(f"   • 噪音减少: {reduction_rate:.1f}%")
    print(f"   • 匹配精度提升")
else:
    print(f"⚠️  v1.3 匹配对数增加了 {abs(diff_pairs)} 个")
    print(f"   • 可能因为Reranker阈值过低，需要调整")

print("\n推荐:")
if diff_pairs > 0 and reduction_rate > 10:
    print("  • v1.3 效果显著，建议生产环境启用 Reranker")
elif diff_pairs > 0:
    print("  • v1.3 有一定改善，但效果不明显，可能需要调整阈值")
else:
    print("  • 需要检查 Reranker 阈值 (self.reranker_threshold)")
    print("  • 当前阈值可能过低，建议提高到 0.5-0.7")

EOF

echo -e "\n============================================================"
echo "测试完成"
echo "============================================================"
