# JynHepta 综合修复计划

**日期**: 2025-11-17
**问题**: Auditor页面不显示 + 文书排序问题 + 需要整合v3.7的四源匹配逻辑

---

## 🐛 问题诊断

### 问题1: Auditor页面不显示
**症状**: 切换到Auditor视图时没有数据显示

**诊断结果**:
- ✅ JSON中consumption_timeline数据存在（18个事件，¥11,369.98）
- ✅ 前端renderAuditorView()函数存在
- ✅ 视图切换代码正确
- ❓ **可能原因**: 浏览器缓存或JavaScript错误

**解决方案**:
1. 清除浏览器缓存并重新加载
2. 检查浏览器Console是否有JavaScript错误
3. 使用Ctrl+Shift+R强制刷新

### 问题2: 文书时间排序问题
**症状**: 文书没有按照临床语义先后+时间戳排序

**诊断结果**:
- ❌ case_notes.csv中"事件时间"列为空（所有值都是空字符串）
- ❌ 当前排序仅基于"阶段"名称的硬编码顺序
- ❌ 缺少临床语义的时间顺序定义

**原始数据示例**:
```csv
住院号,事件时间,阶段,子阶段,内容,来源文件
J40485,,手术风险评估单,手术方式,手术方式：...,医保竞赛用数据_文书5.csv
J40485,,手术风险评估单,手术切口清洁程度,...,医保竞赛用数据_文书5.csv
```

**解决方案**:
1. 定义临床阶段的标准顺序（参考v3.7的13阶段定义）
2. 为每个阶段分配时间权重
3. 实现混合排序：临床阶段顺序 > 子阶段顺序 > 文书类型

### 问题3: 四源匹配逻辑需要改进
**症状**: J40485的event_map为空（标准清单匹配率0%）

**v3.7的四源匹配逻辑**:
```python
# v3.7使用13个临床阶段
stage_definitions = [
    (1, "术前评估与检查"),
    (2, "术前准备"),
    (3, "麻醉与手术"),
    (4, "术后即刻监护"),
    ...
]

# 每个阶段有四段式验证:
# 1. 指南要求 (guideline_requirements)
# 2. 标准清单 (standard_fees)
# 3. 实际费用 (actual_fees)
# 4. 文书证据 (note_evidence) ← v3.7新增
```

---

## 📋 修复方案

### 方案A: 快速修复（1-2小时）
**目标**: 解决Auditor显示和基础排序

1. **修复Auditor显示**
   - 创建测试HTML验证前端逻辑
   - 添加详细的console.log调试
   - 确保JSON加载完整

2. **实现基础文书排序**
   - 定义13阶段的标准顺序
   - 更新`_assemble_clinical_notes()`排序逻辑
   - 添加阶段权重映射

**代码修改**:
```python
# jynhepta_assembler.py
CLINICAL_STAGE_ORDER = {
    "入院记录": 1,
    "首次病程记录": 2,
    "术前评估": 3,
    "手术记录": 4,
    "术后病程": 5,
    "出院记录": 99
}

def _assemble_clinical_notes(self, patient_data):
    # ... 现有代码

    # 按临床阶段顺序排序
    sorted_notes = sorted(
        all_notes,
        key=lambda x: CLINICAL_STAGE_ORDER.get(x['title'], 50)
    )
    return {"all_notes": sorted_notes, ...}
```

### 方案B: 完整整合（3-5小时）
**目标**: 整合v3.7的四源匹配和AI分析

1. **从v3.7学习并移植**
   - 复制13阶段定义
   - 整合文书RAG检索逻辑
   - 添加四段式验证框架

2. **改进标准清单匹配**
   - 使用语义匹配替代精确匹配
   - 添加同义词词典
   - 实现模糊搜索

3. **增强AI推理**
   - 整合v3.7的四段式提示词
   - 为每个阶段生成详细分析
   - 计算匹配度评分

---

## 🚀 立即可执行的步骤

### 步骤1: 诊断Auditor显示问题（5分钟）
```bash
# 在浏览器中测试
1. 打开 frontend/JynHepta_Viewer.html
2. 打开浏览器Console (F12)
3. 加载JSON文件
4. 查看Console是否有错误
5. 手动调用: renderAuditorView(currentData)
```

### 步骤2: 修复文书排序（30分钟）
```bash
# 修改assembler
cd /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta
# 编辑 jynhepta_assembler.py
# 添加CLINICAL_STAGE_ORDER常量
# 更新排序逻辑

# 重新运行
cd /home/oala/Medgemma_Again/nightingale/shi
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J40485 \
  --db db_normalized --out /home/oala/ProjectShi_RAG/output
```

### 步骤3: 运行v3.7分析对比（30分钟）
```bash
# 注意：v3.7需要不同的目录结构
# 可能需要将JynHepta的数据复制到v3.7目录

# 或者参考v3.7的代码逻辑，直接在JynHepta中实现
```

