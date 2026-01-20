#!/bin/bash
# ============================================================================
# JynHepta 示范数据运行脚本
#
# 功能: 使用项目内的示范数据进行演示
# 特点: 无需外部依赖，开箱即用
#
# 使用方法:
#   ./scripts/run_demo.sh              # 运行示范数据(J66252)
#   ./scripts/run_demo.sh K03341       # 运行K03341示范数据
#   ./scripts/run_demo.sh --test       # 测试模式(跳过NER)
#
# 文档: docs/DEMO.md
# ============================================================================

set -e

# ========================================
# 配置 (使用相对路径 - 可迁移)
# ========================================

# 项目根目录 (脚本所在位置)
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SCRIPT_DIR="$PROJECT_DIR/backend/jynhepta"

# 示范数据配置 (都在项目内)
SAMPLE_DATA_DIR="$PROJECT_DIR/data/sample"
SAMPLE_OUTPUT_DIR="$PROJECT_DIR/data/output"
SAMPLE_CONFIG="$PROJECT_DIR/configs/sample_config.yaml"

# 默认患者
DEFAULT_PATIENT="J66252"

# ========================================
# 颜色和输出
# ========================================

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

print_header() {
    echo ""
    echo "=========================================="
    echo -e "${BLUE} $1 ${NC}"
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

    # 1. 检查Python
    if command -v python3 &> /dev/null; then
        PYTHON_VERSION=$(python3 --version)
        print_success "Python环境: $PYTHON_VERSION"
    else
        print_error "未找到Python3"
        return 1
    fi

    # 2. 检查示范数据
    if [ -d "$SAMPLE_DATA_DIR" ]; then
        print_success "示范数据目录存在"

        # 列出可用的患者
        patients=$(ls -1 "$SAMPLE_DATA_DIR" 2>/dev/null | grep -E '^J[0-9]+$|^K[0-9]+$' || true)
        if [ -n "$patients" ]; then
            echo "   可用患者:"
            for p in $patients; do
                echo "     - $p"
            done
        fi
    else
        print_error "示范数据目录不存在: $SAMPLE_DATA_DIR"
        return 1
    fi

    # 3. 检查配置文件
    if [ -f "$SAMPLE_CONFIG" ]; then
        print_success "配置文件存在"
    else
        print_warning "配置文件不存在，使用默认配置"
    fi

    # 4. 检查主脚本
    MAIN_SCRIPT="$SCRIPT_DIR/guideline_rag_v6_3_jynhepta.py"
    if [ -f "$MAIN_SCRIPT" ]; then
        print_success "主分析脚本存在"
    else
        print_error "主脚本不存在: $MAIN_SCRIPT"
        return 1
    fi

    echo ""
    return 0
}

# ========================================
# 运行示范分析
# ========================================

run_demo() {
    local patient_id=$1

    print_header "运行示范数据 - $patient_id"

    # 1. 检查患者数据
    PATIENT_DATA_DIR="$SAMPLE_DATA_DIR/$patient_id"
    if [ ! -d "$PATIENT_DATA_DIR" ]; then
        print_error "患者数据不存在: $PATIENT_DATA_DIR"
        echo ""
        echo "可用的示范患者:"
        ls -1 "$SAMPLE_DATA_DIR" | grep -E '^J[0-9]+$|^K[0-9]+$'
        return 1
    fi

    print_success "加载患者数据: $patient_id"
    print_info "数据位置: $PATIENT_DATA_DIR"
    echo ""

    # 2. 创建输出目录
    mkdir -p "$SAMPLE_OUTPUT_DIR"

    # 3. 运行分析
    cd "$PROJECT_DIR"

    print_info "开始分析..."
    echo ""

    # 如果MedGemma不可用，添加--skip-llm参数
    EXTRA_ARGS=""
    if [ "$SKIP_LLM" = "true" ]; then
        EXTRA_ARGS="--skip-llm"
        print_warning "跳过LLM调用(测试模式)"
    fi

    # 运行分析脚本
    python3 "$MAIN_SCRIPT" "$patient_id" \
        --db "$SAMPLE_DATA_DIR" \
        --out "$SAMPLE_OUTPUT_DIR" \
        --config "$SAMPLE_CONFIG" \
        $EXTRA_ARGS

    ANALYSIS_EXIT_CODE=$?

    if [ $ANALYSIS_EXIT_CODE -eq 0 ]; then
        print_success "分析完成!"
    else
        print_error "分析失败 (退出码: $ANALYSIS_EXIT_CODE)"
        return 1
    fi

    echo ""

    # 4. 显示结果
    display_results "$patient_id"
}

