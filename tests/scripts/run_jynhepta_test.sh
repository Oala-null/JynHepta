#!/bin/bash
# JynHepta 测试启动脚本
# 快速测试事件驱动分析系统

set -e

echo "======================================"
echo "  JynHepta 事件驱动分析系统测试"
echo "======================================"
echo ""

# 1. 环境检查
echo "🔍 检查运行环境..."

# 检查虚拟环境
if [ -z "$VIRTUAL_ENV" ]; then
    echo "⚠️  虚拟环境未激活"
    echo "   正在激活: /home/oala/Medgemma_Again/medgemma_linux_env"
    source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate || {
        echo "❌ 虚拟环境激活失败"
        echo "   请手动激活: source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate"
        exit 1
    }
else
    echo "✅ 虚拟环境: $VIRTUAL_ENV"
fi

# 检查MedGemma服务
echo ""
echo "🔍 检查MedGemma服务..."
if curl -s --connect-timeout 5 "http://192.168.31.196:11434/api/tags" >/dev/null; then
    echo "✅ MedGemma服务正常"
else
    echo "❌ MedGemma服务连接失败"
    echo "   请确保Ollama服务正在运行: http://192.168.31.196:11434"
    exit 1
fi

# 检查数据库
echo ""
echo "🔍 检查规范化数据库..."
DB_PATH="/home/oala/Medgemma_Again/nightingale/shi/db_normalized/K03341"
if [ -d "$DB_PATH" ]; then
    echo "✅ 数据库存在: $DB_PATH"
    FILE_COUNT=$(ls -1 "$DB_PATH" 2>/dev/null | wc -l)
    echo "   文件数量: $FILE_COUNT"
else
    echo "❌ 数据库不存在: $DB_PATH"
    echo "   请先运行数据规范化:"
    echo "   cd /home/oala/Medgemma_Again/nightingale/shi"
    echo "   python -m data_service.build_patient_bundle K03341 --db ./db --out ./db_normalized"
    exit 1
fi

# 检查指南和清单文件
echo ""
echo "🔍 检查必需文件..."
SHI_DIR="/home/oala/Medgemma_Again/nightingale/shi"

if [ -f "$SHI_DIR/甲状腺癌临床诊疗指南.txt" ]; then
    echo "✅ 指南文件存在"
else
    echo "⚠️  指南文件不存在: 甲状腺癌临床诊疗指南.txt"
    echo "   (不影响运行,但会使用默认文本)"
fi

if [ -f "$SHI_DIR/甲状腺术式费用清单_规范理由版.xlsx" ]; then
    echo "✅ 清单文件存在"
else
    echo "⚠️  清单文件不存在: 甲状腺术式费用清单_规范理由版.xlsx"
    echo "   (不影响运行,但会使用默认文本)"
fi

# 2. 运行JynHepta分析
echo ""
echo "======================================"
echo "  开始JynHepta分析"
echo "======================================"
echo ""

# 切换到原始项目目录 (v6.3依赖工作目录)
cd /home/oala/Medgemma_Again/nightingale/shi

PATIENT_ID="K03341"
OUTPUT_DIR="/home/oala/ProjectShi_RAG/output"
DB_DIR="/home/oala/Medgemma_Again/nightingale/shi/db_normalized"
JYNHEPTA_SCRIPT="/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py"

echo "患者ID: $PATIENT_ID"
echo "数据库目录: $DB_DIR"
echo "输出目录: $OUTPUT_DIR"
echo "工作目录: $(pwd)"
echo ""

# 确保输出目录存在
mkdir -p "$OUTPUT_DIR"

python3 "$JYNHEPTA_SCRIPT" "$PATIENT_ID" --db "$DB_DIR" --out "$OUTPUT_DIR"

# 3. 显示结果
echo ""
echo "======================================"
echo "  分析完成"
echo "======================================"
echo ""

# 查找最新的输出文件
OUTPUT_DIR="/home/oala/ProjectShi_RAG/output"
LATEST_JSON=$(ls -t "$OUTPUT_DIR"/JynHepta_Analysis_*.json 2>/dev/null | head -1)

if [ -n "$LATEST_JSON" ]; then
    echo "✅ 输出文件: $LATEST_JSON"
    echo ""

    # 显示JSON摘要
    echo "📊 输出摘要:"
    python3 << EOF
import json
try:
    with open("$LATEST_JSON", "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"   • 项目名称: {data.get('project_name', 'N/A')}")
    print(f"   • 项目版本: {data.get('project_version', 'N/A')}")
    print(f"   • 患者ID: {data.get('patient_id', 'N/A')}")
    print(f"   • 生成时间: {data.get('generated_at', 'N/A')}")

    clinical_notes = data.get('clinical_notes', {})
    print(f"   • 文书数量: {clinical_notes.get('total_count', 0)}")

    event_map = data.get('event_map', {})
    print(f"   • 事件数量: {len(event_map)}")

    # 统计四源数据
    events_with_guideline = sum(1 for e in event_map.values() if e.get('source_1_guideline'))
    events_with_fees = sum(1 for e in event_map.values() if e.get('source_3_actual_fees'))
    events_with_notes = sum(1 for e in event_map.values() if e.get('source_4_note_evidence'))

    print(f"   • 有指南要求的事件: {events_with_guideline}")
    print(f"   • 有实际费用的事件: {events_with_fees}")
    print(f"   • 有文书证据的事件: {events_with_notes}")

except Exception as e:
    print(f"   ❌ 读取JSON失败: {e}")
EOF

    echo ""
    echo "💡 提示:"
    echo "   • 使用浏览器打开 frontend/JynHepta_Viewer.html"
    echo "   • 加载此JSON文件查看完整的事件驱动分析"
else
    echo "⚠️  未找到输出文件"
fi

echo ""
echo "======================================"
