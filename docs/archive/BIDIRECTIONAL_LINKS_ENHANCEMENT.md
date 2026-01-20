# 双向链接增强功能说明 (v3.0.1)

**发布日期**: 2025-12-05
**功能**: Auditor视图 ↔️ 消费套餐视图 双向链接
**需求**: 从Auditor视图的消费项目能够反向跳转到消费套餐视图中相应的上下文块

---

## 📋 功能概述

**v3.0.1 新增功能**: 完整的双向链接系统

### 现有功能（保留）
- ✅ **临床医师视图 → Auditor视图**: 点击文书中的Magic Links跳转到消费时间树
- ✅ **Auditor视图 → 临床医师视图**: 点击消费项目跳转到文书中的实体文本高亮

### 新增功能（v3.0.1）
- 🆕 **Auditor视图 → 消费套餐视图**: 点击消费项目跳转到关联的上下文消费束
- 🆕 **自动滚动定位**: 跳转后自动滚动到相应位置并高亮显示
- 🆕 **多上下文块支持**: 一个消费项目可关联多个上下文块，全部高亮

---

## 🔧 技术实现

### 后端修改（jynhepta_assembler.py）

#### 1. 新增方法：`_add_bundle_refs_to_consumption`

**位置**: `backend/jynhepta/jynhepta_assembler.py:1088`

**功能**: 为消费时间树中的每个事件添加 `bundle_refs` 字段

```python
def _add_bundle_refs_to_consumption(
    self,
    consumption_events: List[Dict[str, Any]],
    context_bundles: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    v3.0.1 为消费项目添加bundle_refs（反向链接到context_bundles）

    构建映射: fee_index → [bundle_id1, bundle_id2, ...]
    """
```

**数据结构**:
```python
# 输入: consumption_events
[
    {'fee_index': 0, 'consumption_item': '甲状腺癌根治术', ...},
    {'fee_index': 1, 'consumption_item': '超声刀', ...},
]

# 输入: context_bundles
[
    {
        'context_id': 'ctx_0',
        'consumption_bundle': [
            {'fee_index': 0, 'item_name': '甲状腺癌根治术'},
            {'fee_index': 1, 'item_name': '超声刀'}
        ]
    }
]

# 输出: consumption_events (添加bundle_refs)
[
    {'fee_index': 0, 'bundle_refs': ['ctx_0'], ...},
    {'fee_index': 1, 'bundle_refs': ['ctx_0'], ...},
]
```

#### 2. 集成到主流程

**位置**: `backend/jynhepta/jynhepta_assembler.py:207-213`

```python
# v3.0.1 新增：为consumption_timeline添加bundle_refs（反向链接到context_bundles）
if 'consumption_timeline' in output and 'events' in output['consumption_timeline']:
    output['consumption_timeline']['events'] = self._add_bundle_refs_to_consumption(
        output['consumption_timeline']['events'],
        context_bundles
    )
    logger.info("v3.0.1 消费时间树已添加bundle_refs反向链接")
```

---

### 前端修改（JynHepta_Viewer.html）

#### 1. 为上下文块添加唯一标识

**位置**: `frontend/JynHepta_Viewer.html:1156`

**修改前**:
```html
<div class="context-card">
```

**修改后**:
```html
<div class="context-card" id="${context.context_id}" data-bundle-id="${context.context_id}">
```

**用途**: 支持通过 `querySelector` 快速定位到特定上下文块

---

#### 2. 新增CSS样式：上下文块高亮

**位置**: `frontend/JynHepta_Viewer.html:315-331`

```css
/* 上下文块高亮样式（反向跳转时） */
.context-card-highlight {
    border-color: #facc15 !important;
    background: #fefce8 !important;
    box-shadow: 0 0 0 4px rgba(250, 204, 21, 0.3) !important;
    animation: bundle-highlight-pulse 1.5s ease-in-out 2;
}

@keyframes bundle-highlight-pulse {
    0%, 100% {
        box-shadow: 0 0 0 4px rgba(250, 204, 21, 0.3);
        transform: scale(1);
    }
    50% {
        box-shadow: 0 0 0 8px rgba(250, 204, 21, 0.5);
        transform: scale(1.01);
    }
}
```

**效果**:
- 黄色边框和背景
- 脉冲动画（2次循环）
- 轻微放大效果

---

#### 3. Auditor视图渲染逻辑更新

**位置**: `frontend/JynHepta_Viewer.html:1286-1299`

**修改前**:
```javascript
const hasEntityRefs = event.entity_refs && event.entity_refs.length > 0;
const consumptionItemHtml = hasEntityRefs
    ? `<span class="event-name-link" onclick="jumpToEntityInNotes(...)">`
    : (event.consumption_item || event.event_name);
```

