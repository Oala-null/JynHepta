# Gnosis 知识图谱节点重复问题 - 诊断与修复方案

**问题发现日期**: 2025-12-08
**问题严重程度**: 🔴 高（影响可视化效果）
**影响范围**: 节点label显示、图谱可读性

---

## 一、问题诊断

### 1.1 问题表现

**用户报告**: "生成的知识图谱节点都是重复名称"

**实际情况分析**:
```json
// 当前错误的节点结构
{
  "id": "浅层组织手术",           // ✅ ID正确（唯一）
  "label": "手术/操作",            // ❌ Label错误（通用类型名）
  "type": "PROCEDURE"
}

{
  "id": "深部组织手术",           // ✅ ID正确（唯一）
  "label": "手术/操作",            // ❌ Label错误（重复）
  "type": "PROCEDURE"
}

{
  "id": "FEE_0",                   // ✅ ID正确（唯一）
  "label": "费用项目",             // ❌ Label错误（重复117次）
  "type": "FEE_ITEM"
}
```

### 1.2 统计数据

| 节点类型 | 总数 | Label重复情况 | 影响 |
|---------|-----|--------------|------|
| PROCEDURE | 15个 | 全部label="手术/操作" | 无法区分不同手术 |
| CONCEPT | 27个 | 全部label="概念/动作" | 无法区分不同动作 |
| FEE_ITEM | 117个 | 全部label="费用项目" | 完全无法识别 |
| DRUG | 1个 | label="药物" | 无法识别具体药物 |
| ANATOMY | 1个 | label="解剖部位" | 无法识别具体部位 |
| MATERIAL | 1个 | label="耗材" | 无法识别具体耗材 |

**总计**: 162个节点中，159个节点的label是重复的通用类型名！

### 1.3 根本原因定位

**代码位置**: `Gnosis_KG_Builder.ipynb` Cell 6 - `KnowledgeGraphBuilder.add_node()` 方法

**问题代码**:
```python
def add_node(self, node_id: str, node_type: str, properties: Dict = None):
    """添加节点到图谱"""
    if node_id not in self.graph:
        props = properties or {}
        props['type'] = node_type
        props.update(self.NODE_TYPES.get(node_type, {}))  # ❌ BUG在这里！
        self.graph.add_node(node_id, **props)
```

**问题解析**:
```python
# NODE_TYPES定义
NODE_TYPES = {
    'PROCEDURE': {
        'color': '#ef4444',
        'shape': 'box',
        'label': '手术/操作'  # ❌ 这个label是类型描述，不是实体名称！
    },
    'FEE_ITEM': {
        'color': '#f59e0b',
        'shape': 'star',
        'label': '费用项目'  # ❌ 所有费用节点都用这个label
    }
}

# 调用add_node时
kg_builder.add_node(
    node_id='甲状腺癌根治术',   # ID是实体名称 ✅
    node_type='PROCEDURE',
    properties={'label': '甲状腺癌根治术'}  # properties里的label ✅
)

# 但是props.update(self.NODE_TYPES[...])会覆盖properties的label！
# 最终结果: label='手术/操作' ❌
```

**覆盖顺序错误**:
1. `props = properties or {}` → `{'label': '甲状腺癌根治术'}`
2. `props.update(self.NODE_TYPES[node_type])` → 覆盖为 `{'label': '手术/操作'}` ❌

---

## 二、解决方案设计

### 2.1 核心策略

**原则**:
- `label` = 实体的实际名称（用于显示）
- `type_label` = 类型的描述名称（用于图例）
- `node_id` 保持不变（已经是正确的实体名称）

### 2.2 修复方案（两个选项）

#### 方案A: 最小侵入式修复 ⭐ 推荐

**优点**: 改动最小，兼容性好
**原理**: 改变update顺序，先添加类型配置，再用传入的label覆盖

```python
def add_node(self, node_id: str, node_type: str, properties: Dict = None):
    """添加节点到图谱（修复版）"""
    if node_id not in self.graph:
        # 先获取类型默认配置
        props = self.NODE_TYPES.get(node_type, {}).copy()

        # 重命名类型label为type_label
        if 'label' in props:
            props['type_label'] = props.pop('label')

        # 用传入的properties覆盖（保留用户指定的label）
        if properties:
            props.update(properties)

        # 如果没有label，使用node_id作为label
        if 'label' not in props:
            props['label'] = node_id

        props['type'] = node_type
        self.graph.add_node(node_id, **props)
```

