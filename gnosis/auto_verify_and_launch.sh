#!/bin/bash
# JynHepta v3.1 自动验证并启动推理脚本

echo "=========================================="
echo "🔍 JynHepta v3.1 自动验证与启动"
echo "=========================================="

# 颜色定义
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 验证函数
verify_step() {
    local step_name="$1"
    local command="$2"

    echo -e "\n${YELLOW}[验证]${NC} $step_name"
    result=$(eval "$command" 2>&1)

    if [ $? -eq 0 ]; then
        echo -e "${GREEN}✅ 成功${NC}"
        echo "   $result"
        return 0
    else
        echo -e "${RED}❌ 失败${NC}"
        echo "   $result"
        return 1
    fi
}

# 步骤 1: 验证 PyTorch
echo ""
echo "==================== 步骤 1/5 ===================="
verify_step "PyTorch 版本" "ssh Administrator@192.168.31.196 'powershell.exe -Command \"python -c \\\"import torch; print(torch.__version__)\\\"\"'"

if [ $? -ne 0 ]; then
    echo -e "\n${RED}PyTorch 未正确安装，请等待安装完成${NC}"
    exit 1
fi

# 步骤 2: 验证 CUDA 可用性
echo ""
echo "==================== 步骤 2/5 ===================="
verify_step "CUDA 可用性" "ssh Administrator@192.168.31.196 'powershell.exe -Command \"python -c \\\"import torch; print('\''CUDA:'\'', torch.cuda.is_available())\\\"\"'"

if [ $? -ne 0 ]; then
    echo -e "\n${RED}CUDA 不可用，请检查 PyTorch 版本${NC}"
    exit 1
fi

# 步骤 3: 验证 GPU
echo ""
echo "==================== 步骤 3/5 ===================="
verify_step "GPU 信息" "ssh Administrator@192.168.31.196 'powershell.exe -Command \"python -c \\\"import torch; print(torch.cuda.get_device_name(0))\\\"\"'"

# 步骤 4: 验证 vLLM
echo ""
echo "==================== 步骤 4/5 ===================="
verify_step "vLLM 导入" "ssh Administrator@192.168.31.196 'powershell.exe -Command \"python -c \\\"import vllm; print(vllm.__version__)\\\"\"'"

if [ $? -ne 0 ]; then
    echo -e "\n${RED}vLLM 导入失败，请检查安装${NC}"
    exit 1
fi

# 步骤 5: 上传脚本
echo ""
echo "==================== 步骤 5/5 ===================="
echo -e "${YELLOW}[上传]${NC} 推理脚本到远程 Windows"

cat remote_runner_windows.py | ssh Administrator@192.168.31.196 'powershell.exe -Command "$input | Out-File -FilePath F:\gnosis_project\remote_runner_windows.py -Encoding UTF8"'

if [ $? -eq 0 ]; then
    echo -e "${GREEN}✅ 上传成功${NC}"
else
    echo -e "${RED}❌ 上传失败${NC}"
    exit 1
fi

# 验证上传
verify_step "脚本文件存在" "ssh Administrator@192.168.31.196 'powershell.exe -Command \"Test-Path F:\\gnosis_project\\remote_runner_windows.py\"'"

# 所有验证通过
echo ""
echo "=========================================="
echo -e "${GREEN}✅ 所有验证通过！${NC}"
echo "=========================================="

# 询问是否启动推理
echo ""
echo "准备启动推理。选择运行方式："
echo "1. 前台运行（可实时查看进度，不可关闭终端）"
echo "2. 后台运行（推荐，可关闭终端）"
echo "3. 暂不启动"
echo ""
read -p "请选择 (1/2/3): " choice

case $choice in
    1)
        echo ""
        echo -e "${YELLOW}🔄 前台启动推理...${NC}"
        ssh Administrator@192.168.31.196 'powershell.exe -Command "cd F:\gnosis_project; python remote_runner_windows.py"'
        ;;
    2)
        echo ""
        echo -e "${YELLOW}🔄 后台启动推理...${NC}"
        ssh Administrator@192.168.31.196 'powershell.exe -Command "cd F:\gnosis_project; Start-Process -NoNewWindow -RedirectStandardOutput inference.log -RedirectStandardError inference_error.log python -ArgumentList remote_runner_windows.py"'

        sleep 3

        echo ""
        echo -e "${GREEN}✅ 推理已在后台启动${NC}"
        echo ""
        echo "监控命令："
        echo "  ssh Administrator@192.168.31.196 'powershell.exe -Command \"Get-Content F:\\gnosis_project\\inference.log -Tail 30 -Wait\"'"
        echo ""
        echo "检查进程："
        echo "  ssh Administrator@192.168.31.196 'powershell.exe -Command \"Get-Process python\"'"
        ;;
    3)
        echo ""
        echo "推理未启动。手动启动命令："
        echo "  ssh Administrator@192.168.31.196 'powershell.exe -Command \"cd F:\\gnosis_project; python remote_runner_windows.py\"'"
        ;;
    *)
        echo -e "${RED}无效选择${NC}"
        exit 1
        ;;
esac

echo ""
echo "=========================================="
echo -e "${GREEN}✅ 完成${NC}"
echo "=========================================="
