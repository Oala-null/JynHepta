#!/bin/bash
# ============================================================================
# JynHepta 推送到 GitHub 自动化脚本
#
# 使用方法:
#   ./scripts/push_to_github.sh
#   ./scripts/push_to_github.sh --token YOUR_GITHUB_TOKEN
#
# 需要: 先创建GitHub仓库 https://github.com/new
# ============================================================================

set -e

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m'

# 项目配置
PROJECT_NAME="JynHepta"
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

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
# 主流程
# ========================================

main() {
    print_header "JynHepta GitHub 上传工具"

    cd "$PROJECT_DIR"

    # 检查git是否安装
    if ! command -v git &> /dev/null; then
        print_error "Git未安装，请先安装Git"
        echo ""
        echo "安装指南:"
        echo "  Ubuntu/Debian: sudo apt-get install git"
        echo "  CentOS/RHEL:   sudo yum install git"
        echo "  macOS:         brew install git"
        echo "  Windows:       下载 https://git-scm.com/download/win"
        exit 1
    fi

    print_success "Git已安装"

    # 检查是否已初始化git
    if [ ! -d ".git" ]; then
        print_info "初始化Git仓库..."
        git init
        git branch -M main
        print_success "Git仓库已初始化"
    else
        print_warning "Git仓库已存在，跳过初始化"
    fi

    # 检查远程仓库是否已配置
    if git remote | grep -q "origin"; then
        print_warning "远程仓库已配置:"
        git remote -v
        echo ""
        read -p "是否重新配置远程仓库? (y/N): " reconfigure
        if [ "$reconfigure" = "y" ]; then
            print_info "移除旧远程..."
            git remote remove origin
        else
            print_success "使用现有远程仓库配置"
            echo ""
            # 直接推送
            print_info "推送到远程仓库..."
            git push -u origin main
            print_success "推送完成！"
            echo ""
            echo "GitHub仓库地址:"
            echo "   https://github.com/Oala-null/$PROJECT_NAME"
            exit 0
        fi
    fi

    echo ""

    # 提示用户创建GitHub仓库
    cat << EOF
${GREEN}步骤 1: 创建GitHub仓库${NC}

请访问: ${BLUE}https://github.com/new${NC}

填写信息:
   - Repository name: $PROJECT_NAME
   - Description: 事件驱动的医疗AI临床分析系统 (GraphRAG + 14阶段可视化)
   - Privacy: Private (私有)
   - Initialize: ${YELLOW}不要勾选README, .gitignore, license${NC}

填好后点击 "Create repository"

EOF

    read -p "是否已经创建GitHub仓库? (y/N): " created

    if [ "$created" != "y" ]; then
        print_error "请先创建GitHub仓库再运行此脚本"
        echo ""
        echo "快速访问: https://github.com/new"
        exit 1
    fi

    # 获取GitHub Token (可选)
    echo ""
     cat << EOF
${GREEN}步骤 2: GitHub 认证${NC}

选项 1: 使用 Personal Access Token (推荐)
   - 访问: https://github.com/settings/tokens
   - 点击 "Generate new token (classic)"
   - 权限: 勾选 repo (完整仓库访问)
   - 点击 "Generate token"
   - ${YELLOW}复制Token（只显示一次）${NC}

选项 2: 使用用户名/密码
   - 用户名: Oala-null
   - 密码: 您的GitHub密码

EOF

    read -p "使用Token认证? (y/N): " use_token

    if [ "$use_token" = "y" ]; then
        read -s -p "请输入GitHub Personal Access Token: " TOKEN
        echo ""
        REPO_URL="https://Oala-null:$TOKEN@github.com/Oala-null/$PROJECT_NAME.git"
    else
        REPO_URL="https://github.com/Oala-null/$PROJECT_NAME.git"
    fi

    # 添加远程仓库
    print_info "添加远程仓库..."
    git remote add origin "$REPO_URL"
    print_success "远程仓库已添加"

    # 创建 .gitignore (如果存在则跳过)
    if [ ! -f ".gitignore" ]; then
        print_info "创建 .gitignore..."
        cp .gitignore.template .gitignore 2>/dev/null || echo "# .gitignore" > .gitignore
    fi

    # 添加所有文件
    print_info "添加项目文件..."
    git add -A

    # 提交
    print_info "提交代码..."
    git commit -m "🎉 Initial commit: JynHepta v4.0.2

- GraphRAG 知识图谱增强检索
- 14阶段临床路径可视化
- NER 实体识别
- Gnosis 全局搜索
- 生产级系统架构

详情见 README.md
"

    # 推送
    echo ""
    print_info "推送到GitHub..."
    echo "这可能需要几分钟（取决于网络）"
    echo ""

    git push -u origin main

    if [ $? -eq 0 ]; then
        echo ""
        print_success "🎉 推送成功！"
        echo ""
        echo "GitHub仓库地址:"
        echo "   https://github.com/Oala-null/$PROJECT_NAME"
        echo ""
        echo "下一步操作："
        echo "   1. 查看仓库: https://github.com/Oala-null/$PROJECT_NAME"
        echo "   2. 设置GitHub Pages (可选): Settings > Pages"
        echo "   3. 邀请协作者: Settings > Manage access"
        echo "   4. 查看提交历史: git log --oneline"
        echo ""
    else
        echo ""
        print_error "推送失败！"
        echo ""
        echo "可能原因："
        echo "   1. Token无效或权限不足"
        echo "   2. 网络连接问题"
        echo "   3. 远程仓库URL错误"
        echo ""
        echo "解决方法："
        echo "   1. 检查Token: https://github.com/settings/tokens"
        echo "   2. 检查网络连接"
        echo "   3. 手动推送: git push -u origin main"
        echo ""
    fi
}

# 运行
main "$@"
