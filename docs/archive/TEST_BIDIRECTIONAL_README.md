# 双向跳转功能测试 - 快速开始

## 🚀 一键运行全量数据测试

```bash
bash /home/oala/ProjectShi_RAG/JynHepta/test_bidirectional_full_data.sh
```

**这个脚本会自动完成**:
- ✅ 检查环境 (工作目录、虚拟环境、数据库)
- ✅ 运行后端生成完整JSON (包含bidirectional支持)
- ✅ 验证关键字段 (magic_links, bundle_refs, entity_refs)
- ✅ 检查3条双向跳转路径的完整性
- ✅ 生成测试报告

**预计耗时**: 1-3分钟

---

## 📊 测试其他患者

```bash
# 患者 J40485
bash /home/oala/ProjectShi_RAG/JynHepta/test_bidirectional_full_data.sh J40485

# 患者 K03341
bash /home/oala/ProjectShi_RAG/JynHepta/test_bidirectional_full_data.sh K03341
```

---

## 🌐 前端手动测试

脚本运行完成后:

### 步骤1: 打开前端
```
file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html
```

### 步骤2: 加载JSON
脚本会显示最新JSON的路径,例如:
```
/home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_20251205_143045.json
```

### 步骤3: 测试双向跳转

**测试1: Auditor → 消费套餐**
1. 切换到 📊 Auditor视图
2. 找到蓝色链接的消费项目 (例: "甲状腺癌根治术")
3. 点击链接
4. ✅ 应自动跳转到 📦 消费套餐视图
5. ✅ 目标上下文块应有黄色高亮动画 (3秒)

**测试2: Auditor → 临床医师**
1. 在Auditor视图找到另一个蓝色链接 (例: "丙泊酚")
2. 点击链接
3. ✅ 应自动跳转到 🏥 临床医师视图
4. ✅ 实体文本应高亮 (3秒)

**测试3: 临床医师 → 消费套餐**
1. 切换到 🏥 临床医师视图
2. 找到蓝色高亮的实体 (例: "甲状腺癌根治术")
3. 点击实体
4. ✅ 应自动跳转到消费套餐视图并高亮

---

## 📋 预期输出示例

```
========================================
🚀 全量数据双向跳转功能测试
========================================

步骤1: 环境检查
✅ 工作目录存在
✅ 虚拟环境存在
✅ 患者数据库存在

步骤3: 运行全量数据生成
✅ 脚本执行成功 (耗时: 45秒)

步骤5: 验证Bidirectional关键字段

✅ 文书数量: 152
✅ Magic Links总数: 456
✅ 消费事件总数: 117
✅ 有bundle_refs的事件: 87/117 (74%)
✅ 有entity_refs的事件: 92/117 (78%)
✅ 上下文块数量: 45

============================================================
🔗 双向跳转路径完整性验证
============================================================
✅ 路径1 (Auditor → 消费套餐): 可用
✅ 路径2 (Auditor → 临床医师): 可用
✅ 路径3 (临床医师 → 消费套餐): 可用

============================================================
✅ 所有双向跳转路径验证通过!
============================================================
```

---

## 🐛 遇到问题?

### 浏览器开发者工具 (F12)
1. 打开Console标签,查看是否有JavaScript错误
2. 右键点击链接 → 检查元素,确认有 `data-bundle-refs` 属性

### 查看日志
```bash
# 后端执行日志
cat /tmp/jynhepta_bidirectional_test.log | tail -50

# 测试报告
cat /tmp/bidirectional_test_report_J66252_*.txt
```

### 详细调试
参考完整调试指南:
```
/home/oala/ProjectShi_RAG/JynHepta/DEBUG_BIDIRECTIONAL_JUMP.md
```

---

## 📚 完整文档

| 文档 | 说明 |
|------|------|
| `QUICK_TEST_COMMANDS.md` | 所有测试命令和一行版本 |
| `DEBUG_BIDIRECTIONAL_JUMP.md` | 详细调试指南 |
| `BIDIRECTIONAL_JUMP_FIX_SUMMARY.md` | 修复技术细节 |
| `CLAUDE.md` | JynHepta完整架构文档 |

---

**就这么简单! 运行脚本 → 打开前端 → 点击测试** 🎉