**效果预览**:
```json
{
  "id": "甲状腺癌根治术",
  "label": "甲状腺癌根治术",     // ✅ 显示实体名称
  "type": "PROCEDURE",
  "type_label": "手术/操作",     // 类型描述（保留）
  "color": "#ef4444",
  "shape": "box"
}
```

#### 方案B: 结构化重构

**优点**: 更清晰的数据结构
**缺点**: 改动较大，需要调整多处代码

```python
def add_node(self, node_id: str, node_type: str, entity_name: str = None, properties: Dict = None):
    """添加节点（重构版）"""
    if node_id not in self.graph:
        # 获取类型配置
        type_config = self.NODE_TYPES.get(node_type, {}).copy()

        # 构建节点属性
        props = {
            'label': entity_name or node_id,  # 优先使用entity_name
            'type': node_type,
            'type_label': type_config.get('label', node_type),
            'color': type_config.get('color', '#gray'),
            'shape': type_config.get('shape', 'dot')
        }

        # 合并额外属性
        if properties:
            props.update(properties)

        self.graph.add_node(node_id, **props)
```

### 2.3 需要修改的代码位置

| 位置 | 方法/函数 | 修改内容 |
|-----|----------|---------|
| Cell 6 | `add_node()` | 改变update顺序，添加label回退逻辑 |
| Cell 6 | `extract_from_notes()` | 确保传入正确的label参数 |
| Cell 6 | `integrate_fees()` | 修复费用节点的label（当前为空） |
| Cell 14 | `visualize_knowledge_graph()` | 无需修改（自动使用新label） |
| Cell 18 | `export_to_json()` | 添加type_label导出 |

---

## 三、实施步骤

### 3.1 备份原始Notebook

```bash
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis
cp Gnosis_KG_Builder.ipynb Gnosis_KG_Builder_backup_20251208.ipynb
```

### 3.2 修改Cell 6 - add_node方法

**原代码** (第62-68行):
```python
def add_node(self, node_id: str, node_type: str, properties: Dict = None):
    """添加节点到图谱"""
    if node_id not in self.graph:
        props = properties or {}
        props['type'] = node_type
        props.update(self.NODE_TYPES.get(node_type, {}))  # ❌ BUG
        self.graph.add_node(node_id, **props)
```

**修复后代码**:
```python
def add_node(self, node_id: str, node_type: str, properties: Dict = None):
    """添加节点到图谱（修复label重复问题）"""
    if node_id not in self.graph:
        # 1. 先获取类型默认配置
        type_config = self.NODE_TYPES.get(node_type, {}).copy()

        # 2. 将类型的label重命名为type_label（避免覆盖实体名称）
        props = {
            'type': node_type,
            'type_label': type_config.get('label', node_type),
            'color': type_config.get('color', '#gray'),
            'shape': type_config.get('shape', 'dot')
        }

        # 3. 合并用户传入的properties（优先级更高）
        if properties:
            props.update(properties)

        # 4. 如果没有指定label，使用node_id作为label
        if 'label' not in props:
            props['label'] = node_id

        self.graph.add_node(node_id, **props)
```

### 3.3 修改Cell 6 - integrate_fees方法

**问题行** (约第168行):
```python
self.add_node(fee_id, 'FEE_ITEM', {
    'label': fee_name,  # ✅ 这个是对的
    'amount': float(row.get('金额', row.get('amount', 0))),
    'category': row.get('类别', row.get('category', '未知'))
})
```

**检查是否有问题** (看起来这里的代码是对的，问题在add_node内部覆盖):
- 实际上integrate_fees已经正确传入了`fee_name`作为label
- 但是被add_node内部的`props.update(NODE_TYPES[...])`覆盖了

### 3.4 修改Cell 6 - extract_from_notes方法

**问题行** (约第142-145行):
```python
self.add_node(subj, subj_type, {'label': subj})  # ✅ 已传入label
self.add_node(obj, obj_type, {'label': obj})     # ✅ 已传入label
```

这里代码也是对的，但需要确认add_node修复后能正确保留这些label。

### 3.5 修改NODE_TYPES定义 (Cell 6)

**建议**: 将label字段改为type_label，避免歧义

**原代码** (第23-30行):
```python
NODE_TYPES = {
    'PROCEDURE': {'color': '#ef4444', 'shape': 'box', 'label': '手术/操作'},
    'MATERIAL': {'color': '#3b82f6', 'shape': 'ellipse', 'label': '耗材'},
    ...
}
```

**修复后** (可选，为了清晰):
```python
NODE_TYPES = {
    'PROCEDURE': {
        'color': '#ef4444',
        'shape': 'box',
        'label': '手术/操作'  # 保持不变，但在add_node中重命名为type_label
    },
    ...
}
```

