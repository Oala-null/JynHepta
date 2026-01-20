#!/bin/bash
# JynHepta 统一运行脚本 v1.2
# 支持快速测试、完整分析、环境检查

set -e

# ========================================
# 配置区域
# ========================================

VENV_PATH="/home/oala/Medgemma_Again/medgemma_linux_env"
WORK_DIR="/home/oala/Medgemma_Again/nightingale/shi"
DB_DIR="/home/oala/Medgemma_Again/nightingale/shi/db_normalized"
OUTPUT_DIR="/home/oala/ProjectShi_RAG/output"
JYNHEPTA_DIR="/home/oala/ProjectShi_RAG/JynHepta"
JYNHEPTA_SCRIPT="$JYNHEPTA_DIR/backend/jynhepta/guideline_rag_v6_3_jynhepta.py"
MEDGEMMA_URL="http://192.168.31.196:11434/api/tags"

# 默认患者ID
DEFAULT_PATIENT="J66252"

# ========================================
# 颜色和符号
# ========================================

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ========================================
# 辅助函数
# ========================================

print_header() {
    echo ""
    echo "=========================================="
    echo -e "${BLUE}  $1${NC}"
    echo "=========================================="
    echo ""
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

# ========================================
# 环境检查
# ========================================

check_environment() {
    print_header "环境检查"

    local all_ok=true

    # 1. 虚拟环境
    echo "🔍 检查虚拟环境..."
    if [ -f "$VENV_PATH/bin/activate" ]; then
        print_success "虚拟环境存在: $VENV_PATH"

        # 激活虚拟环境
        if [ -z "$VIRTUAL_ENV" ]; then
            source "$VENV_PATH/bin/activate"
            print_info "已激活虚拟环境"
        else
            print_info "虚拟环境已激活: $VIRTUAL_ENV"
        fi
    else
        print_error "虚拟环境不存在: $VENV_PATH"
        all_ok=false
    fi

    echo ""

    # 2. MedGemma服务
    echo "🔍 检查MedGemma服务..."
    if curl -s --connect-timeout 5 "$MEDGEMMA_URL" >/dev/null 2>&1; then
        print_success "MedGemma服务正常: http://192.168.31.196:11434"
    else
        print_error "MedGemma服务连接失败"
        print_warning "请确保Ollama服务正在运行"
        all_ok=false
    fi

    echo ""

    # 3. 数据库
    echo "🔍 检查规范化数据库..."
    if [ -d "$DB_DIR" ]; then
        print_success "数据库目录存在: $DB_DIR"

        # 检查可用的患者数据
        local patients=$(ls -1 "$DB_DIR" 2>/dev/null | grep -E '^[JK][0-9]+$' || true)
        if [ -n "$patients" ]; then
            echo "   可用患者: $(echo $patients | tr '\n' ' ')"
        else
            print_warning "未找到患者数据"
        fi
    else
        print_error "数据库目录不存在: $DB_DIR"
        all_ok=false
    fi

    echo ""

    # 4. 工作目录
    echo "🔍 检查工作目录..."
    if [ -d "$WORK_DIR" ]; then
        print_success "工作目录存在: $WORK_DIR"
    else
        print_error "工作目录不存在: $WORK_DIR"
        all_ok=false
    fi

    echo ""

    # 5. JynHepta脚本
    echo "🔍 检查JynHepta脚本..."
    if [ -f "$JYNHEPTA_SCRIPT" ]; then
        print_success "主脚本存在"
    else
        print_error "主脚本不存在: $JYNHEPTA_SCRIPT"
        all_ok=false
    fi

    echo ""
    echo "=========================================="

    if [ "$all_ok" = false ]; then
        print_error "环境检查失败，请修复上述问题"
        return 1
    else
        print_success "环境检查通过"
        return 0
    fi
}

# ========================================
# 运行分析
# ========================================

run_analysis() {
    local patient_id=$1

    print_header "运行JynHepta分析 - $patient_id"

    # 检查患者数据是否存在
    if [ ! -d "$DB_DIR/$patient_id" ]; then
        print_error "患者数据不存在: $DB_DIR/$patient_id"
        echo ""
        echo "可用的患者数据:"
        ls -1 "$DB_DIR" 2>/dev/null | grep -E '^[JK][0-9]+$' || echo "  (无)"
        return 1
    fi

    # 切换到工作目录
    cd "$WORK_DIR"
    print_info "工作目录: $(pwd)"

    # 确保输出目录存在
    mkdir -p "$OUTPUT_DIR"

    echo ""
    print_info "开始分析..."
    echo ""

    # 运行分析（输出到终端和日志文件）
    local log_file="/tmp/jynhepta_${patient_id}_$(date +%Y%m%d_%H%M%S).log"

    python3 "$JYNHEPTA_SCRIPT" "$patient_id" \
        --db "$DB_DIR" \
        --out "$OUTPUT_DIR" \
        2>&1 | tee "$log_file"

    echo ""
    print_success "分析完成"
    print_info "日志文件: $log_file"

    # 显示结果
    show_results "$patient_id"
}

# ========================================
# 显示结果
# ========================================

show_results() {
    local patient_id=$1

    print_header "分析结果"

    # 查找最新的输出文件
    local latest_json=$(ls -t "$OUTPUT_DIR"/JynHepta_Analysis_${patient_id}_*.json 2>/dev/null | head -1)

    if [ -z "$latest_json" ]; then
        print_warning "未找到输出文件"
        return 1
    fi

    print_success "输出文件: $latest_json"
    echo ""

    # 显示JSON摘要
    print_info "数据摘要:"
    python3 << EOF
import json
import sys

try:
    with open("$latest_json", "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"   • 项目名称: {data.get('project_name', 'N/A')}")
    print(f"   • 项目版本: {data.get('project_version', 'N/A')}")
    print(f"   • 患者ID: {data.get('patient_id', 'N/A')}")
    print(f"   • 生成时间: {data.get('generated_at', 'N/A')}")

    # 文书统计
    clinical_notes = data.get('clinical_notes', {})
    print(f"\n   📄 文书数据:")
    print(f"      - 文书卡片: {clinical_notes.get('total_count', 0)}张")

    # 事件地图统计
    event_map = data.get('event_map', {})
    print(f"\n   🗺️  事件地图:")
    print(f"      - 总事件数: {len(event_map)}")

    events_with_guideline = sum(1 for e in event_map.values() if e.get('source_1_guideline'))
    events_with_fees = sum(1 for e in event_map.values() if e.get('source_3_actual_fees'))
    events_with_notes = sum(1 for e in event_map.values() if e.get('source_4_note_evidence'))

    print(f"      - 有指南要求: {events_with_guideline}项")
    print(f"      - 有实际费用: {events_with_fees}项")
    print(f"      - 有文书证据: {events_with_notes}项")

    # Auditor视图统计
    timeline = data.get('consumption_timeline', {})
    if timeline:
        events = timeline.get('events', [])
        total_amount = timeline.get('total_amount', 0)
        print(f"\n   💰 消费时间树:")
        print(f"      - 消费项目: {len(events)}项")
        print(f"      - 总金额: ¥{total_amount:.2f}")

    # Magic Links统计
    magic_links = data.get('magic_links', {})
    if magic_links:
        forward = magic_links.get('forward_links', {})
        backward = magic_links.get('backward_links', {})

        total_forward = sum(len(v) for v in forward.values())

        print(f"\n   🔗 Magic Links:")
        print(f"      - 正向链接: {len(forward)}个实体 → {total_forward}个匹配")
        print(f"      - 反向链接: {len(backward)}个消费项")

except Exception as e:
    print(f"\n   ❌ 读取JSON失败: {e}", file=sys.stderr)
    sys.exit(1)
EOF

    echo ""
    echo "=========================================="
    echo ""
    print_info "可视化查看:"
    echo "   1. 在浏览器中打开: file://$JYNHEPTA_DIR/frontend/JynHepta_Viewer.html"
    echo "   2. 上传JSON文件: $latest_json"
    echo ""
    echo "   或直接双击打开: $JYNHEPTA_DIR/frontend/JynHepta_Viewer.html"
}

# ========================================
# 快速测试
# ========================================

quick_test() {
    print_header "快速测试 (J66252前5条文书)"

    cd "$WORK_DIR"
    source "$VENV_PATH/bin/activate"

    print_info "运行优化测试..."
    bash "$JYNHEPTA_DIR/test_optimization.sh"
}

# ========================================
# 显示帮助
# ========================================

show_help() {
    cat << EOF
JynHepta 事件驱动临床分析系统 v1.2

用法:
    $0 [命令] [患者ID]

命令:
    check               检查运行环境
    run <患者ID>        运行完整分析（默认: J66252）
    quick              快速测试（5条文书）
    help               显示此帮助信息

示例:
    $0 check           # 检查环境
    $0 run             # 运行J66252分析
    $0 run K03341      # 运行K03341分析
    $0 quick           # 快速测试

支持的患者:
    - J66252 (主要测试数据, 152条文书, 117条费用)
    - K03341 (Magic Links测试)
    - J40485 (Auditor视图测试)

输出目录: $OUTPUT_DIR
前端可视化: $JYNHEPTA_DIR/frontend/JynHepta_Viewer.html
EOF
}

# ========================================
# 主程序
# ========================================

main() {
    # 显示标题
    echo ""
    echo "╔════════════════════════════════════════╗"
    echo "║    JynHepta 事件驱动临床分析系统      ║"
    echo "║           版本 v1.2                   ║"
    echo "╚════════════════════════════════════════╝"

    # 解析命令
    local command=${1:-help}

    case "$command" in
        check)
            check_environment
            ;;
        run)
            local patient_id=${2:-$DEFAULT_PATIENT}
            check_environment || exit 1
            run_analysis "$patient_id"
            ;;
        quick)
            check_environment || exit 1
            quick_test
            ;;
        help|--help|-h)
            show_help
            ;;
        *)
            print_error "未知命令: $command"
            echo ""
            show_help
            exit 1
            ;;
    esac
}

# 运行主程序
main "$@"
