#!/bin/bash
# ============================================================================
# JynHepta 自动化安装脚本
#
# 功能: 自动安装JynHepta医疗AI系统
# 支持: Ubuntu/Debian/CentOS/RHEL/macOS
#
# 使用方法:
#   ./scripts/install.sh              # 交互式安装
#   ./scripts/install.sh --quick      # 快速安装 (使用默认配置)
#   ./scripts/install.sh --docker     # Docker安装
#   ./scripts/install.sh --dev        # 开发环境安装
#
# 文档: https://github.com/your-org/JynHepta/docs/INSTALLATION.md
# ============================================================================

set -e

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 配置
INSTALL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
PYTHON_VERSION="3.9"
INSTALL_TYPE="interactive"

# 检测操作系统
detect_os() {
    if [[ "$OSTYPE" == "linux-gnu"* ]]; then
        if [ -f /etc/debian_version ]; then
            OS="debian"
        elif [ -f /etc/redhat-release ]; then
            OS="redhat"
        else
            OS="linux"
        fi
    elif [[ "$OSTYPE" == "darwin"* ]]; then
        OS="macos"
    else
        OS="unknown"
    fi
    echo -e "${GREEN}检测到操作系统: $OS${NC}"
}

# 检查命令
check_command() {
    if command -v "$1" &> /dev/null; then
        return 0
    else
        return 1
    fi
}

# 安装系统依赖
install_system_deps() {
    echo -e "${YELLOW}安装系统依赖...${NC}"

    case $OS in
        debian)
            sudo apt-get update
            sudo apt-get install -y \
                python3 \
                python3-pip \
                python3-venv \
                curl \
                git \
                build-essential \
                libpq-dev \
                nginx
            ;;
        redhat)
            sudo yum update -y
            sudo yum install -y \
                python3 \
                python3-pip \
                python3-venv \
                curl \
                git \
                gcc \
                nginx
            ;;
        macos)
            if ! check_command brew; then
                echo -e "${RED}请先安装Homebrew: https://brew.sh${NC}"
                exit 1
            fi
            brew install python3 curl git nginx
            ;;
        *)
            echo -e "${RED}不支持的操作系统${NC}"
            exit 1
            ;;
    esac

    echo -e "${GREEN}系统依赖安装完成${NC}"
}

# 安装Docker（如果需要）
install_docker() {
    echo -e "${YELLOW}安装Docker和Docker Compose...${NC}"

    if check_command docker; then
        echo -e "${GREEN}Docker已安装${NC}"
    else
        case $OS in
            debian)
                curl -fsSL https://get.docker.com | sh
                sudo usermod -aG docker $USER
                ;;
            redhat)
                sudo yum install -y docker
                sudo systemctl start docker
                sudo usermod -aG docker $USER
                ;;
            macos)
                brew install docker
                ;;
        esac
    fi

    # 安装Docker Compose
    if ! check_command docker-compose; then
        sudo pip3 install docker-compose
    fi

    echo -e "${GREEN}Docker安装完成${NC}"
}

# 创建虚拟环境
create_venv() {
    echo -e "${YELLOW}创建虚拟环境...${NC}"

    cd "$INSTALL_DIR"

    if [[ ! -d ".venv" ]]; then
        python3 -m venv .venv
        echo -e "${GREEN}虚拟环境创建完成${NC}"
    else
        echo -e "${GREEN}虚拟环境已存在${NC}"
    fi

    # 激活虚拟环境
    source .venv/bin/activate
}

# Python版本检查
check_python_version() {
    PYTHON_VERSION=$(python3 --version 2>&1 | awk '{print $2}')
    PYTHON_MAJOR=$(echo $PYTHON_VERSION | cut -d. -f1)
    PYTHON_MINOR=$(echo $PYTHON_VERSION | cut -d. -f2)

    if [[ $PYTHON_MAJOR -lt 3 ]] || [[ $PYTHON_MINOR -lt 9 ]]; then
        echo -e "${RED}Python版本过低，需要3.9或更高版本${NC}"
        exit 1
    fi

    echo -e "${GREEN}Python版本符合要求: $PYTHON_VERSION${NC}"
}

