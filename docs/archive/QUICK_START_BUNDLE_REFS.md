# 双向链接功能快速开始指南 (v3.0.1)

**功能**: 从Auditor视图点击消费项目 → 自动跳转到消费套餐视图并滚动定位 ✨

---

## 🚀 方法1: 使用测试数据（快速验证，30秒）

### 步骤1: 在浏览器中打开前端

```
file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html
```

### 步骤2: 加载测试JSON文件

1. 点击页面顶部的 **"📂 加载 JynHepta Analysis JSON"** 按钮
2. 选择测试文件:
   ```
   /home/oala/ProjectShi_RAG/JynHepta/test_bundle_refs_data.json
   ```

### 步骤3: 测试双向链接

1. 页面加载后，点击 **"📊 Auditor视图"** 标签
2. 在消费时间树表格中，找到以下消费项目（带下划线的蓝色链接）:
   - **甲状腺癌根治术** ¥4232.00
   - **超声刀** ¥3500.00
   - **丙泊酚** ¥150.00

3. **点击任一消费项目名称**

### 预期效果 ✅

- 自动切换到 **"📦 消费套餐视图"**
- 页面平滑滚动到相关的上下文块
- 上下文块**高亮显示**（黄色边框 + 浅黄色背景）
- 高亮有**脉冲动画**（2次循环）
- **3秒后**高亮自动消失

### 示例测试用例

| 点击的消费项目 | 跳转到的上下文块 | 预期看到的内容 |
|---------------|------------------|----------------|
| 甲状腺癌根治术 | ctx_0 (手术记录 > 手术过程) | "患者行**甲状腺癌根治术**，术中使用**超声刀**..." |
| 超声刀 | ctx_0 (手术记录 > 手术过程) | 同上 |
| 丙泊酚 | ctx_1 (麻醉记录 > 麻醉用药) | "静脉注射**丙泊酚**进行全身麻醉..." |

---

## 🏥 方法2: 使用真实患者数据（完整验证）

### 步骤1: 运行自动化脚本

```bash
bash /home/oala/ProjectShi_RAG/JynHepta/run_and_verify_bundle_refs.sh
```

**此脚本会自动完成以下步骤**:
1. ✅ 切换到正确的工作目录
2. ✅ 激活虚拟环境
3. ✅ 设置离线模式
4. ✅ 运行JynHepta分析（J66252患者）
5. ✅ 验证bundle_refs字段是否正确添加
6. ✅ 显示示例消费项目及其bundle_refs

**预计耗时**: 5-10分钟（取决于系统性能）

### 步骤2: 查看验证结果

脚本完成后，你会看到类似以下的输出:

```
==================================================
检查最新JSON文件的bundle_refs功能
==================================================

📄 文件: /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_20251205_XXXXXX.json
📅 生成时间: 2025-12-05 XX:XX:XX

🔍 检查 context_bundles 字段...
   ✅ context_bundles 存在: 15 个上下文块

🔍 检查 consumption_timeline.events 中的 bundle_refs...
   ✅ 总消费事件数: 117
   ✅ 包含bundle_refs的事件: 35 (30%)

📋 示例消费项目及其bundle_refs:
================================================================================

1. 甲状腺癌根治术
   • fee_index: 42
   • bundle_refs: ['ctx_5'] (1 个)
   • entity_refs: ['甲状腺癌根治术'] (1 个)
   → 可跳转到消费套餐视图 ✨ (v3.0.1)

2. 超声高频外科集成系统超声刀头
   • fee_index: 43
   • bundle_refs: ['ctx_5'] (1 个)
   • entity_refs: ['超声刀'] (1 个)
   → 可跳转到消费套餐视图 ✨ (v3.0.1)

...
================================================================================

🔍 验证 bundle_refs 的有效性...
   ✅ 所有bundle_refs都有效！

==================================================
✅ 检查完成！
==================================================
```

### 步骤3: 在浏览器中验证

1. 打开前端: `file:///home/oala/ProjectShi_RAG/JynHepta/frontend/JynHepta_Viewer.html`
2. 加载最新生成的JSON文件（脚本会显示完整路径）
3. 切换到Auditor视图
4. 点击任何带下划线的消费项目名称
5. 观察自动跳转和高亮效果

---

## 🔍 手动验证（可选）

### 检查最新JSON文件

```bash
# 查看最新生成的文件
LATEST_FILE=$(ls -t /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_*.json | head -1)
echo "最新文件: $LATEST_FILE"

# 检查bundle_refs字段
python3 -c "
import json
with open('$LATEST_FILE', 'r', encoding='utf-8') as f:
    data = json.load(f)

event = data['consumption_timeline']['events'][0]
print('第一个消费事件:')
print(f'  消费项目: {event[\"consumption_item\"]}')
print(f'  bundle_refs: {event.get(\"bundle_refs\", [])}')
print(f'  entity_refs: {event.get(\"entity_refs\", [])}')
"
```

