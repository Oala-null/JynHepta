#!/bin/bash
# ============================================================================
# JynHepta 全量测试脚本
#
# 功能: 运行所有测试，包括单元测试、集成测试和端到端测试
# 适用于: 开发环境、持续集成、部署前验证
#
# 使用方法:
#   ./scripts/test_all.sh              # 运行所有测试
#   ./scripts/test_all.sh --quick      # 快速测试 (跳过耗时测试)
#   ./scripts/test_all.sh --verbose    # 详细输出
#   ./scripts/test_all.sh --coverage   # 生成覆盖率报告
#
# 文档: https://github.com/your-org/JynHepta/docs/TESTING.md
# ============================================================================

set -e  # 遇到错误立即退出

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 测试配置
TEST_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
QUICK_MODE=false
VERBOSE_MODE=false
COVERAGE_MODE=false

# 测试患者ID
TEST_PATIENTS=("J66252" "K03341" "J40485")
PRIMARY_PATIENT="J66252"

# 计数器
TESTS_PASSED=0
TESTS_FAILED=0
TESTS_SKIPPED=0

# 解析命令行参数
while [[ $# -gt 0 ]]; do
    case $1 in
        --quick)
            QUICK_MODE=true
            shift
            ;;
        --verbose)
            VERBOSE_MODE=true
            shift
            ;;
        --coverage)
            COVERAGE_MODE=true
            shift
            ;;
        --help)
            echo "使用方法: $0 [选项]"
            echo "选项:"
            echo "  --quick      快速测试模式 (跳过耗时测试)"
            echo "  --verbose    详细输出模式"
            echo "  --coverage   生成覆盖率报告"
            echo "  --help       显示帮助信息"
            exit 0
            ;;
        *)
            echo -e "${RED}未知参数: $1${NC}"
            exit 1
            ;;
    esac
done

# 打印标题
print_header() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}JynHepta 全量测试套件${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""
}

# 打印成功信息
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
    ((TESTS_PASSED++))
}

# 打印错误信息
print_error() {
    echo -e "${RED}✗ $1${NC}"
    ((TESTS_FAILED++))
}

# 打印警告信息
print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
    ((TESTS_SKIPPED++))
}

# 打印信息
print_info() {
    if [[ "$VERBOSE_MODE" == "true" ]]; then
        echo -e "${BLUE}→ $1${NC}"
    fi
}

# 检查命令是否存在
check_command() {
    if command -v "$1" &> /dev/null; then
        return 0
    else
        return 1
    fi
}

# 环境检查
check_environment() {
    echo -e "${YELLOW}[1/7] 环境检查${NC}"

    # 检查Python版本
    if check_command python3; then
        PYTHON_VERSION=$(python3 --version 2>&1 | cut -d' ' -f2)
        echo -e "  Python版本: $PYTHON_VERSION"
    else
        print_error "Python3未安装"
        exit 1
    fi

    # 检查pip
    if check_command pip3; then
        print_success "pip3已安装"
    else
        print_error "pip3未安装"
        exit 1
    fi

    # 检查虚拟环境
    if [[ -z "$VIRTUAL_ENV" ]]; then
        print_warning "未检测到虚拟环境，建议激活虚拟环境"
    else
        print_success "虚拟环境已激活: $VIRTUAL_ENV"
    fi

    # 检查环境文件
    if [[ -f "$TEST_DIR/.env" ]]; then
        print_success "环境配置文件存在: .env"
    else
        print_warning "环境配置文件不存在: .env (使用默认配置)"
    fi

    echo ""
}

# 依赖检查
check_dependencies() {
    echo -e "${YELLOW}[2/7] 依赖检查${NC}"

    # 检查关键依赖
    key_packages=("fastapi" "neo4j" "torch" "transformers")

    for package in "${key_packages[@]}"; do
        if python3 -c "import $package" &> /dev/null; then
            print_success "包已安装: $package"
        else
            print_error "包未安装: $package"
        fi
    done

    echo ""
}

# 单元测试
run_unit_tests() {
    echo -e "${YELLOW}[3/7] 单元测试${NC}"

    # 测试知识图谱
    if [[ -f "$TEST_DIR/tests/unit/test_knowledge_graph.py" ]]; then
        print_info "运行知识图谱测试..."
        if python3 -m pytest "$TEST_DIR/tests/unit/test_knowledge_graph.py" -v --tb=short; then
            print_success "知识图谱测试通过"
        else
            print_error "知识图谱测试失败"
        fi
    else
        print_warning "知识图谱测试文件不存在"
    fi

    # 测试语义匹配
    if [[ -f "$TEST_DIR/tests/unit/test_semantic_matcher.py" ]]; then
        print_info "运行语义匹配测试..."
        if python3 -m pytest "$TEST_DIR/tests/unit/test_semantic_matcher.py" -v --tb=short; then
            print_success "语义匹配测试通过"
        else
            print_error "语义匹配测试失败"
        fi
    else
        print_warning "语义匹配测试文件不存在"
    fi

    # 测试NER引擎
    if [[ -f "$TEST_DIR/tests/unit/test_ner_engine.py" ]]; then
        print_info "运行NER测试..."
        if python3 -m pytest "$TEST_DIR/tests/unit/test_ner_engine.py" -v --tb=short; then
            print_success "NER测试通过"
        else
            print_error "NER测试失败"
        fi
    else
        print_warning "NER测试文件不存在"
    fi

    echo ""
}

