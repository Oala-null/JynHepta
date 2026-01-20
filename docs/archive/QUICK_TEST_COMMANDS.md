# 双向跳转功能 - 快速测试命令

## 🚀 一键测试全量数据 (推荐)

### 测试患者 J66252 (默认)
```bash
bash /home/oala/ProjectShi_RAG/JynHepta/test_bidirectional_full_data.sh
```

### 测试其他患者
```bash
bash /home/oala/ProjectShi_RAG/JynHepta/test_bidirectional_full_data.sh J40485
bash /home/oala/ProjectShi_RAG/JynHepta/test_bidirectional_full_data.sh K03341
```

---

## ⚡ 一行命令版本 (高级用户)

### J66252患者完整测试
```bash
cd /home/oala/Medgemma_Again/nightingale/shi && source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate && export TRANSFORMERS_OFFLINE=1 && export HF_DATASETS_OFFLINE=1 && export HF_HUB_OFFLINE=1 && python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized --out /home/oala/ProjectShi_RAG/output && echo -e "\n✅ 生成完成! 最新JSON:\n$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json | head -1)"
```

### J40485患者测试
```bash
cd /home/oala/Medgemma_Again/nightingale/shi && source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate && export TRANSFORMERS_OFFLINE=1 && export HF_DATASETS_OFFLINE=1 && export HF_HUB_OFFLINE=1 && python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J40485 --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized --out /home/oala/ProjectShi_RAG/output && echo -e "\n✅ 生成完成! 最新JSON:\n$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J40485_*.json | head -1)"
```

---

## 📊 生成后验证 (运行在任意目录)

### 验证最新生成的JSON
```bash
python3 << 'EOF'
import json
import glob
import os

# 查找最新JSON
json_files = sorted(glob.glob('/home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json'),
                   key=os.path.getmtime, reverse=True)

if not json_files:
    print("❌ 未找到JSON文件")
    exit(1)

latest = json_files[0]
print(f"📄 最新JSON: {latest}")
print(f"   大小: {os.path.getsize(latest)/1024:.1f} KB")

with open(latest, 'r', encoding='utf-8') as f:
    data = json.load(f)

# 快速验证
notes = data.get('clinical_notes', {}).get('all_notes', [])
magic_links = sum(len(n.get('magic_links', [])) for n in notes)
events = data.get('consumption_timeline', {}).get('events', [])
bundle_refs = sum(1 for e in events if e.get('bundle_refs'))
entity_refs = sum(1 for e in events if e.get('entity_refs'))
bundles = len(data.get('context_bundles', []))

print(f"\n✅ 文书: {len(notes)}, Magic Links: {magic_links}")
print(f"✅ 事件: {len(events)}, Bundle Refs: {bundle_refs}, Entity Refs: {entity_refs}")
print(f"✅ 上下文块: {bundles}")

# 路径验证
path1 = bundle_refs > 0 and bundles > 0
path2 = entity_refs > 0 and len(notes) > 0
path3 = magic_links > 0 and bundles > 0

print(f"\n🔗 双向跳转路径:")
print(f"   {'✅' if path1 else '❌'} Auditor → 消费套餐")
print(f"   {'✅' if path2 else '❌'} Auditor → 临床医师")
print(f"   {'✅' if path3 else '❌'} 临床医师 → 消费套餐")

if path1 and path2 and path3:
    print(f"\n✅ 所有路径验证通过!")
else:
    print(f"\n⚠️  部分路径不可用")

print(f"\n📂 在前端加载此文件:")
print(f"   {latest}")
EOF
```

---

## 🌐 打开前端测试

### Windows WSL直接访问
```
file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html
```

### WSL命令行打开浏览器
```bash
wslview file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html
```

### 或启动本地服务器
```bash
cd /home/oala/ProjectShi_RAG/JynHepta/frontend && python3 -m http.server 8000
# 然后访问: http://localhost:8000/JynHepta_Viewer.html
```

---

## 🧪 测试脚本功能说明

`test_bidirectional_full_data.sh` 脚本会自动完成:

1. ✅ **环境检查**: 验证工作目录、虚拟环境、数据库
2. ✅ **运行后端**: 生成完整的JynHepta JSON (包含bidirectional支持)
3. ✅ **数据验证**: 自动检查magic_links、bundle_refs、entity_refs
4. ✅ **路径验证**: 验证3条双向跳转路径的完整性
5. ✅ **生成报告**: 保存详细的测试报告到 `/tmp/`
6. ✅ **前端指导**: 提供前端测试步骤

---

## 📋 脚本输出示例

