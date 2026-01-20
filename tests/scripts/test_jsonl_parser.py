#!/usr/bin/env python3
"""
测试 JSON Lines 解析器
验证重构后的NER引擎能否正确处理各种响应格式
"""

import sys
sys.path.insert(0, "/home/oala/Medgemma_Again/nightingale/shi")
sys.path.insert(0, "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta")

from medical_ner_engine import MedicalNEREngine
from utils.medgemma_client import MedGemmaClient
from sentence_transformers import SentenceTransformer

# 初始化引擎
print("初始化 NER 引擎...")
llm = MedGemmaClient()
embedder = SentenceTransformer('neuml/pubmedbert-base-embeddings')
ner_engine = MedicalNEREngine(llm, embedder)

# 测试文本
test_text = """
患者行甲状腺左侧叶结节细针穿刺术。术前完善相关检查，排除手术禁忌症。
术中行超声引导下穿刺，获取病理标本。术后患者一般情况好，无特殊不适。
"""

print(f"\n测试文本:\n{test_text}\n")
print("="*60)

# 测试 NER
print("\n🔬 调用 MedGemma 进行 NER (JSON Lines 格式)...\n")

try:
    entities = ner_engine._ner_with_medgemma(test_text)

    print(f"✅ 成功提取 {len(entities)} 个实体:\n")

    for i, entity in enumerate(entities, 1):
        print(f"{i}. {entity['text']:<30} [{entity['type']}]")

    if len(entities) == 0:
        print("❌ 未提取到任何实体！")
        print("\n🔍 调试信息:")
        print("这可能是因为:")
        print("1. MedGemma 仍然返回 JSON 数组格式而非 JSON Lines")
        print("2. 响应被截断")
        print("3. 实体文本未在原文中找到")

        # 手动测试一次原始响应
        print("\n尝试直接查询 MedGemma...")
        response = llm.query(
            f"""请从以下文本提取医学实体，每行一个JSON对象:
{test_text}

输出格式:
{{"text": "甲状腺左侧叶结节", "type": "DIAGNOSIS"}}
{{"text": "细针穿刺术", "type": "PROCEDURE"}}
""",
            temperature=0.1,
            max_tokens=2000
        )
        print(f"\nMedGemma 原始响应:\n{response}\n")

except Exception as e:
    print(f"❌ 错误: {e}")
    import traceback
    traceback.print_exc()