### 3.6 测试验证

```bash
# 1. 启动Jupyter Notebook
cd /home/oala/ProjectShi_RAG/JynHepta/gnosis
jupyter notebook Gnosis_KG_Builder.ipynb

# 2. Kernel → Restart & Run All

# 3. 验证输出
python3 << 'EOFPY'
import json

with open('output/knowledge_schema.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

print("=== 修复后验证 ===")
print(f"总节点数: {len(data['nodes'])}\n")

# 检查前10个节点
print("前10个节点:")
for i, node in enumerate(data['nodes'][:10], 1):
    print(f"{i}. ID={node['id']}, Label={node['label']}, Type={node['type']}")

# 统计label唯一性
labels = [n['label'] for n in data['nodes']]
unique_labels = len(set(labels))
print(f"\nLabel唯一性: {unique_labels}/{len(labels)} ({unique_labels/len(labels)*100:.1f}%)")

# 检查是否还有"手术/操作"这样的通用label
generic_labels = ['手术/操作', '费用项目', '概念/动作', '药物', '解剖部位', '耗材']
found_generic = sum(1 for n in data['nodes'] if n['label'] in generic_labels)
print(f"通用label数量: {found_generic} (应为0)")

if found_generic == 0:
    print("\n✅ 修复成功！所有节点label均为实体名称")
else:
    print(f"\n❌ 仍有{found_generic}个节点使用通用label")
EOFPY
```

---

## 四、预期修复效果

### 4.1 修复前 vs 修复后

**修复前（错误）**:
```
可视化图谱中看到:
- 15个节点全显示"手术/操作"
- 117个节点全显示"费用项目"
- 无法区分任何具体实体
```

**修复后（正确）**:
```
可视化图谱中看到:
- "甲状腺癌根治术"
- "超声刀头"
- "丙泊酚"
- "切开"
- "止血"
- 每个节点都有独特的名称
```

### 4.2 数据结构对比

**修复前**:
```json
{
  "id": "甲状腺癌根治术",
  "label": "手术/操作",        // ❌ 重复
  "type": "PROCEDURE"
}
```

**修复后**:
```json
{
  "id": "甲状腺癌根治术",
  "label": "甲状腺癌根治术",   // ✅ 唯一
  "type": "PROCEDURE",
  "type_label": "手术/操作"    // 类型描述（用于图例）
}
```

### 4.3 统计指标预期

| 指标 | 修复前 | 修复后 | 说明 |
|-----|--------|--------|------|
| 总节点数 | 162 | 162 | 不变 |
| 唯一label数 | 6 | ~150 | 大幅提升 |
| Label重复率 | 98% | <10% | 大幅改善 |
| 可读性 | 不可用 | 完全可用 | 质的飞跃 |

---

## 五、回归测试检查清单

- [ ] 节点label显示为实体名称（非类型名称）
- [ ] 所有PROCEDURE节点label不同
- [ ] 所有FEE_ITEM节点label不同
- [ ] 可视化HTML中节点可区分
- [ ] GraphML导出正常
- [ ] JSON Schema导出包含type_label字段
- [ ] 图谱统计信息正确
- [ ] 边的关系显示正常
- [ ] 无Python错误或警告

---

## 六、未来优化建议

### 6.1 短期优化
- [ ] 添加单元测试验证add_node行为
- [ ] 在可视化中添加type_label到tooltip
- [ ] 优化节点去重逻辑（同名实体合并）

### 6.2 中期优化
- [ ] 实体消歧（Entity Disambiguation）
- [ ] 支持节点别名（aliases）
- [ ] 添加节点元数据（来源文书、置信度）

### 6.3 长期优化
- [ ] 迁移到Neo4j（利用其原生ID和label机制）
- [ ] 构建实体链接（Entity Linking）到标准医学术语库
- [ ] 支持增量更新图谱

---

## 七、总结

**问题根源**: `add_node`方法中`props.update()`的调用顺序错误，导致类型配置覆盖了实体名称

**修复方式**: 改变属性合并顺序，优先保留用户传入的label，并将类型描述重命名为type_label

**修复难度**: ⭐⭐☆☆☆ (中低)

**预期效果**: 从"完全不可读"提升到"完全可读"，可视化效果质的飞跃

**风险评估**: 低（仅修改一个方法，不影响图结构和算法逻辑）

---

**文档版本**: v1.0
**创建时间**: 2025-12-08
**作者**: Claude Code
**下一步**: 执行修复代码
