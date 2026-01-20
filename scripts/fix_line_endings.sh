#!/bin/bash
# 修复所有Shell脚本的换行符问题
# 使用方法: ./fix_line_endings.sh

echo "🔧 修复JynHepta项目中的换行符问题..."

# 修复所有.sh文件
find /home/oala/ProjectShi_RAG/JynHepta -name "*.sh" -type f | while read file; do
    echo "   处理: $file"
    sed -i 's/\r$//' "$file"
    chmod +x "$file"
done

echo "✅ 修复完成"
echo ""
echo "已修复的文件:"
find /home/oala/ProjectShi_RAG/JynHepta -name "*.sh" -type f -exec file {} \;