### 手动运行验证脚本

```bash
bash /home/oala/ProjectShi_RAG/JynHepta/check_bundle_refs.sh
```

---

## 🎯 关键指标

### 成功标准

| 检查项 | 预期结果 | 实际验证 |
|--------|----------|----------|
| context_bundles存在 | ✅ 是 | 运行check_bundle_refs.sh查看 |
| bundle_refs字段存在 | ✅ 是 | 每个消费事件应有bundle_refs |
| bundle_refs覆盖率 | ✅ 25-40% | 取决于NER匹配质量 |
| 所有bundle_refs有效 | ✅ 是 | 引用的bundle_id必须存在 |
| 前端跳转功能 | ✅ 正常 | 点击后自动切换视图并滚动 |
| 高亮动画 | ✅ 正常 | 黄色边框+脉冲效果 |

### 典型数据分布（J66252患者）

```
患者: J66252 (甲状腺癌根治术)
总消费事件: ~117项
上下文块数: ~15个
带bundle_refs的事件: ~35项 (30%)
  - 手术相关: ~10项 → ctx_5 (手术记录 > 手术过程)
  - 麻醉相关: ~5项 → ctx_3 (麻醉记录 > 麻醉用药)
  - 病理相关: ~3项 → ctx_7 (手术记录 > 术后病理)
  - 其他: ~17项 → 分布在其他上下文块
```

---

## 🐛 故障排查

### 问题1: 点击消费项目没有反应

**可能原因**:
- JSON文件版本太旧（< v3.0.1）
- bundle_refs字段为空

**解决方案**:
```bash
# 检查JSON文件版本
python3 -c "
import json
with open('您的JSON文件路径', 'r') as f:
    data = json.load(f)
    print('版本:', data.get('project_version'))
    print('第一个事件的bundle_refs:', data['consumption_timeline']['events'][0].get('bundle_refs', '字段不存在'))
"

# 如果版本 < v3.0.1，重新运行分析
bash /home/oala/ProjectShi_RAG/JynHepta/run_and_verify_bundle_refs.sh
```

---

### 问题2: 跳转后找不到上下文块

**现象**: 弹出警告"未找到上下文块: ctx_X"

**可能原因**:
- bundle_refs引用了不存在的context_id
- context_bundles列表为空

**解决方案**:
```bash
# 验证bundle_refs的有效性
bash /home/oala/ProjectShi_RAG/JynHepta/check_bundle_refs.sh

# 查看无效引用
python3 -c "
import json
with open('您的JSON文件路径', 'r') as f:
    data = json.load(f)

bundles = data.get('context_bundles', [])
bundle_ids = set(b['context_id'] for b in bundles)

events = data['consumption_timeline']['events']
for e in events:
    for ref in e.get('bundle_refs', []):
        if ref not in bundle_ids:
            print(f'无效引用: {e[\"consumption_item\"]} -> {ref}')
"
```

---

### 问题3: 高亮效果不明显

**解决方案**: 检查浏览器是否支持CSS动画

```javascript
// 在浏览器控制台中运行
console.log('CSS动画支持:', CSS.supports('animation', 'bundle-highlight-pulse 1.5s ease-in-out'));
```

---

## 📚 技术细节

### 数据结构

**consumption_timeline.events[i]**:
```json
{
  "fee_index": 42,
  "consumption_item": "甲状腺癌根治术",
  "amount": 4232.0,
  "entity_refs": ["甲状腺癌根治术"],  // v1.1: 跳转到文书
  "bundle_refs": ["ctx_5"]            // v3.0.1: 跳转到消费套餐 ✨
}
```

**context_bundles[i]**:
```json
{
  "context_id": "ctx_5",
  "note_title": "手术记录",
  "section_subtitle": "手术过程",
  "consumption_bundle": [
    {"fee_index": 42, "item_name": "甲状腺癌根治术"},
    {"fee_index": 43, "item_name": "超声高频外科集成系统超声刀头"}
  ]
}
```

### 跳转优先级

```
点击消费项目
    ↓
检查 bundle_refs
    ├─ 有 → jumpToBundleInView(bundle_refs) → 消费套餐视图 ✨
    └─ 无 → 检查 entity_refs
            ├─ 有 → jumpToEntityInNotes(entity_refs) → 临床医师视图
            └─ 无 → 显示普通文本（无链接）
```

---

## 📞 获取帮助

如果遇到问题，请提供以下信息:

1. **JSON文件版本**: `data.project_version`
2. **是否有context_bundles**: `'context_bundles' in data`
3. **bundle_refs覆盖率**: 运行 `check_bundle_refs.sh` 的输出
4. **浏览器控制台错误**: 打开F12开发者工具查看

---

**最后更新**: 2025-12-05
**版本**: v3.0.1
**功能**: 双向链接增强（Auditor ↔️ 消费套餐）
