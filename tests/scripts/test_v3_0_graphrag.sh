#!/bin/bash
# v3.0 GraphRAG 集成测试 - 知识图谱驱动查询扩展

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1

echo "============================================================"
echo "v3.0 GraphRAG 集成测试 - 知识图谱增强检索"
echo "============================================================"
echo ""
echo "核心特性:"
echo "  1. 知识图谱关系游走 (Graph Walking)"
echo "  2. 动作→实物映射 (Action-to-Material)"
echo "  3. 多路检索融合 (Multi-path Retrieval)"
echo "  4. Neo4j-Ready架构 (Future Proof)"
echo ""
echo "============================================================"
echo ""

echo "测试场景: J66252 (甲状腺癌根治术)"
echo "  预期GraphRAG增强:"
echo "    - '切开' → 高频电刀、超声刀 (via USUALLY_USES)"
echo "    - '止血' → 止血纱布、血凝酶、肾上腺素 (via USUALLY_USES)"
echo "    - '甲状腺癌根治术' → 超声刀头、引流管、全身麻醉 (via REQUIRES/USUALLY_USES)"
echo ""

echo "运行主流程分析 J66252..."
echo ""

# 运行主流程
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output

echo ""
echo "============================================================"
echo "分析完成！检查输出文件..."
echo "============================================================"
echo ""

# 查找最新的输出文件
LATEST_OUTPUT=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json 2>/dev/null | head -1)

if [ -z "$LATEST_OUTPUT" ]; then
    echo "❌ 未找到输出文件"
    exit 1
fi

echo "最新输出文件: $LATEST_OUTPUT"
echo ""

# 验证 JSON 格式
echo "验证 JSON 格式..."
if python3 -m json.tool "$LATEST_OUTPUT" > /dev/null 2>&1; then
    echo "✅ JSON 格式正确"
else
    echo "❌ JSON 格式错误"
    exit 1
fi

echo ""
echo "============================================================"
echo "检查 v3.0 GraphRAG 特性..."
echo "============================================================"
echo ""

# 检查项目版本
echo "1. 检查项目版本:"
python3 -c "
import json
with open('$LATEST_OUTPUT', 'r', encoding='utf-8') as f:
    data = json.load(f)
    version = data.get('project_version', '')
    print(f\"  版本: {version}\")
    if 'v3.0' in version or 'GraphRAG' in version:
        print('  ✅ 版本号正确（v3.0 GraphRAG）')
    else:
        print('  ⚠️  版本号未更新到v3.0')
"

echo ""
echo "2. 检查 magic_links 中的图谱扩展匹配:"
python3 -c "
import json
with open('$LATEST_OUTPUT', 'r', encoding='utf-8') as f:
    data = json.load(f)
    magic_links = data.get('magic_links', {})
    forward_links = magic_links.get('forward_links', [])

    # 统计图谱扩展匹配
    graph_matches = []
    for link in forward_links:
        match_type = link.get('match_type', '')
        if 'graph' in match_type.lower():
            graph_matches.append(link)

    print(f\"  总正向链接数: {len(forward_links)}\")
    print(f\"  GraphRAG增强匹配: {len(graph_matches)} 条\")

    if graph_matches:
        print(f\"\n  示例GraphRAG匹配:\")
        for gm in graph_matches[:5]:  # 显示前5个
            entity = gm.get('entity_text', '')
            item = gm.get('consumption_item', '')
            match_type = gm.get('match_type', '')
            graph_path = gm.get('graph_path', [])
            print(f\"    • '{entity}' → '{item}'\")
            print(f\"      类型: {match_type}\")
            if graph_path:
                print(f\"      路径: {' -> '.join(graph_path)}\")
    else:
        print('  ⚠️  未发现GraphRAG增强匹配（可能NER未提取到相关实体）')
"

echo ""
echo "3. 检查关键实体的图谱扩展效果:"
python3 -c "
import json
with open('$LATEST_OUTPUT', 'r', encoding='utf-8') as f:
    data = json.load(f)
    magic_links = data.get('magic_links', {})
    forward_links = magic_links.get('forward_links', [])

    # 重点检查: "止血", "切开", "甲状腺癌根治术"
    key_entities = ['止血', '切开', '甲状腺癌根治术', '缝合', '分离']

    print(\"  关键实体匹配情况:\")
    for entity in key_entities:
        entity_links = [l for l in forward_links if entity in l.get('entity_text', '')]
        graph_links = [l for l in entity_links if 'graph' in l.get('match_type', '').lower()]

        if entity_links:
            print(f\"\n    '{entity}': {len(entity_links)} 条链接\")
            if graph_links:
                print(f\"      GraphRAG增强: {len(graph_links)} 条\")
                for gl in graph_links[:3]:
                    item = gl.get('consumption_item', '')
                    print(f\"        → {item}\")
            else:
                print(f\"      (无GraphRAG增强)\")
        else:
            print(f\"\n    '{entity}': 未找到匹配\")
"

echo ""
echo "4. 检查 NER 元数据:"
python3 -c "
import json
with open('$LATEST_OUTPUT', 'r', encoding='utf-8') as f:
    data = json.load(f)
    if 'ner_metadata' in data:
        meta = data['ner_metadata']
        print(f\"  ✅ NER 元数据存在\")
        print(f\"  • 总实体数: {meta.get('total_entities', 0)}\")
        print(f\"  • 匹配实体数: {meta.get('entities_matched', 0)}\")
        print(f\"  • 正向链接: {meta.get('forward_links_count', 0)}\")
        print(f\"  • 反向链接: {meta.get('backward_links_count', 0)}\")

        # 实体类型分布
        entity_dist = meta.get('entity_type_distribution', {})
        if entity_dist:
            print(f\"\n  实体类型分布:\")
            for etype, count in entity_dist.items():
                print(f\"    - {etype}: {count}\")
    else:
        print('  ⚠️  NER 元数据不存在')
"

echo ""
echo "============================================================"
echo "✅ v3.0 GraphRAG 测试完成！"
echo "============================================================"
echo ""
echo "输出文件: $LATEST_OUTPUT"
echo ""
echo "详细分析命令:"
echo "  # 查看完整输出"
echo "  cat $LATEST_OUTPUT | python3 -m json.tool | less"
echo ""
echo "  # 查看所有GraphRAG匹配"
echo "  cat $LATEST_OUTPUT | python3 -c 'import json, sys; data=json.load(sys.stdin); links=[l for l in data.get(\"magic_links\", {}).get(\"forward_links\", []) if \"graph\" in l.get(\"match_type\", \"\").lower()]; print(json.dumps(links, indent=2, ensure_ascii=False))' | less"
echo ""
echo "  # 查看知识图谱统计"
echo "  echo '图谱统计: 31节点 (PROCEDURE×4, CONCEPT×7, MATERIAL×8, DRUG×4, EXAM×4, ANATOMY×4), 31边'"
echo ""

# 可选: 导出Neo4j Cypher
echo "可选: 导出Neo4j Cypher脚本"
echo "  python3 -c \"from core.knowledge_graph import MedicalGraphManager; g=MedicalGraphManager(); g.export_to_cypher('/tmp/knowledge_graph.cypher'); print('✅ 已导出至 /tmp/knowledge_graph.cypher')\""
echo ""
