#!/bin/bash
# 快速测试脚本 - J40485 NER引擎验证

set -e

echo "========================================="
echo "J40485 NER引擎快速测试"
echo "========================================="

# 进入工作目录
cd /home/oala/Medgemma_Again/nightingale/shi

# 激活虚拟环境
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

# 创建快速测试版本（只处理前5条文书）
cat > /tmp/test_ner_quick.py << 'PYEOF'
#!/usr/bin/env python3
import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")

import pandas as pd
from utils.medgemma_client import MedGemmaClient
from sentence_transformers import SentenceTransformer

# 导入NER引擎
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")
from medical_ner_engine import MedicalNEREngine

print("初始化NER引擎...")
llm = MedGemmaClient()
embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')
ner_engine = MedicalNEREngine(llm, embedder)

print("\n加载J40485文书数据（前5条）...")
notes_df = pd.read_csv(
    '/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J40485/case_notes.csv'
).head(5)

print(f"文书数量: {len(notes_df)}")
print(f"文书阶段: {notes_df['阶段'].unique()}")

print("\n开始提取医学实体...")
entities = ner_engine.extract_entities(notes_df)

print(f"\n{'='*60}")
print("实体提取结果")
print(f"{'='*60}\n")

summary = ner_engine.get_entity_summary(entities)

print(f"总实体数: {summary['total_entities']}")
print(f"\n各类型分布:")
for etype, count in summary['entity_types'].items():
    print(f"  • {etype}: {count}个")

print(f"\n高频实体 Top 10:")
for i, entity in enumerate(summary['top_entities'], 1):
    print(f"  {i}. {entity['text']} [{entity['type']}] (出现{entity['frequency']}次)")

if len(entities) > 0:
    print(f"\n前5个实体详情:")
    for i, entity in enumerate(entities[:5], 1):
        print(f"\n{i}. {entity['text']}")
        print(f"   类型: {entity['type']}")
        print(f"   频次: {entity['frequency']}")
        print(f"   来源: {', '.join(entity['source_stages'][:3])}")
else:
    print("\n⚠️ 未提取到任何实体")
PYEOF

# 运行快速测试
echo ""
python3 /tmp/test_ner_quick.py

echo ""
echo "========================================="
echo "测试完成"
echo "========================================="
