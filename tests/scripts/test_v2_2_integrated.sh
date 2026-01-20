#!/bin/bash
# v2.2 主流程集成测试

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1

echo "============================================================"
echo "v2.2 主流程集成测试 - 消费套餐 + 情境召回"
echo "============================================================"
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
echo "检查 v2.2 新增字段..."
echo "============================================================"
echo ""

# 检查 consumption_bundles 字段
echo "1. 检查 consumption_bundles 字段:"
if python3 -c "
import json
with open('$LATEST_OUTPUT', 'r', encoding='utf-8') as f:
    data = json.load(f)
    if 'consumption_bundles' in data:
        bundles = data['consumption_bundles']
        summary = bundles.get('summary', {})
        print(f\"  ✅ consumption_bundles 字段存在\")
        print(f\"  • 总套餐数: {summary.get('total_bundles', 0)}\")
        print(f\"  • 总项目数: {summary.get('total_items', 0)}\")
        print(f\"  • 总金额: ¥{summary.get('total_amount', 0):.2f}\")
        print(f\"  • 智能排除: {summary.get('excluded_count', 0)} 项\")

        print(f\"\n  套餐详情:\")
        for bundle in bundles.get('bundles', []):
            print(f\"    • {bundle.get('bundle_name', '')}: {bundle.get('item_count', 0)} 项, ¥{bundle.get('total_amount', 0):.2f}\")
    else:
        print('  ❌ consumption_bundles 字段不存在')
        exit(1)
" 2>&1; then
    echo ""
else
    echo "  ❌ 检查失败"
    exit 1
fi

echo ""
echo "2. 检查项目版本:"
python3 -c "
import json
with open('$LATEST_OUTPUT', 'r', encoding='utf-8') as f:
    data = json.load(f)
    version = data.get('project_version', '')
    print(f\"  版本: {version}\")
    if 'v2.2' in version or 'Consumption Bundles' in version:
        print('  ✅ 版本号正确（v2.2）')
    else:
        print('  ⚠️  版本号未更新')
"

echo ""
echo "3. 检查 NER 元数据:"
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
    else:
        print('  ⚠️  NER 元数据不存在')
"

echo ""
echo "============================================================"
echo "✅ v2.2 主流程集成测试完成！"
echo "============================================================"
echo ""
echo "输出文件: $LATEST_OUTPUT"
echo ""
echo "查看完整输出:"
echo "  cat $LATEST_OUTPUT | python3 -m json.tool | less"
echo ""
echo "查看消费套餐:"
echo "  cat $LATEST_OUTPUT | python3 -c 'import json, sys; data=json.load(sys.stdin); print(json.dumps(data.get(\"consumption_bundles\", {}), indent=2, ensure_ascii=False))' | less"
echo ""