# ========================================
# 显示分析结果
# ========================================

 display_results() {
    local patient_id=$1

    print_header "分析报告"

    # 查找最新结果
    latest_result=$(ls -t "$SAMPLE_OUTPUT_DIR"/JynHepta_Analysis_${patient_id}_*.json 2>/dev/null | head -1)

    if [ -z "$latest_result" ]; then
        print_error "未找到分析结果文件"
        return 1
    fi

    print_success "结果文件: $latest_result"
    echo ""

    # 解析结果 (使用Python)
    python3 << EOF
import json
import sys

try:
    with open("$latest_result", "r", encoding="utf-8") as f:
        data = json.load(f)

    print("📊 分析摘要:")
    print(f"   • 患者ID: {data.get('patient_id', 'N/A')}")
    print(f"   • 生成时间: {data.get('generated_at', 'N/A')}")
    print(f"   • 项目版本: {data.get('project_version', 'N/A')}")

    # 统计信息
    metadata = data.get('metadata', {})
    print(f"\n📈 数据统计:")
    print(f"   • 文书数量: {metadata.get('total_notes', 0)} 份")
    print(f"   • 费用项目: {metadata.get('total_fees', 0)} 项")
    print(f"   • 总金额: ¥{metadata.get('total_amount', 0):,.2f}")

    # 实体识别
    ner_metadata = data.get('ner_metadata', {})
    if ner_metadata:
        print(f"   • NER实体: {ner_metadata.get('total_entities', 0)} 个")
        print(f"   • 匹配项目: {ner_metadata.get('entities_matched', 0)} 项")

    # 知识图谱
    kg = data.get('knowledge_graph', {})
    if kg:
        print(f"\n🕸️  知识图谱:")
        print(f"   • 节点数: {kg.get('nodes', 0)}")
        print(f"   • 边数: {kg.get('edges', 0)}")

    # 临床路径
    pathway = data.get('clinical_pathway', {})
    if pathway:
        print(f"\n📋 临床路径:")
        completed = pathway.get('completed_stages', 0)
        total = pathway.get('total_stages', 14)
        rate = pathway.get('completion_rate', 0)
        print(f"   • 完成进度: {completed}/{total} ({rate:.1%})")

    print("\n" + "=".ljust(40, "="))

except Exception as e:
    print(f"\n❌ 解析结果失败: {e}", file=sys.stderr)
    sys.exit(1)
EOF

    echo ""
    echo "🌐 可视化查看:"
    echo "   • 打开前端: file://$PROJECT_DIR/frontend/JynHepta_Viewer.html"
    echo "   • 上传JSON: $latest_result"
    echo ""
}

# ========================================
# 显示帮助
# ========================================

show_help() {
    cat << EOF
JynHepta 示范数据运行脚本 v1.0

功能:
  使用项目内的示范数据进行演示和测试
  无需外部数据库，开箱即用

用法:
  $0 [患者ID] [选项]

参数:
  患者ID          患者ID (默认: J66252)
                    可选: J66252, K03341

选项:
  --skip-llm      跳过LLM调用(测试模式，速度更快)
  --help          显示帮助信息

示例:
  ./scripts/run_demo.sh              # 运行J66252示范数据
  ./scripts/run_demo.sh K03341       # 运行K03341示范数据
  ./scripts/run_demo.sh --skip-llm   # 跳过LLM调用

患者说明:
  J66252 - 甲状腺癌根治术示范案例
           (5份文书, 30项费用, 金额¥18,542)

  K03341 - 甲状腺功能检查示范案例
           (3份文书, 15项费用, 金额¥3,580)

输出:
  • JSON结果: $SAMPLE_OUTPUT_DIR/
  • 日志文件: $PROJECT_DIR/logs/
  • 可视化: frontend/JynHepta_Viewer.html

EOF
}

# ========================================
# 主程序
# ========================================

main() {
    # 标题
    echo ""
    echo "╔════════════════════════════════════════╗"
    echo "║     JynHepta 示范数据运行程序          ║"
    echo "║           版本 v1.0                   ║"
    echo "╚════════════════════════════════════════╝"
    echo ""

    # 解析参数
    PATIENT_ID="$DEFAULT_PATIENT"
    SKIP_LLM="false"

    for arg in "$@"; do
        case $arg in
            --skip-llm)
                SKIP_LLM="true"
                ;;
            --help|-h)
                show_help
                exit 0
                ;;
            -*)
                print_error "未知选项: $arg"
                echo ""
                show_help
                exit 1
                ;;
            *)
                PATIENT_ID="$arg"
                ;;
        esac
    done

    # 执行
    check_environment || exit 1
    run_demo "$PATIENT_ID" || exit 1

    print_success "所有操作完成!"
    echo ""
    echo "📖 下一步:"
    echo "   1. 查看结果: ls -lh $SAMPLE_OUTPUT_DIR"
    echo "   2. 打开前端: open $PROJECT_DIR/frontend/JynHepta_Viewer.html"
    echo "   3. 阅读文档: cat $PROJECT_DIR/README.md"
    echo ""
}

# 运行主程序
main "$@"
