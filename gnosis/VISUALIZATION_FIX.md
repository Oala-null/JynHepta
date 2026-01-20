# 🎨 可视化修复说明

## 问题
原始的 `j66252_knowledge_graph.html` 文件虽然有 57KB，但是**不包含实际的图谱数据**，导致打开后什么都看不见。

**原因**: Pyvis 的 `save_graph()` 方法有时不会正确保存节点和边数据到 HTML 文件中。

---

## ✅ 解决方案

已生成新的可视化文件，**数据已内嵌在 HTML 中**：

### 📁 可用的可视化文件

| 文件 | 状态 | 说明 |
|------|------|------|
| `j66252_knowledge_graph.html` | ❌ 损坏 | Pyvis 生成，无数据（57KB） |
| `j66252_knowledge_graph_WORKING.html` | ✅ **可用** | 手动生成，数据内嵌（28KB） |
| `j66252_knowledge_graph_MANUAL.html` | ✅ 可用 | 从 JSON 动态加载（4KB） |

---

## 🚀 如何查看知识图谱

### 方法 1: 打开修复后的 HTML（推荐）

```bash
# Windows WSL 路径
file:///home/oala/ProjectShi_RAG/JynHepta/gnosis/output/j66252_knowledge_graph_WORKING.html
```

或在 WSL 中：
```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis/output
explorer.exe j66252_knowledge_graph_WORKING.html
```

### 方法 2: 使用 HTTP 服务器

```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis/output
python3 -m http.server 8080

# 然后在浏览器打开:
# http://localhost:8080/j66252_knowledge_graph_WORKING.html
# 或
# http://localhost:8080/j66252_knowledge_graph_MANUAL.html
```

---

## 📊 预期效果

打开文件后，你会看到：

### 顶部信息栏
```
🧠 Gnosis 知识图谱 - 患者 J66252
节点: 162 | 边: 47
💡 拖拽节点、滚轮缩放、悬停查看详情
```

### 可视化图谱

**节点颜色和形状**:
- 🔴 红色方框 (15个) = 手术/操作 (PROCEDURE)
- 🔵 青色圆点 (27个) = 概念/动作 (CONCEPT)
- 🟣 紫色菱形 (1个) = 药物 (DRUG)
- 🟢 绿色三角 (1个) = 解剖部位 (ANATOMY)
- 🔵 蓝色椭圆 (1个) = 耗材 (MATERIAL)
- 🟡 橙色星形 (117个) = 费用项目 (FEE_ITEM)

**关系类型** (47条边):
- IS_A (7): 分类关系
- REQUIRES (21): 需要关系
- HAS_PART (6): 包含关系
- POSSIBLE_MATCH (6): 可能匹配（费用↔实体）
- 其他 (7): 咨询、理解、决定等

### 交互功能
- ✅ 拖拽节点移动位置
- ✅ 滚轮缩放图谱
- ✅ 悬停查看节点/边详情
- ✅ 右侧面板调整物理引擎参数
- ✅ 导航按钮（放大/缩小/适应屏幕）

---

## 🔍 两个文件的区别

### `j66252_knowledge_graph_WORKING.html`
- **数据**: 内嵌在 HTML 中（独立文件）
- **加载**: 立即显示，无需额外请求
- **大小**: 28KB
- **优点**: 更快，可离线使用
- **推荐**: ⭐⭐⭐⭐⭐

### `j66252_knowledge_graph_MANUAL.html`
- **数据**: 从 `knowledge_schema.json` 动态加载
- **加载**: 需要 HTTP 服务器（CORS 限制）
- **大小**: 4KB
- **优点**: 更灵活，数据和展示分离
- **推荐**: ⭐⭐⭐

---

## 📈 当前图谱统计

```
总节点数: 162
总边数: 47

节点类型分布:
  概念/动作    :  27
  费用项目     : 117
  手术/操作    :  15
  药物         :   1
  解剖部位     :   1
  耗材         :   1

关系类型分布:
  需要         :  21
  分类         :   7
  包含         :   6
  可能匹配     :   6
  其他         :   7
```

---

## ⚠️ 为什么边数较少？

边数 (47) 相对于节点数 (162) 较少，主要原因：

1. **费用节点孤立**: 117 个费用项目中，只有 6 个通过 `POSSIBLE_MATCH` 关系连接到临床实体
2. **LLM 提取有限**: 只处理了前 3 个手术记录，提取了约 40 个三元组
3. **字符串匹配保守**: `_is_similar()` 阈值设为 0.5，匹配较严格

### 改进方向

如果想增加连接：
1. **降低匹配阈值**: 在 Notebook 中修改 `threshold=0.5` → `threshold=0.3`
2. **处理更多文书**: 修改 `surgery_notes[:3]` → `surgery_notes[:10]`
3. **优化 LLM Prompt**: 提升三元组提取准确率
4. **添加规则匹配**: 补充 LLM 提取的遗漏

---

## 🛠️ 如何修复 Notebook

如果你想让 Notebook 生成正确的 HTML，修改 Cell 14：

```python
# 在 visualize_knowledge_graph() 函数中
# 修改保存方式:

# OLD (有问题)
net.save_graph(output_path)

# NEW (正确)
html_str = net.generate_html()
with open(output_path, 'w', encoding='utf-8') as f:
    f.write(html_str)
```

---

## ✅ 验证清单

打开 `j66252_knowledge_graph_WORKING.html` 后确认：

- [ ] 看到顶部信息栏（节点: 162 | 边: 47）
- [ ] 看到彩色的节点（橙色星形最多）
- [ ] 看到连接线（箭头指向）
- [ ] 可以拖拽节点
- [ ] 可以滚轮缩放
- [ ] 悬停在节点上显示详情
- [ ] 右侧有物理引擎控制面板

---

## 🎯 示例节点和关系

你应该能看到这些典型的连接：

```
[手术] ──REQUIRES──> [手术方式确认]
[手术] ──REQUIRES──> [手术知情同意]
[手术] ──REQUIRES──> [麻醉知情同意]

[浅层组织手术] ──IS_A──> [手术]
[深部组织手术] ──IS_A──> [手术]

[某个手术] ··POSSIBLE_MATCH··> [某个费用项目]
```

---

**最后更新**: 2025-12-05 18:20
**状态**: ✅ 可视化已修复
**推荐文件**: `j66252_knowledge_graph_WORKING.html`
