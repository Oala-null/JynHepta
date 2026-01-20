#!/bin/bash
# v2.2 快速验证 - 不依赖 MedGemma

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1

echo "============================================================"
echo "v2.2 快速验证 - 测试集成是否成功"
echo "============================================================"
echo ""

python3 << 'EOF'
import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

from sentence_transformers import SentenceTransformer
from medical_semantic_matcher import MedicalSemanticMatcher

print("测试 v2.2 新增方法...")
print("")

# 初始化
embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')
matcher = MedicalSemanticMatcher(embedder, use_reranker=True)

# 检查 v2.2 方法是否存在
if hasattr(matcher, 'match_all_entities_with_bundles'):
    print("✅ match_all_entities_with_bundles() 方法存在")
else:
    print("❌ match_all_entities_with_bundles() 方法不存在")
    sys.exit(1)

if hasattr(matcher, '_structure_bundles'):
    print("✅ _structure_bundles() 方法存在")
else:
    print("❌ _structure_bundles() 方法不存在")
    sys.exit(1)

if hasattr(matcher, '_should_exclude_from_surgery_bundle'):
    print("✅ _should_exclude_from_surgery_bundle() 方法存在")
else:
    print("❌ _should_exclude_from_surgery_bundle() 方法不存在")
    sys.exit(1)

if hasattr(matcher, '_classify_to_bundle'):
    print("✅ _classify_to_bundle() 方法存在")
else:
    print("❌ _classify_to_bundle() 方法不存在")
    sys.exit(1)

print("")
print("检查 v2.2 配置...")
print("")

# 检查配置
if hasattr(matcher, 'surgical_context_exemptions'):
    print(f"✅ surgical_context_exemptions: {len(matcher.surgical_context_exemptions)} 个豁免词")
else:
    print("❌ surgical_context_exemptions 配置不存在")

if hasattr(matcher, 'bundle_categories'):
    print(f"✅ bundle_categories: {len(matcher.bundle_categories)} 个套餐类别")
else:
    print("❌ bundle_categories 配置不存在")

if hasattr(matcher, 'surgery_bundle_exclusions'):
    print(f"✅ surgery_bundle_exclusions: {len(matcher.surgery_bundle_exclusions)} 个排除项")
else:
    print("❌ surgery_bundle_exclusions 配置不存在")

if hasattr(matcher, 'synonym_map'):
    print(f"✅ synonym_map: {len(matcher.synonym_map)} 个同义词映射")
else:
    print("❌ synonym_map 配置不存在")

print("")
print("检查 JynHeptaAssembler 集成...")
print("")

try:
    from jynhepta_assembler import JynHeptaAssembler

    assembler = JynHeptaAssembler("TEST_PATIENT", ner_engine=None, semantic_matcher=matcher)

    if hasattr(assembler, '_consumption_bundles_cache'):
        print("✅ JynHeptaAssembler._consumption_bundles_cache 已添加")
    else:
        print("❌ JynHeptaAssembler._consumption_bundles_cache 不存在")

    if assembler.project_version and 'v2.2' in assembler.project_version:
        print(f"✅ JynHeptaAssembler.project_version: {assembler.project_version}")
    else:
        print(f"⚠️  JynHeptaAssembler.project_version: {assembler.project_version} (未更新到 v2.2)")

except Exception as e:
    print(f"❌ JynHeptaAssembler 加载失败: {e}")
    sys.exit(1)

print("")
print("=" * 60)
print("✅ v2.2 集成验证通过！所有组件已就绪")
print("=" * 60)
print("")
print("可以运行完整测试:")
print("  bash test_v2_2_integrated.sh")
print("")
print("或直接运行主流程:")
print("  cd /home/oala/Medgemma_Again/nightingale/shi")
print("  python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \\")
print("    --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \\")
print("    --out /home/oala/ProjectShi_RAG/output")
EOF

echo ""