**修改后**:
```javascript
// 双向跳转：优先使用bundle_refs（跳转到消费套餐视图），其次使用entity_refs（跳转到临床医师视图）
const hasBundleRefs = event.bundle_refs && event.bundle_refs.length > 0;
const hasEntityRefs = event.entity_refs && event.entity_refs.length > 0;

let consumptionItemHtml;
if (hasBundleRefs) {
    // v3.0.1: 跳转到消费套餐视图的关联上下文块
    consumptionItemHtml = `<span class="event-name-link" onclick="jumpToBundleInView(${JSON.stringify(event.bundle_refs)})" title="点击跳转到消费套餐视图 (${event.bundle_refs.length}个关联上下文)">${event.consumption_item || event.event_name}</span>`;
} else if (hasEntityRefs) {
    // v1.1: 跳转到临床医师视图的关联实体
    consumptionItemHtml = `<span class="event-name-link" onclick="jumpToEntityInNotes(${JSON.stringify(event.entity_refs)})" title="点击跳转到关联文书 (${event.entity_refs.length}个实体)">${event.consumption_item || event.event_name}</span>`;
} else {
    consumptionItemHtml = event.consumption_item || event.event_name;
}
```

**优先级**:
1. 优先使用 `bundle_refs` → 跳转到消费套餐视图
2. 降级使用 `entity_refs` → 跳转到临床医师视图
3. 无链接 → 显示普通文本

---

#### 4. 新增函数：`jumpToBundleInView`

**位置**: `frontend/JynHepta_Viewer.html:1584-1630`

```javascript
// v3.0.1 新增：从Auditor视图跳转到消费套餐视图并定位到特定bundle
function jumpToBundleInView(bundleRefs) {
    if (!bundleRefs || bundleRefs.length === 0) {
        alert('该消费项目暂无关联的上下文块');
        return;
    }

    // 切换到消费套餐视图
    switchView('bundles');

    // 等待视图切换完成后滚动并高亮bundle
    setTimeout(() => {
        // 移除之前的高亮
        document.querySelectorAll('.context-card-highlight').forEach(el => {
            el.classList.remove('context-card-highlight');
        });

        // 定位到第一个关联的bundle
        const firstBundleId = bundleRefs[0];
        const targetBundle = document.querySelector(`[data-bundle-id="${firstBundleId}"]`);

        if (targetBundle) {
            // 高亮所有关联的bundles
            bundleRefs.forEach(bundleId => {
                const bundleElement = document.querySelector(`[data-bundle-id="${bundleId}"]`);
                if (bundleElement) {
                    bundleElement.classList.add('context-card-highlight');
                }
            });

            // 滚动到第一个bundle
            targetBundle.scrollIntoView({
                behavior: 'smooth',
                block: 'center'
            });

            // 3秒后移除高亮
            setTimeout(() => {
                document.querySelectorAll('.context-card-highlight').forEach(el => {
                    el.classList.remove('context-card-highlight');
                });
            }, 3000);
        } else {
            alert(`未找到上下文块: ${firstBundleId}\n\n提示: 请确保已加载包含context_bundles的v2.2或更高版本JSON文件`);
        }
    }, 300);
}
```

**功能流程**:
1. 验证 `bundleRefs` 非空
2. 切换到消费套餐视图
3. 等待300ms视图切换完成
4. 移除旧的高亮
5. 查找第一个目标bundle
6. 高亮所有关联的bundles
7. 滚动到第一个bundle（居中显示）
8. 3秒后自动移除高亮

---

#### 5. 改进视图切换函数

**位置**: `frontend/JynHepta_Viewer.html:1566-1582`

**修改前**: 仅通过点击tab切换

**修改后**: 支持代码调用

```javascript
// 视图切换（改进：支持代码调用）
function switchView(viewName) {
    // 更新tab状态
    document.querySelectorAll('.view-tab').forEach(t => {
        if (t.dataset.view === viewName) {
            t.classList.add('active');
        } else {
            t.classList.remove('active');
        }
    });

    // 切换视图
    document.querySelectorAll('.view').forEach(v => v.classList.remove('active'));
    const targetView = document.getElementById(viewName + 'View');
    if (targetView) {
        targetView.classList.add('active');
    }
}
```

---

## 🧪 测试验证

### 单元测试

**测试文件**: `test_bundle_refs.py`

**运行方法**:
```bash
cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
python3 /home/oala/ProjectShi_RAG/JynHepta/test_bundle_refs.py
```