```
========================================
🚀 全量数据双向跳转功能测试
========================================

ℹ️  测试患者: J66252
ℹ️  开始时间: 2025-12-05 14:30:00

========================================
步骤1: 环境检查
========================================
✅ 工作目录存在: /home/oala/Medgemma_Again/nightingale/shi
✅ 虚拟环境存在
✅ 患者数据库存在: .../db_normalized/J66252
✅ 主脚本存在

========================================
步骤2: 准备运行环境
========================================
✅ 切换到工作目录
✅ 激活虚拟环境
✅ 设置离线模式

========================================
步骤3: 运行全量数据生成
========================================
[后端运行日志...]
✅ 脚本执行成功 (耗时: 45秒)

========================================
步骤4: 验证生成的JSON文件
========================================
✅ 找到最新JSON: JynHepta_Analysis_J66252_20251205_143045.json
ℹ️  文件大小: 2.3M
ℹ️  生成时间: 2025-12-05 14:30:45

========================================
步骤5: 验证Bidirectional关键字段
========================================

✅ 文书数量: 152
✅ Magic Links总数: 456
   📄 手术记录: 23 links
      - 甲状腺癌根治术 (PROCEDURE) → 消费索引 [5]
      - 超声刀 (PROCEDURE) → 消费索引 [8]
   📄 麻醉记录: 15 links
      - 丙泊酚 (MEDICATION) → 消费索引 [12]
   ...

✅ 消费事件总数: 117
✅ 有bundle_refs的事件: 87/117 (74%)
✅ 有entity_refs的事件: 92/117 (78%)
   💰 甲状腺癌根治术: bundle_refs=['ctx_5'], entity_refs=['甲状腺癌根治术']
   💰 超声刀: bundle_refs=['ctx_5'], entity_refs=['超声刀']
   ...

✅ 上下文块数量: 45
   📦 ctx_0: 入院记录 (3项, ¥456.00)
   📦 ctx_1: 手术记录 (12项, ¥8234.00)
   ...

============================================================
🔗 双向跳转路径完整性验证
============================================================
✅ 路径1 (Auditor → 消费套餐): 可用
✅ 路径2 (Auditor → 临床医师): 可用
✅ 路径3 (临床医师 → 消费套餐): 可用

============================================================
✅ 所有双向跳转路径验证通过!
============================================================

========================================
🎉 测试完成总结
========================================

✅ 全量数据生成成功
✅ Bidirectional字段验证完成
✅ 测试报告已生成

下一步: 在浏览器中打开前端进行手动测试

快速访问链接:
file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html

测试完成时间: 2025-12-05 14:31:30
```

---

## 🔍 验证检查点

生成JSON后,在前端验证以下功能:

### ✅ Auditor视图检查
1. 切换到 📊 Auditor视图
2. 查看消费项目列表
3. **有bundle_refs的项目**: 应显示为蓝色链接,tooltip显示"跳转到消费套餐视图"
4. **有entity_refs的项目**: 应显示为蓝色链接,tooltip显示"跳转到关联文书"
5. **无refs的项目**: 显示为普通文本

### ✅ 临床医师视图检查
1. 切换到 🏥 临床医师视图
2. 查看文书内容
3. **有magic_links的实体**: 应高亮为蓝色,鼠标悬停显示tooltip
4. 点击实体,应跳转到消费套餐视图

### ✅ 消费套餐视图检查
1. 切换到 📦 消费套餐视图
2. 查看上下文块列表
3. 从Auditor跳转后,目标块应有**黄色高亮动画** (3秒)
4. 滚动位置应在视口中央

---

## 🐛 常见问题

### 问题1: "找不到患者数据库"
```bash
# 查看可用患者
ls /home/oala/Medgemma_Again/nightingale/shi/db_normalized | grep '^[JK]'
```

### 问题2: "虚拟环境激活失败"
```bash
# 手动激活虚拟环境
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
python3 --version  # 验证Python版本
```

### 问题3: "脚本执行超时"
```bash
# 使用timeout命令限制执行时间
timeout 600 bash test_bidirectional_full_data.sh  # 10分钟超时
```

### 问题4: "JSON文件未生成"
```bash
# 查看执行日志
cat /tmp/jynhepta_bidirectional_test.log | tail -50
```

---

## 📚 相关文档

- [调试指南](DEBUG_BIDIRECTIONAL_JUMP.md) - 浏览器调试步骤
- [修复总结](BIDIRECTIONAL_JUMP_FIX_SUMMARY.md) - 完整修复说明
- [项目文档](CLAUDE.md) - JynHepta完整架构

---

**推荐测试顺序**:

1. 先运行 `test_bidirectional_full_data.sh` 生成JSON
2. 查看脚本输出,确认所有验证通过
3. 在浏览器打开前端,加载生成的JSON
4. 按照上述检查点逐一测试双向跳转功能
5. 如遇问题,按F12打开开发者工具查看Console错误

**测试时长预估**: 全量数据生成约1-3分钟,验证约30秒,前端手动测试约2-5分钟。
