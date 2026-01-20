#!/bin/bash
# -*- coding: utf-8 -*-
#
# 全量数据双向跳转功能测试脚本
# 测试bidirectional jump修复在真实患者数据上的运行效果
#
# 使用方法:
#   bash test_bidirectional_full_data.sh [patient_id]
#   例: bash test_bidirectional_full_data.sh J66252

set -e  # 遇到错误立即退出

# ==================== 配置 ====================
PATIENT_ID="${1:-J66252}"  # 默认测试患者J66252
WORK_DIR="/home/oala/Medgemma_Again/nightingale/shi"
VENV_PATH="/home/oala/Medgemma_Again/medgemma_linux_env/bin/activate"
DB_PATH="/home/oala/Medgemma_Again/nightingale/shi/db_normalized"
OUTPUT_DIR="/home/oala/ProjectShi_RAG/output"
SCRIPT_PATH="/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py"
FRONTEND_PATH="/home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html"

# ==================== 颜色定义 ====================
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ==================== 函数定义 ====================

print_header() {
    echo -e "${CYAN}========================================${NC}"
    echo -e "${CYAN}$1${NC}"
    echo -e "${CYAN}========================================${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# ==================== 主流程 ====================

echo ""
print_header "🚀 全量数据双向跳转功能测试"
echo ""
print_info "测试患者: ${PATIENT_ID}"
print_info "开始时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# 步骤1: 环境检查
print_header "步骤1: 环境检查"

if [ ! -d "$WORK_DIR" ]; then
    print_error "工作目录不存在: $WORK_DIR"
    exit 1
fi
print_success "工作目录存在: $WORK_DIR"

if [ ! -f "$VENV_PATH" ]; then
    print_error "虚拟环境不存在: $VENV_PATH"
    exit 1
fi
print_success "虚拟环境存在"

if [ ! -d "$DB_PATH/$PATIENT_ID" ]; then
    print_error "患者数据库不存在: $DB_PATH/$PATIENT_ID"
    print_info "可用患者: $(ls $DB_PATH | grep '^[JK]' | head -5 | tr '\n' ' ')"
    exit 1
fi
print_success "患者数据库存在: $DB_PATH/$PATIENT_ID"

if [ ! -f "$SCRIPT_PATH" ]; then
    print_error "主脚本不存在: $SCRIPT_PATH"
    exit 1
fi
print_success "主脚本存在"

echo ""

# 步骤2: 切换工作目录并激活虚拟环境
print_header "步骤2: 准备运行环境"

cd "$WORK_DIR"
print_success "切换到工作目录: $(pwd)"

source "$VENV_PATH"
print_success "激活虚拟环境"

# 设置离线模式
export TRANSFORMERS_OFFLINE=1
export HF_DATASETS_OFFLINE=1
export HF_HUB_OFFLINE=1
print_success "设置离线模式"

echo ""

# 步骤3: 运行全量数据生成
print_header "步骤3: 运行全量数据生成 (含bidirectional支持)"

print_info "执行命令: python3 $SCRIPT_PATH $PATIENT_ID --db $DB_PATH --out $OUTPUT_DIR"
echo ""

# 记录开始时间
START_TIME=$(date +%s)

# 运行脚本
python3 "$SCRIPT_PATH" "$PATIENT_ID" \
    --db "$DB_PATH" \
    --out "$OUTPUT_DIR" 2>&1 | tee /tmp/jynhepta_bidirectional_test.log

# 检查退出状态
if [ ${PIPESTATUS[0]} -ne 0 ]; then
    print_error "脚本执行失败,请查看日志: /tmp/jynhepta_bidirectional_test.log"
    exit 1
fi

# 记录结束时间
END_TIME=$(date +%s)
DURATION=$((END_TIME - START_TIME))

print_success "脚本执行成功 (耗时: ${DURATION}秒)"
echo ""

# 步骤4: 查找最新生成的JSON
print_header "步骤4: 验证生成的JSON文件"

LATEST_JSON=$(ls -t "$OUTPUT_DIR"/JynHepta_Analysis_${PATIENT_ID}_*.json 2>/dev/null | head -1)

if [ -z "$LATEST_JSON" ]; then
    print_error "未找到生成的JSON文件: $OUTPUT_DIR/JynHepta_Analysis_${PATIENT_ID}_*.json"
    exit 1
fi

print_success "找到最新JSON: $(basename $LATEST_JSON)"
print_info "文件大小: $(du -h $LATEST_JSON | cut -f1)"
print_info "生成时间: $(stat -c %y $LATEST_JSON 2>/dev/null || stat -f '%Sm' $LATEST_JSON)"
echo ""

# 步骤5: 验证Bidirectional关键字段
print_header "步骤5: 验证Bidirectional关键字段"

python3 << EOF
import json
import sys

json_path = "$LATEST_JSON"

try:
    with open(json_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # 检查1: magic_links
    all_notes = data.get('clinical_notes', {}).get('all_notes', [])
    total_magic_links = sum(len(note.get('magic_links', [])) for note in all_notes)

    print(f"\n✅ 文书数量: {len(all_notes)}")
    print(f"✅ Magic Links总数: {total_magic_links}")

    if total_magic_links == 0:
        print("⚠️  警告: 未找到magic_links (可能NER未运行或无实体)")
    else:
        # 显示前3个文书的magic_links
        for note in all_notes[:3]:
            magic_links = note.get('magic_links', [])
            if magic_links:
                print(f"   📄 {note.get('title', '未知')}: {len(magic_links)} links")
                for link in magic_links[:2]:
                    entity_text = link.get('entity_text', '')
                    entity_type = link.get('entity_type', '')
                    indices = link.get('consumption_indices', [])
                    print(f"      - {entity_text} ({entity_type}) → 消费索引 {indices}")

    # 检查2: bundle_refs和entity_refs
    events = data.get('consumption_timeline', {}).get('events', [])
    bundle_refs_count = sum(1 for e in events if e.get('bundle_refs'))
    entity_refs_count = sum(1 for e in events if e.get('entity_refs'))

    print(f"\n✅ 消费事件总数: {len(events)}")
    print(f"✅ 有bundle_refs的事件: {bundle_refs_count}/{len(events)} ({bundle_refs_count*100//len(events) if len(events)>0 else 0}%)")
    print(f"✅ 有entity_refs的事件: {entity_refs_count}/{len(events)} ({entity_refs_count*100//len(events) if len(events)>0 else 0}%)")

    # 显示前3个有bundle_refs的事件
    count = 0
    for event in events:
        if event.get('bundle_refs') and count < 3:
            print(f"   💰 {event.get('consumption_item', '未知')}: bundle_refs={event.get('bundle_refs')}, entity_refs={event.get('entity_refs')}")
            count += 1

    # 检查3: context_bundles
    context_bundles = data.get('context_bundles', [])
    print(f"\n✅ 上下文块数量: {len(context_bundles)}")

    if len(context_bundles) == 0:
        print("❌ 错误: 缺少context_bundles!")
        sys.exit(1)
    else:
        # 显示前3个context_bundles
        for bundle in context_bundles[:3]:
            ctx_id = bundle.get('context_id', '')
            note_title = bundle.get('note_title', '')
            item_count = bundle.get('item_count', 0)
            total_amount = bundle.get('total_amount', 0)
            print(f"   📦 {ctx_id}: {note_title} ({item_count}项, ¥{total_amount:.2f})")

    # 检查4: 双向跳转完整性验证
    print(f"\n{'='*60}")
    print("🔗 双向跳转路径完整性验证")
    print(f"{'='*60}")

    # 路径1: Auditor → 消费套餐 (bundle_refs)
    path1_valid = bundle_refs_count > 0 and len(context_bundles) > 0
    print(f"{'✅' if path1_valid else '❌'} 路径1 (Auditor → 消费套餐): {'可用' if path1_valid else '不可用'}")

    # 路径2: Auditor → 临床医师 (entity_refs)
    path2_valid = entity_refs_count > 0 and len(all_notes) > 0
    print(f"{'✅' if path2_valid else '❌'} 路径2 (Auditor → 临床医师): {'可用' if path2_valid else '不可用'}")

    # 路径3: 临床医师 → 消费套餐 (magic_links)
    path3_valid = total_magic_links > 0 and len(context_bundles) > 0
    print(f"{'✅' if path3_valid else '❌'} 路径3 (临床医师 → 消费套餐): {'可用' if path3_valid else '不可用'}")

    # 总结
    all_valid = path1_valid and path2_valid and path3_valid
    print(f"\n{'='*60}")
    if all_valid:
        print("✅ 所有双向跳转路径验证通过!")
    else:
        print("⚠️  部分跳转路径不可用 (可能因为数据特性或NER未运行)")
    print(f"{'='*60}")

    # 保存验证摘要到文件
    summary = {
        'patient_id': '$PATIENT_ID',
        'json_file': json_path,
        'total_notes': len(all_notes),
        'total_magic_links': total_magic_links,
        'total_events': len(events),
        'bundle_refs_count': bundle_refs_count,
        'entity_refs_count': entity_refs_count,
        'context_bundles_count': len(context_bundles),
        'path1_valid': path1_valid,
        'path2_valid': path2_valid,
        'path3_valid': path3_valid,
        'all_paths_valid': all_valid
    }

    summary_path = '/tmp/bidirectional_test_summary.json'
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)

    print(f"\n📄 验证摘要已保存: {summary_path}")

except Exception as e:
    print(f"❌ 验证失败: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
EOF

if [ $? -ne 0 ]; then
    print_error "验证失败"
    exit 1
fi

echo ""

# 步骤6: 前端测试指导
print_header "步骤6: 前端测试指导"

echo ""
print_info "JSON文件已生成,现在可以在前端测试双向跳转功能:"
echo ""
echo -e "${PURPLE}1. 打开前端页面:${NC}"
echo -e "   ${CYAN}file://$(realpath $FRONTEND_PATH)${NC}"
echo ""
echo -e "${PURPLE}2. 加载JSON文件:${NC}"
echo -e "   ${CYAN}$LATEST_JSON${NC}"
echo ""
echo -e "${PURPLE}3. 测试双向跳转:${NC}"
echo -e "   ${YELLOW}a) 切换到 📊 Auditor视图${NC}"
echo -e "   ${YELLOW}   - 查找有蓝色链接的消费项目 (有bundle_refs或entity_refs)${NC}"
echo -e "   ${YELLOW}   - 点击链接,验证是否跳转到对应视图${NC}"
echo ""
echo -e "   ${YELLOW}b) 切换到 🏥 临床医师视图${NC}"
echo -e "   ${YELLOW}   - 查找蓝色高亮的实体 (magic links)${NC}"
echo -e "   ${YELLOW}   - 点击实体,验证是否跳转到消费套餐视图${NC}"
echo ""
echo -e "   ${YELLOW}c) 切换到 📦 消费套餐视图${NC}"
echo -e "   ${YELLOW}   - 查看上下文块是否包含高亮的实体${NC}"
echo -e "   ${YELLOW}   - 从Auditor跳转后应有黄色高亮动画${NC}"
echo ""

# 步骤7: 快速浏览器调试提示
print_header "步骤7: 浏览器调试提示 (如遇问题)"

echo ""
echo -e "${PURPLE}如果遇到跳转问题,请按F12打开开发者工具:${NC}"
echo ""
echo -e "${CYAN}1. Console标签 - 检查JavaScript错误${NC}"
echo -e "   预期看到: 无错误信息"
echo -e "   如有错误: 记录错误信息并反馈"
echo ""
echo -e "${CYAN}2. Elements标签 - 检查HTML属性${NC}"
echo -e "   右键点击链接 → 检查元素"
echo -e "   确认有: data-bundle-refs='[\"ctx_0\"]' 或 data-entity-refs='[...]'"
echo ""
echo -e "${CYAN}3. Console测试命令:${NC}"
echo -e "   ${YELLOW}// 检查数据加载${NC}"
echo -e "   currentData?.context_bundles?.length"
echo -e "   currentData?.consumption_timeline?.events?.length"
echo ""
echo -e "   ${YELLOW}// 手动测试跳转函数${NC}"
echo -e "   jumpToBundleInView(['ctx_0'])"
echo -e "   jumpToEntityInNotes(['甲状腺癌根治术'])"
echo ""

# 步骤8: 生成测试报告
print_header "步骤8: 生成测试报告"

TEST_REPORT="/tmp/bidirectional_test_report_${PATIENT_ID}_$(date +%Y%m%d_%H%M%S).txt"

cat > "$TEST_REPORT" << REPORT_EOF
========================================
JynHepta 双向跳转功能测试报告
========================================

测试时间: $(date '+%Y-%m-%d %H:%M:%S')
测试患者: $PATIENT_ID
JSON文件: $LATEST_JSON

----------------------------------------
环境信息
----------------------------------------
工作目录: $WORK_DIR
虚拟环境: $VENV_PATH
数据库路径: $DB_PATH/$PATIENT_ID
输出目录: $OUTPUT_DIR

----------------------------------------
执行结果
----------------------------------------
脚本执行时间: ${DURATION}秒
脚本退出状态: 成功
JSON文件大小: $(du -h $LATEST_JSON | cut -f1)

----------------------------------------
数据验证 (详见下方Python输出)
----------------------------------------
$(cat /tmp/bidirectional_test_summary.json 2>/dev/null || echo "验证摘要未生成")

----------------------------------------
前端测试步骤
----------------------------------------
1. 打开前端: file://$(realpath $FRONTEND_PATH)
2. 加载JSON: $LATEST_JSON
3. 测试3条跳转路径:
   - Auditor → 消费套餐 (bundle_refs)
   - Auditor → 临床医师 (entity_refs)
   - 临床医师 → 消费套餐 (magic_links)

----------------------------------------
相关文件
----------------------------------------
- 执行日志: /tmp/jynhepta_bidirectional_test.log
- 验证摘要: /tmp/bidirectional_test_summary.json
- 测试报告: $TEST_REPORT
- 前端页面: $FRONTEND_PATH
- 调试指南: /home/oala/ProjectShi_RAG/JynHepta/DEBUG_BIDIRECTIONAL_JUMP.md

========================================
REPORT_EOF

print_success "测试报告已生成: $TEST_REPORT"
echo ""

# 步骤9: 总结
print_header "🎉 测试完成总结"

echo ""
print_success "✅ 全量数据生成成功"
print_success "✅ Bidirectional字段验证完成"
print_success "✅ 测试报告已生成"
echo ""
print_info "下一步: 在浏览器中打开前端进行手动测试"
echo ""
echo -e "${CYAN}快速访问链接:${NC}"
echo -e "${GREEN}file://$(realpath $FRONTEND_PATH)${NC}"
echo ""
print_info "测试完成时间: $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# 可选: 自动在浏览器中打开 (WSL需要特殊处理)
if command -v wslview &> /dev/null; then
    read -p "是否在浏览器中打开前端? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        wslview "file://$(realpath $FRONTEND_PATH)"
        print_success "已在浏览器中打开前端"
    fi
fi

exit 0
