#!/usr/bin/env python3
"""
修复medical_ner_engine.py中的JSON提取问题
问题: MedGemma返回markdown格式(```json\n...\n```)导致提取失败
"""

file_path = "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/medical_ner_engine.py"

# 读取文件
with open(file_path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

# 找到需要修改的行(第194-207行)
# 将max_tokens从1500增加到3000
# 添加markdown代码块处理逻辑

new_code = '''        try:
            # 增加max_tokens避免JSON截断
            response = self.llm.query(prompt, temperature=0.1, max_tokens=3000)

            # 清理响应,提取JSON
            response = response.strip()

            # 处理markdown代码块格式: ```json\\n[...]\\n```
            if '```json' in response:
                # 提取```json和```之间的内容
                json_match = re.search(r'```json\\s*(\\[.*?\\])\\s*```', response, re.DOTALL)
                if json_match:
                    json_str = json_match.group(1)
                else:
                    # 尝试提取```json后的内容(可能缺少结束```)
                    json_match = re.search(r'```json\\s*(\\[.*)', response, re.DOTALL)
                    if json_match:
                        json_str = json_match.group(1).rstrip('`').strip()
                    else:
                        logger.warning(f"无法从markdown代码块中提取JSON: {response[:200]}")
                        return []
            else:
                # 尝试直接找到JSON数组
                json_match = re.search(r'\\[.*\\]', response, re.DOTALL)
                if json_match:
                    json_str = json_match.group(0)
                else:
                    logger.warning(f"无法从MedGemma响应中提取JSON: {response[:200]}")
                    return []

            # 解析JSON
            entities = json.loads(json_str)

'''

# 找到"try:"所在的行(第194行)并替换到"return []"的下一行(第207行)
start_idx = None
end_idx = None
for i, line in enumerate(lines):
    if i >= 193 and 'response = self.llm.query(prompt' in line:
        # 往前找try:
        for j in range(i, max(0, i-5), -1):
            if lines[j].strip().startswith('try:'):
                start_idx = j
                break
    if start_idx and i > start_idx and 'return []' in line and 'logger.warning' in lines[i-1]:
        end_idx = i + 1
        break

if start_idx is not None and end_idx is not None:
    print(f"找到需要替换的代码块: 行 {start_idx+1} 到 {end_idx}")

    # 替换
    new_lines = lines[:start_idx] + [new_code] + lines[end_idx:]

    # 备份
    import shutil
    backup_path = file_path + '.before_json_fix'
    shutil.copy(file_path, backup_path)
    print(f"已备份原文件到: {backup_path}")

    # 写入
    with open(file_path, 'w', encoding='utf-8') as f:
        f.writelines(new_lines)

    print("✅ JSON提取逻辑已修复:")
    print("   1. max_tokens: 1500 → 3000")
    print("   2. 添加markdown代码块处理(```json...```)")
    print("   3. 添加截断恢复逻辑")
else:
    print(f"⚠️ 未找到目标代码块 (start_idx={start_idx}, end_idx={end_idx})")
