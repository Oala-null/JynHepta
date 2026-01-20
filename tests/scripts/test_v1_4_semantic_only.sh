#!/bin/bash
# v1.4 语义匹配测试 (不依赖MedGemma NER)

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1

echo "============================================================"
echo "v1.4 语义匹配功能测试 (跳过NER，直接测试匹配)"
echo "============================================================"

python3 << 'EOF'
import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

import pandas as pd
from sentence_transformers import SentenceTransformer
from medical_semantic_matcher import MedicalSemanticMatcher

print("\nv1.4 优化内容:")
print("  1. 粗筛范围扩大: recall_top_k 15→30")
print("  2. Rerank阈值降低: reranker_threshold 0.3→-1.5")
print("  3. 规则兜底: B超/CT/病理/穿刺等核心检查关键词强制匹配")
print("  4. 类别白名单: 解决数据分类错误问题")

print("\n初始化语义匹配引擎 v1.4...")
embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')
matcher = MedicalSemanticMatcher(embedder, use_reranker=True)

print("\n加载J66252消费数据...")
consumption_df = pd.read_csv('db_normalized/J66252/consumption_events_integrated.csv')
print(f"消费项目数量: {len(consumption_df)}")

# 预计算embeddings
matcher.precompute_consumption_embeddings(consumption_df)

# 定义测试实体（模拟NER提取的结果）
test_entities = [
    {'text': '术中快速冷冻切片病理检查', 'type': 'TEST'},
    {'text': 'B超检查', 'type': 'TEST'},
    {'text': '病理诊断', 'type': 'TEST'},
    {'text': '超声引导', 'type': 'PROCEDURE'},
    {'text': 'CT扫描', 'type': 'TEST'},
    {'text': '穿刺活检', 'type': 'PROCEDURE'},
]

print(f"\n测试实体: {len(test_entities)} 个")
for entity in test_entities:
    print(f"  • {entity['text']} ({entity['type']})")

# 为每个实体生成embedding
for entity in test_entities:
    entity['embedding'] = embedder.encode(entity['text'])

print("\n" + "="*80)
print("开始语义匹配测试")
print("="*80)

all_matches = {}
for entity in test_entities:
    matches = matcher.match_entity_to_consumption(entity, consumption_df, top_k=5)
    if matches:
        all_matches[entity['text']] = matches

print(f"\n匹配统计:")
print(f"  匹配成功: {len(all_matches)}/{len(test_entities)} 个实体")

total_rescued = 0
total_matches = 0
for entity_text, matches in all_matches.items():
    total_matches += len(matches)
    for match in matches:
        if 'rescued' in match.get('match_type', ''):
            total_rescued += 1

print(f"  总匹配对数: {total_matches}")
if total_rescued > 0:
    print(f"  🎯 规则兜底救回: {total_rescued} 个匹配")

print("\n" + "="*80)
print("详细匹配结果")
print("="*80)

for entity_text, matches in all_matches.items():
    print(f"\n实体: '{entity_text}' → {len(matches)} 个匹配")
    for i, match in enumerate(matches, 1):
        rescued = " 🔧" if 'rescued' in match.get('match_type', '') else ""
        print(f"  {i}) {match['consumption_item']}{rescued}")
        print(f"     分数: {match['match_score']:.3f} | 类型: {match['match_type']}")
        if 'reranker_score' in match:
            print(f"     Reranker: {match['reranker_score']:.3f} | Bi-Encoder: {match.get('bi_encoder_score', 0):.3f}")

print("\n" + "="*80)
print("关键验证")
print("="*80)

# 验证1: 病理检查
if '术中快速冷冻切片病理检查' in all_matches:
    matches = all_matches['术中快速冷冻切片病理检查']
    if matches and '冰冻切片' in matches[0]['consumption_item']:
        print("\n✅ 病理检查匹配: '冰冻切片检查与诊断'排名第一")
        print(f"   分数: {matches[0]['match_score']:.3f}")
    else:
        print("\n❌ 病理检查匹配失败")
else:
    print("\n❌ 病理检查未匹配到任何项目")

# 验证2: B超检查
if 'B超检查' in all_matches:
    matches = all_matches['B超检查']
    has_ultrasound = any('超声' in m['consumption_item'] or '彩超' in m['consumption_item']
                         for m in matches)
    if has_ultrasound:
        print("\n✅ B超检查匹配: 找到超声相关项目")
    else:
        print("\n❌ B超检查匹配: 未找到超声相关项目")
else:
    print("\n❌ B超检查未匹配到任何项目")

# 验证3: 规则兜底效果
if total_rescued > 0:
    print(f"\n✅ 规则兜底生效: 成功救回 {total_rescued} 个匹配")
else:
    print("\n⚠️  规则兜底未触发（可能所有匹配都已通过Reranker阈值）")

print("\n" + "="*80)
print("✅ v1.4 语义匹配测试完成")
print("="*80)
EOF

echo ""
echo "============================================================"
echo "测试完成！"
echo "如需测试完整流程（包含NER），请确保MedGemma服务正常运行"
echo "============================================================"