---

## 🔍 v3.7 vs JynHepta 对比

| 特性 | v3.7 | JynHepta (当前) | 建议 |
|------|------|----------------|------|
| **临床阶段** | 13个标准阶段 | 9个节点 | 采用v3.7的13阶段 |
| **四源匹配** | 四段式验证框架 | 四源并行分析 | 整合四段式 |
| **文书处理** | RAG向量检索 | 简单过滤 | 整合RAG检索 |
| **AI推理** | 每阶段详细分析 | 全局概要 | 增加per-stage分析 |
| **匹配率计算** | 有详细评分 | 无 | 添加匹配度计算 |

---

## 📝 详细修复代码

### 修复1: 文书排序

```python
# backend/jynhepta/jynhepta_assembler.py

# 在类的开头添加常量
CLINICAL_STAGE_ORDER = {
    # 入院阶段
    "入院记录": 1,
    "入院记录（24小时内完成）": 1,

    # 术前阶段
    "首次病程记录": 2,
    "术前小结": 3,
    "手术风险评估单": 4,
    "麻醉术前访视记录单": 5,

    # 手术阶段
    "手术安全核查表": 6,
    "手术记录": 7,
    "麻醉记录": 8,

    # 术后阶段
    "术后首次病程记录": 9,
    "术后病程记录": 10,
    "日常病程记录": 11,

    # 出院阶段
    "出院记录": 98,
    "出院小结（手术科室）": 99
}

def _get_stage_order(self, stage_name: str) -> int:
    """获取阶段排序权重"""
    # 精确匹配
    if stage_name in CLINICAL_STAGE_ORDER:
        return CLINICAL_STAGE_ORDER[stage_name]

    # 模糊匹配
    for key, value in CLINICAL_STAGE_ORDER.items():
        if key in stage_name or stage_name in key:
            return value

    # 默认值
    return 50

def _assemble_clinical_notes(self, patient_data: Dict[str, Any]) -> Dict[str, Any]:
    # ... 现有代码生成all_notes ...

    # 按临床阶段顺序排序
    all_notes.sort(key=lambda x: self._get_stage_order(x['title']))

    return {
        "all_notes": all_notes,
        "total_count": len(all_notes)
    }
```

### 修复2: 添加调试日志到前端

```javascript
// frontend/JynHepta_Viewer.html

function renderAuditorView(data) {
    console.log('[Auditor] renderAuditorView called with data:', data);

    const container = document.getElementById('timelineContainer');
    const timeline = data.consumption_timeline;

    console.log('[Auditor] timeline:', timeline);

    if (!timeline || !timeline.events || timeline.events.length === 0) {
        console.warn('[Auditor] No timeline data');
        container.innerHTML = '<div class="empty-state"><div>⏱️</div><p>无消费数据</p></div>';
        return;
    }

    console.log(`[Auditor] Rendering ${timeline.events.length} events`);

    // ... 渲染代码 ...
}
```

---

## 🎯 推荐执行顺序

**Phase 1: 快速修复（今天）**
1. ✅ 添加调试日志到前端
2. ✅ 测试Auditor视图显示
3. ✅ 实现文书排序修复
4. ✅ 重新生成J40485的JSON
5. ✅ 验证修复效果

**Phase 2: 深度整合（明天）**
1. 研究v3.7的13阶段定义
2. 整合RAG文书检索
3. 添加四段式验证框架
4. 实现per-stage AI分析
5. 计算匹配度评分

**Phase 3: 完整测试（后天）**
1. 运行K03341和J40485的完整分析
2. 对比v3.7和JynHepta的输出
3. 编写综合测试报告
4. 更新文档

---

## 📊 预期成果

### 修复后的文书排序
```
1. 入院记录 (order=1)
2. 首次病程记录 (order=2)
3. 术前小结 (order=3)
4. 手术记录 (order=7)
5. 术后病程记录 (order=10)
6. 出院小结 (order=99)
```

### 修复后的Auditor视图
```
┌──────────────────────────────────────┐
│ 📊 消费时间树总览                     │
│ 总事件数: 18项 | 总金额: ¥11,369.98   │
└──────────────────────────────────────┘

┌─────┬─────────┬────────────┬──────┐
│序号 │ 时间    │ 消费项目   │ 金额 │
├─────┼─────────┼────────────┼──────┤
│ 1   │10-16... │住院诊疗费  │¥50   │
│ 2   │10-16... │床位费      │¥58   │
│ ... │         │            │      │
└─────┴─────────┴────────────┴──────┘
```

---

**下一步行动**: 请确认您希望我执行哪个Phase？
- Option A: 立即快速修复（Phase 1）
- Option B: 完整整合方案（Phase 1+2+3）
- Option C: 先运行v3.7分析查看效果，再决定

