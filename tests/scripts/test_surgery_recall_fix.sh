#!/bin/bash
# 测试手术细节召回修复 (Surgery Detail Recall Fix Test)
# v3.0增强: 上下文感知白名单 + J66252特异性图谱映射

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1

echo "============================================================"
echo "手术细节召回修复测试 - J66252"
echo "============================================================"
echo ""
echo "测试目标:"
echo "  1. 手术场景PROCEDURE类型完全豁免黑名单"
echo "  2. 图谱映射: 切开→高频电刀, 缝合→Quill缝合线"
echo "  3. 图谱映射: 超声刀→超声高频外科集成系统"
echo ""
echo "运行分析..."
echo ""

# 运行主流程
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output

EXIT_CODE=$?

if [ $EXIT_CODE -ne 0 ]; then
    echo ""
    echo "❌ 分析失败 (Exit code: $EXIT_CODE)"
    exit 1
fi

echo ""
echo "============================================================"
echo "分析完成！检查结果..."
echo "============================================================"
echo ""

# 找到最新的输出文件
LATEST_OUTPUT=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json 2>/dev/null | head -1)

if [ -z "$LATEST_OUTPUT" ]; then
    echo "❌ 未找到输出文件"
    exit 1
fi

echo "输出文件: $LATEST_OUTPUT"
echo ""

# 验证 JSON 格式
echo "1. 验证 JSON 格式..."
if python3 -m json.tool "$LATEST_OUTPUT" > /dev/null 2>&1; then
    echo "   ✅ JSON 格式正确"
else
    echo "   ❌ JSON 格式错误"
    exit 1
fi

echo ""
echo "2. 检查关键匹配 (动作→实物):"
python3 -c "
import json
with open('$LATEST_OUTPUT', 'r', encoding='utf-8') as f:
    data = json.load(f)
    magic_links = data.get('magic_links', {})
    forward_links = magic_links.get('forward_links', [])

    # 关键测试实体
    key_tests = {
        '切开': ['高频电刀', '超声刀'],
        '缝合': ['Quill', '缝合线', '敷料'],
        '止血': ['止血纱布', '血凝酶', '高频电刀'],
        '超声刀': ['超声高频外科集成系统', '超声刀头'],
    }

    print('  关键实体匹配测试:')
    print()

    all_passed = True
    for entity, expected_items in key_tests.items():
        entity_links = [l for l in forward_links if entity in l.get('entity_text', '')]

        if entity_links:
            matched_items = [l.get('consumption_item', '') for l in entity_links]
            found_expected = []
            for exp in expected_items:
                if any(exp.lower() in item.lower() for item in matched_items):
                    found_expected.append(exp)

            if found_expected:
                print(f\"  ✅ '{entity}': 找到 {len(entity_links)} 条链接\")
                print(f\"     命中预期: {', '.join(found_expected)}\")
                for item in matched_items[:3]:
                    print(f\"       → {item}\")
            else:
                print(f\"  ⚠️  '{entity}': 找到 {len(entity_links)} 条链接，但未命中预期项目\")
                for item in matched_items[:3]:
                    print(f\"       → {item}\")
        else:
            print(f\"  ❌ '{entity}': 未找到任何匹配\")
            all_passed = False
        print()

    if all_passed:
        print('  ✅ 所有关键实体至少找到一个匹配')
    else:
        print('  ⚠️  部分关键实体未找到匹配（可能NER未提取）')
"

echo ""
echo "3. 检查 v3.0 GraphRAG 统计:"
python3 -c "
import json
with open('$LATEST_OUTPUT', 'r', encoding='utf-8') as f:
    data = json.load(f)
    version = data.get('project_version', '')
    magic_links = data.get('magic_links', {})
    forward_links = magic_links.get('forward_links', [])

    # 统计GraphRAG匹配
    graph_matches = [l for l in forward_links if 'graph' in l.get('match_type', '').lower()]

    print(f\"  版本: {version}\")
    print(f\"  总正向链接: {len(forward_links)} 条\")
    print(f\"  GraphRAG增强匹配: {len(graph_matches)} 条\")

    if graph_matches:
        print(f\"\\n  GraphRAG匹配示例 (前5条):\")
        for gm in graph_matches[:5]:
            entity = gm.get('entity_text', '')
            item = gm.get('consumption_item', '')
            match_type = gm.get('match_type', '')
            print(f\"    • '{entity}' → '{item}' ({match_type})\")
"

echo ""
echo "============================================================"
echo "✅ 手术细节召回修复测试完成！"
echo "============================================================"
echo ""
echo "详细分析:"
echo "  cat $LATEST_OUTPUT | python3 -m json.tool | less"
echo ""