# 集成测试
run_integration_tests() {
    echo -e "${YELLOW}[4/7] 集成测试${NC}"

    # 测试完整流程
    if [[ -f "$TEST_DIR/tests/integration/test_full_pipeline.py" ]]; then
        print_info "运行完整流程集成测试..."
        if python3 -m pytest "$TEST_DIR/tests/integration/test_full_pipeline.py" -v --tb=short; then
            print_success "集成测试通过"
        else
            print_error "集成测试失败"
        fi
    else
        print_warning "集成测试文件不存在"
    fi

    # 测试API端点
    if [[ -f "$TEST_DIR/tests/integration/test_api_endpoints.py" ]]; then
        print_info "运行API端点测试..."
        if python3 -m pytest "$TEST_DIR/tests/integration/test_api_endpoints.py" -v --tb=short; then
            print_success "API测试通过"
        else
            print_error "API测试失败"
        fi
    else
        print_warning "API测试文件不存在，跳过"
    fi

    echo ""
}

# 功能测试（实际患者数据测试）
run_functional_tests() {
    echo -e "${YELLOW}[5/7] 功能测试${NC}"

    # 检查患者数据
    patient_data_path="/home/oala/Medgemma_Again/nightingale/shi/db_normalized"

    if [[ ! -d "$patient_data_path" ]]; then
        print_warning "患者数据目录不存在: $patient_data_path，跳过功能测试"
        return
    fi

    # 测试主患者
    PRIMARY_PATIENT="J66252"
    if [[ -d "$patient_data_path/$PRIMARY_PATIENT" ]]; then
        print_info "测试主患者: $PRIMARY_PATIENT..."

        # 快速测试
        if [[ "$QUICK_MODE" == "true" ]]; then
            print_warning "快速模式：跳过完整分析测试"
        else
            # 运行分析
            if python3 "$TEST_DIR/backend/jynhepta/guideline_rag_v6_3_jynhepta.py" \
                "$PRIMARY_PATIENT" \
                --db "$patient_data_path" \
                --out "$TEST_DIR/data/output"; then

                print_success "患者 $PRIMARY_PATIENT 分析成功"
            else
                print_error "患者 $PRIMARY_PATIENT 分析失败"
            fi
        fi
    else
        print_warning "主患者数据不存在: $PRIMARY_PATIENT"
    fi

    echo ""
}

# 性能测试
run_performance_tests() {
    echo -e "${YELLOW}[6/7] 性能测试${NC}"

    if [[ "$QUICK_MODE" == "true" ]]; then
        print_warning "快速模式：跳过性能测试"
        return
    fi

    # 检查性能测试文件
    if [[ -f "$TEST_DIR/tests/benchmark/performance_test.py" ]]; then
        print_info "运行性能测试..."
        if python3 "$TEST_DIR/tests/benchmark/performance_test.py"; then
            print_success "性能测试通过"
        else
            print_error "性能测试失败"
        fi
    else
        print_warning "性能测试文件不存在，跳过"
    fi

    echo ""
}

# 覆盖率测试
run_coverage_tests() {
    echo -e "${YELLOW}[7/7] 覆盖率测试${NC}"

    if [[ "$COVERAGE_MODE" != "true" ]]; then
        print_warning "覆盖率模式未启用，跳过"
        return
    fi

    print_info "生成覆盖率报告..."

    # 运行pytest并生成覆盖率报告
    if python3 -m pytest \
        "$TEST_DIR/tests/" \
        --cov="$TEST_DIR/backend/jynhepta" \
        --cov-report=term-missing \
        --cov-report=html:htmlcov \
        --cov-report=xml:coverage.xml; then

        print_success "覆盖率测试完成"
        print_info "HTML报告: htmlcov/index.html"
        print_info "XML报告: coverage.xml"
    else
        print_error "覆盖率测试失败"
    fi

    echo ""
}

# 生成测试报告
generate_report() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}测试报告${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""

    echo "测试总结:"
    echo "  通过: $TESTS_PASSED"
    echo "  失败: $TESTS_FAILED"
    echo "  跳过: $TESTS_SKIPPED"
    echo "  总计: $((TESTS_PASSED + TESTS_FAILED + TESTS_SKIPPED))"
    echo ""

    # 计算通过率
    TOTAL_TESTS=$((TESTS_PASSED + TESTS_FAILED))
    if [[ $TOTAL_TESTS -gt 0 ]]; then
        PASS_RATE=$((TESTS_PASSED * 100 / TOTAL_TESTS))
        echo "通过率: ${PASS_RATE}%"
    fi

    echo ""

    # 结果判断
    if [[ $TESTS_FAILED -eq 0 ]]; then
        echo -e "${GREEN}所有测试通过! 🎉${NC}"
        return 0
    else
        echo -e "${RED}部分测试失败，请检查 ❌${NC}"
        return 1
    fi
}

# 清理函数
cleanup() {
    print_info "清理临时文件..."

    # 清理测试输出
    if [[ -d "$TEST_DIR/data/output" ]]; then
        rm -rf "$TEST_DIR/data/output"
    fi

    print_info "清理完成"
}

# 主函数
main() {
    local start_time=$(date +%s)

    print_header

    # 设置错误处理
    trap cleanup EXIT

    # 运行测试
    check_environment
    check_dependencies
    run_unit_tests
    run_integration_tests
    run_functional_tests
    run_performance_tests
    run_coverage_tests

    # 生成报告
    generate_report
    local exit_code=$?

    # 计算用时
    local end_time=$(date +%s)
    local duration=$((end_time - start_time))

    echo ""
    print_info "测试用时: ${duration}秒"

    exit $exit_code
}

# 执行主函数
main "$@"