**测试用例**:
- ✅ fee_index=0 → 关联到 ctx_0
- ✅ fee_index=1 → 关联到 ctx_0
- ✅ fee_index=2 → 关联到 ctx_2
- ✅ fee_index=3 → 关联到 ctx_1

**测试结果**: 所有断言通过 ✅

---

### 前端集成测试

**测试数据**: `test_bundle_refs_data.json`

**测试步骤**:
1. 在浏览器中打开 `frontend/JynHepta_Viewer.html`
2. 加载 `test_bundle_refs_data.json`
3. 切换到 **Auditor视图**
4. 点击消费项目名称（如"甲状腺癌根治术"）
5. 验证：
   - ✅ 自动切换到消费套餐视图
   - ✅ 滚动到相应的上下文块
   - ✅ 上下文块高亮（黄色边框+背景）
   - ✅ 3秒后高亮消失

---

## 📊 数据流图

```
用户操作: 点击Auditor视图中的消费项目
    ↓
前端: onClick → jumpToBundleInView(bundleRefs)
    ↓
前端: switchView('bundles') → 切换视图
    ↓
前端: querySelector('[data-bundle-id="ctx_0"]') → 查找目标
    ↓
前端: scrollIntoView({behavior: 'smooth', block: 'center'}) → 滚动定位
    ↓
前端: classList.add('context-card-highlight') → 高亮显示
    ↓
用户看到: 消费套餐视图中的上下文块高亮并居中显示
```

---

## 🎯 使用场景

### 场景1: 审计人员查看费用详情

**需求**: 审计人员在Auditor视图中发现一笔可疑费用"超声刀 ¥3500"，想查看该费用的临床依据。

**操作流程**:
1. 在Auditor视图中点击"超声刀"
2. 自动跳转到消费套餐视图
3. 看到"手术记录 > 手术过程"上下文块高亮
4. 阅读高亮的上下文："患者行甲状腺癌根治术，术中使用**超声刀**进行组织分离"
5. 验证费用的合理性

---

### 场景2: 多上下文块关联

**需求**: 某个消费项目在多个文书中被提及（如"病理检查"在手术记录和病理报告中都有）

**操作流程**:
1. 点击"病理检查"
2. 所有关联的上下文块同时高亮
3. 用户可以查看该项目在不同文书中的多个上下文

---

## 🔄 兼容性

### 向后兼容

**v3.0.1 JSON格式**:
```json
{
  "consumption_timeline": {
    "events": [
      {
        "fee_index": 0,
        "entity_refs": ["甲状腺癌根治术"],  // v1.1 字段（保留）
        "bundle_refs": ["ctx_0"]            // v3.0.1 新增字段
      }
    ]
  }
}
```

**降级策略**:
- 如果 `bundle_refs` 存在且非空 → 跳转到消费套餐视图
- 如果 `bundle_refs` 为空但 `entity_refs` 存在 → 跳转到临床医师视图（v1.1行为）
- 如果两者都为空 → 显示普通文本（无链接）

**旧版本JSON兼容性**:
- v2.2及更早版本的JSON文件缺少 `bundle_refs` 字段
- 前端会自动降级到 `entity_refs` 模式
- 不会报错，用户体验无损失

---

## 📝 版本对比

| 版本 | 功能 | 临床医师→Auditor | Auditor→临床医师 | Auditor→消费套餐 |
|------|------|------------------|------------------|------------------|
| v1.0 | 基础Magic Links | ✅ | ❌ | ❌ |
| v1.1 | entity_refs | ✅ | ✅ | ❌ |
| v2.2 | context_bundles | ✅ | ✅ | ❌ |
| v3.0.1 | bundle_refs | ✅ | ✅ | ✅ |

---

## 🚀 未来扩展

### 潜在改进
1. **反向链接统计**: 在消费套餐视图中显示每个bundle被多少个费用项目引用
2. **批量高亮**: 支持一次点击多个费用项目，查看它们的上下文分布
3. **时间轴过滤**: 在Auditor视图中按时间过滤，只显示特定时间段的费用
4. **关系可视化**: 使用图表展示费用项目与上下文块的关联关系

---

## 📚 相关文档

- **技术设计**: [CLAUDE.md](./CLAUDE.md) - v3.0.1 章节
- **发布说明**: [RELEASE_NOTES_v3.0.1.md](./RELEASE_NOTES_v3.0.1.md)
- **用户手册**: [前端可视化](./CLAUDE.md#前端可视化) 章节

---

**最后更新**: 2025-12-05
**作者**: Claude Code
**版本**: v3.0.1