# 安装Python依赖
install_python_deps() {
    echo -e "${YELLOW}安装Python依赖...${NC}"

    cd "$INSTALL_DIR"

    # 选择安装类型
    if [[ "$INSTALL_TYPE" == "dev" ]]; then
        requirements_file="requirements/development.txt"
    else
        requirements_file="requirements/production.txt"
    fi

    if [[ -f "$requirements_file" ]]; then
        pip3 install -r "$requirements_file"
        echo -e "${GREEN}Python依赖安装完成${NC}"
    else
        echo -e "${RED}依赖文件不存在: $requirements_file${NC}"
        exit 1
    fi
}

# 配置文件
copy_configs() {
    echo -e "${YELLOW}配置项目...${NC}"

    cd "$INSTALL_DIR"

    # 复制环境文件模板
    if [[ -f ".env.example" ]] && [[ ! -f ".env" ]]; then
        cp .env.example .env
        echo -e "${GREEN}创建.env文件${NC}"
        echo -e "${YELLOW}请编辑.env文件并修改敏感配置${NC}"
    fi

    # 创建日志目录
    mkdir -p logs

    # 创建数据目录
    mkdir -p data/{input,output,cache}
}

# 启动服务
start_services() {
    echo -e "${YELLOW}请选择启动方式${NC}"
    echo "1) Docker方式 (推荐)"
    echo "2) 手动方式"
    read -p "请选择 (1或2): " choice

    case $choice in
        1)
            echo -e "${YELLOW}启动Docker服务...${NC}"
            cd "$INSTALL_DIR"
            docker-compose -f scripts/docker/docker-compose.yml up -d

            echo -e "${GREEN}服务已启动${NC}"
            echo "访问链接:"
            echo "  前端: http://localhost:8080"
            echo "  API: http://localhost:8000/docs"
            ;;
        2)
            echo -e "${BLUE}手动启动命令:${NC}"
            echo "# 激活虚拟环境"
            echo "source .venv/bin/activate"
            echo ""
            echo "# 启动后端"
            echo "python backend/jynhepta/jynhepta_api.py"
            echo ""
            echo "# 启动前端 (新终端)"
            echo "cd frontend && python -m http.server 8000"
            ;;
        *)
            echo -e "${YELLOW}跳过启动${NC}"
            ;;
    esac
}

# 打印完成信息
print_completion() {
    echo -e "${GREEN}========================================${NC}"
    echo -e "${GREEN}安装完成! 🎉${NC}"
    echo -e "${GREEN}========================================${NC}"
    echo ""
    echo "项目路径: $INSTALL_DIR"
    echo ""
    echo "下一步:"
    echo "1. 编辑配置文件: .env"
    echo "2. 启动服务 (使用上面的命令)"
    echo "3. 运行测试: ./scripts/test_all.sh"
    echo ""
    echo "文档:"
    echo "  - API文档: docs/API.md"
    echo "  - 部署指南: docs/DEPLOYMENT.md"
    echo "  - 使用指南: README.md"
    echo ""
}

# 主函数
main() {
    echo -e "${BLUE}========================================${NC}"
    echo -e "${BLUE}JynHepta 安装程序${NC}"
    echo -e "${BLUE}========================================${NC}"
    echo ""

    # 检测操作系统
    detect_os

    # 检查参数
    case "${1:-}" in
        --quick)
            INSTALL_TYPE="quick"
            ;;
        --docker)
            INSTALL_TYPE="docker"
            ;;
        --dev)
            INSTALL_TYPE="dev"
            ;;
        *)
            INSTALL_TYPE="interactive"
            ;;
    esac

    # 检查root权限
    if [[ "$EUID" -eq 0 ]]; then
        echo -e "${RED}请不要以root用户运行此脚本${NC}"
        exit 1
    fi

    # 安装步骤
    if [[ "$INSTALL_TYPE" == "docker" ]]; then
        install_docker
    else
        install_system_deps
        check_python_version
        create_venv
        install_python_deps
        copy_configs
    fi

    # 打印完成信息
    print_completion
}

# 执行主函数
main "$@"
