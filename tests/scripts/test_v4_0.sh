#!/bin/bash
# JynHepta v4.0 测试脚本
# 日期: 2025-12-15

echo "=========================================="
echo "JynHepta v4.0 测试运行"
echo "=========================================="
echo ""

# 1. 切换工作目录
echo "📁 步骤1: 切换工作目录..."
cd /home/oala/Medgemma_Again/nightingale/shi || exit 1
echo "   当前目录: $(pwd)"
echo ""

# 2. 激活虚拟环境
echo "🐍 步骤2: 激活虚拟环境..."
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
echo "   Python: $(which python3)"
echo "   版本: $(python3 --version)"
echo ""

# 3. 设置离线模式
echo "🔌 步骤3: 设置离线模式..."
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1
echo "   ✓ TRANSFORMERS_OFFLINE=1"
echo "   ✓ HF_DATASETS_OFFLINE=1"
echo "   ✓ HF_HUB_OFFLINE=1"
echo ""

# 4. 检查数据库
echo "💾 步骤4: 检查数据库..."
DB_PATH="/home/oala/Medgemma_Again/nightingale/shi/db_normalized/J66252"
if [ -d "$DB_PATH" ]; then
    echo "   ✓ 数据库存在: $DB_PATH"
    echo "   文件数: $(ls -1 $DB_PATH | wc -l)"
else
    echo "   ❌ 数据库不存在: $DB_PATH"
    exit 1
fi
echo ""

# 5. 检查gnosis模块
echo "🧠 步骤5: 检查gnosis模块..."
if [ -f "/home/oala/ProjectShi_RAG/JynHepta/gnosis/__init__.py" ]; then
    echo "   ✓ gnosis模块存在"
else
    echo "   ❌ gnosis模块不存在"
    exit 1
fi
echo ""

# 6. 运行主程序
echo "🚀 步骤6: 运行 JynHepta v4.0..."
echo "   患者: J66252"
echo "   输出目录: /home/oala/ProjectShi_RAG/output"
echo ""

python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output

EXIT_CODE=$?
echo ""

# 7. 检查结果
if [ $EXIT_CODE -eq 0 ]; then
    echo "=========================================="
    echo "✅ JynHepta v4.0 运行成功！"
    echo "=========================================="
    echo ""

    # 查找最新生成的文件
    LATEST_FILE=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json 2>/dev/null | head -1)

    if [ -n "$LATEST_FILE" ]; then
        echo "📄 最新输出文件:"
        echo "   $LATEST_FILE"
        echo ""

        # 显示文件大小
        FILE_SIZE=$(du -h "$LATEST_FILE" | cut -f1)
        echo "   文件大小: $FILE_SIZE"
        echo ""

        # 检查v4.0关键字段
        echo "🔍 步骤7: 验证v4.0关键字段..."

        # 检查consumption_bundles
        if python3 -c "import json; d=json.load(open('$LATEST_FILE')); exit(0 if 'consumption_bundles' in d else 1)" 2>/dev/null; then
            BUNDLE_COUNT=$(python3 -c "import json; d=json.load(open('$LATEST_FILE')); print(len(d.get('consumption_bundles', {})))")
            echo "   ✓ consumption_bundles: $BUNDLE_COUNT 个套餐"
        else
            echo "   ⚠️  consumption_bundles: 字段不存在"
        fi

        # 检查frontend_search_index
        if python3 -c "import json; d=json.load(open('$LATEST_FILE')); exit(0 if 'meta' in d and 'frontend_search_index' in d.get('meta', {}) else 1)" 2>/dev/null; then
            INDEX_COUNT=$(python3 -c "import json; d=json.load(open('$LATEST_FILE')); print(len(d.get('meta', {}).get('frontend_search_index', {})))")
            echo "   ✓ frontend_search_index: $INDEX_COUNT 个关键词"
        else
            echo "   ⚠️  frontend_search_index: 字段不存在"
        fi

        # 检查context_bundles
        if python3 -c "import json; d=json.load(open('$LATEST_FILE')); exit(0 if 'context_bundles' in d else 1)" 2>/dev/null; then
            CONTEXT_COUNT=$(python3 -c "import json; d=json.load(open('$LATEST_FILE')); print(len(d.get('context_bundles', [])))")
            echo "   ✓ context_bundles: $CONTEXT_COUNT 个上下文块"
        else
            echo "   ⚠️  context_bundles: 字段不存在"
        fi

        # 检查clinical_notes
        if python3 -c "import json; d=json.load(open('$LATEST_FILE')); exit(0 if 'clinical_notes' in d else 1)" 2>/dev/null; then
            NOTES_COUNT=$(python3 -c "import json; d=json.load(open('$LATEST_FILE')); print(len(d.get('clinical_notes', {}).get('all_notes', [])))")
            echo "   ✓ clinical_notes: $NOTES_COUNT 个文书卡片"
        else
            echo "   ⚠️  clinical_notes: 字段不存在"
        fi

        echo ""
        echo "=========================================="
        echo "🎉 测试完成！"
        echo "=========================================="
        echo ""
        echo "下一步:"
        echo "  1. 查看完整JSON: cat $LATEST_FILE | jq ."
        echo "  2. 打开前端查看: file://$LATEST_FILE"
        echo ""
    else
        echo "⚠️  未找到输出文件"
    fi
else
    echo "=========================================="
    echo "❌ JynHepta v4.0 运行失败！"
    echo "=========================================="
    echo ""
    echo "错误代码: $EXIT_CODE"
    echo ""
    echo "请检查上方的错误信息"
fi
