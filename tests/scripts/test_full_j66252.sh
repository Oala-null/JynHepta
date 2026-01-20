#!/bin/bash
# J66252 完整数据集测试 (152条文书 + 117个消费项目)

cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1

echo "============================================================"
echo "JynHepta v1.4 完整数据集分析 - J66252"
echo "============================================================"
echo ""
echo "数据规模:"
echo "  - 文书数量: 152条"
echo "  - 消费项目: 117个"
echo "  - 预计耗时: 10-15分钟（NER提取较慢）"
echo ""
echo "v1.4 优化:"
echo "  - 粗筛范围: 30候选"
echo "  - Rerank阈值: -1.5"
echo "  - 规则兜底: 13个核心关键词"
echo "  - 类别白名单: 病理/冰冻/切片"
echo ""
echo "============================================================"
echo ""

# 运行完整分析
echo "[1/3] 开始完整分析..."
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output

# 检查输出
if [ $? -eq 0 ]; then
    echo ""
    echo "============================================================"
    echo "[2/3] 分析完成！查找输出文件..."
    echo "============================================================"

    # 查找最新的JSON文件
    latest_json=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json 2>/dev/null | head -1)

    if [ -n "$latest_json" ]; then
        echo ""
        echo "✅ 输出文件: $latest_json"
        echo ""

        # 提取关键统计信息
        echo "============================================================"
        echo "[3/3] 输出统计信息"
        echo "============================================================"

        python3 << EOF
import json
import sys

try:
    with open('$latest_json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    print("\n📊 数据统计:")
    print("="*60)

    # 文书统计
    notes = data.get('clinical_notes', {}).get('all_notes', [])
    print(f"文书数量: {len(notes)}")

    # 事件地图统计
    event_map = data.get('event_map', {})
    print(f"事件地图项目: {len(event_map)}")

    # Magic Links统计
    magic_links = data.get('magic_links', {})
    forward_links = magic_links.get('forward_links', {})
    backward_links = magic_links.get('backward_links', {})

    # 统计正向链接中的总实体数和链接数
    total_entities = 0
    total_links = 0
    for note_id, entities in forward_links.items():
        for entity_text, indices in entities.items():
            total_entities += 1
            total_links += len(indices)

    print(f"\nMagic Links:")
    print(f"  正向链接:")
    print(f"    - 文书数: {len(forward_links)}")
    print(f"    - 实体数: {total_entities}")
    print(f"    - 链接数: {total_links}")
    print(f"  反向链接:")
    print(f"    - 消费项目数: {len(backward_links)}")

    # 消费时间树统计
    timeline = data.get('consumption_timeline', {})
    total_consumption = sum(len(items) for items in timeline.values())
    print(f"\n消费时间树:")
    print(f"  时间节点: {len(timeline)}")
    print(f"  总消费项: {total_consumption}")

    # 展示前5个有Magic Links的实体
    print(f"\n🔗 Magic Links示例 (前5个实体):")
    print("="*60)
    count = 0
    for note_id, entities in forward_links.items():
        for entity_text, indices in entities.items():
            if count >= 5:
                break
            print(f"\n实体: '{entity_text}'")
            print(f"  → 链接到 {len(indices)} 个消费项目")
            count += 1
        if count >= 5:
            break

    print("\n" + "="*60)
    print("✅ 统计完成")

except Exception as e:
    print(f"❌ 读取JSON文件失败: {e}")
    sys.exit(1)
EOF

        if [ $? -eq 0 ]; then
            echo ""
            echo "============================================================"
            echo "✅ 全量分析成功完成！"
            echo "============================================================"
            echo ""
            echo "输出文件: $latest_json"
            echo ""
            echo "查看方式:"
            echo "  1. JSON查看: cat $latest_json | jq '.magic_links'"
            echo "  2. 前端可视化: file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html"
            echo ""
        else
            echo ""
            echo "⚠️  统计信息提取失败，但JSON文件已生成"
        fi
    else
        echo ""
        echo "❌ 未找到输出文件"
        echo "检查目录: /home/oala/ProjectShi_RAG/output/"
    fi
else
    echo ""
    echo "============================================================"
    echo "❌ 分析失败"
    echo "============================================================"
    echo ""
    echo "请检查:"
    echo "  1. MedGemma服务是否运行: curl http://192.168.31.196:11434/api/tags"
    echo "  2. 数据库是否存在: ls db_normalized/J66252/"
    echo "  3. 虚拟环境是否激活"
    exit 1
fi
