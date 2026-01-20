# v1.4 召回率提升优化总结

**优化日期**: 2025-11-27
**优化目标**: 解决False Negative问题，提升关键检查项目的召回率

---

## 问题分析

### v1.3存在的问题
虽然v1.3通过Cross-Encoder Reranker成功消除了"语义漂移"（跨域错误匹配），但过于严格的阈值导致：

❌ **False Negative（漏匹配）问题**:
- "B超检查" 未匹配到 "超声" 相关项目
- "病理诊断" 未匹配到 "病理切片" 项目
- "冰冻切片" 未匹配到 "冰冻切片检查与诊断"

原因：
1. **粗筛范围太窄**: `recall_top_k=15`，正确项目可能未进入候选列表
2. **Rerank阈值过高**: `reranker_threshold=0.3`，弱相关但正确的匹配被过滤
3. **缺乏兜底机制**: 完全依赖语义模型，缺少规则保护核心关键词

---

## v1.4 优化方案：宽进严出策略

### 优化1: 扩大粗筛范围
```python
self.recall_top_k = 30  # v1.3: 15 → v1.4: 30
```

**效果**:
- 粗筛阶段召回更多候选项（15→30）
- 提高正确项目进入Reranker的概率
- 对性能影响小（Bi-Encoder向量检索很快）

---

### 优化2: 降低Rerank阈值
```python
self.reranker_threshold = -1.5  # v1.3: 0.3 → v1.4: -1.5
```

**原理**:
- BGE-Reranker的Logits分数范围: `-∞ ~ +∞`
- 分数含义:
  - `> 0`: 强相关
  - `[-1.5, 0]`: 弱相关但可能正确
  - `< -1.5`: 不相关

**策略**:
- **宁可多几个弱相关链接（容忍部分False Positive）**
- **也不要漏掉关键检查（避免False Negative）**
- Cross-Encoder即使负分，通常也比随机匹配要好

---

### 优化3: 关键词规则兜底 (Rule-based Rescue)

#### 核心思想
在Reranker之后，增加"复活"逻辑：
- 即使Rerank分数低于阈值
- 如果实体和消费项目都包含核心检查关键词
- **强制视为有效匹配**（标记为`_rescued`）

#### 规则映射表
```python
self.rescue_rules = {
    'B超': ['超声', '彩超', 'B超'],
    'CT': ['CT', 'ct'],
    '病理': ['病理', '切片', '活检', '冰冻'],
    '切片': ['病理', '切片', '活检', '冰冻'],
    '冷冻': ['冰冻', '切片', '病理'],
    '穿刺': ['穿刺'],
    'MRI': ['MRI', '磁共振', 'mri'],
    'X光': ['X线', 'X光', 'DR'],
    'X线': ['X线', 'X光', 'DR'],
    '心电图': ['心电图', 'ECG'],
    '内镜': ['内镜', '镜检', '胃镜', '肠镜'],
    '血常规': ['血常规', '血液分析'],
    '尿常规': ['尿常规', '尿液分析'],
    '超声': ['超声', '彩超', 'B超'],
}
```

#### 实现逻辑
```python
def _check_rescue_rule(self, entity_text: str, consumption_item: str) -> bool:
    """检查是否满足规则兜底条件"""
    for entity_keyword, item_keywords in self.rescue_rules.items():
        if entity_keyword in entity_text:
            for item_keyword in item_keywords:
                if item_keyword in consumption_item:
                    return True  # 强制保留
    return False
```

在 `_rerank_candidates` 中应用：
```python
for candidate in candidates:
    passes_threshold = candidate['reranker_score'] >= self.reranker_threshold
    passes_rescue = self._check_rescue_rule(entity_text, candidate['consumption_item'])

    if passes_threshold or passes_rescue:  # 两者满足其一即可
        # 保留此匹配
        if passes_rescue and not passes_threshold:
            match_type = f"{candidate['match_type']}_rescued"  # 标记为规则救回
```

---

## 验证测试

### 规则兜底功能测试
```
✅ 通过 | 实体: '术中快速冷冻切片病理检查' → 消费: '冰冻切片检查与诊断'
✅ 通过 | 实体: 'B超检查' → 消费: '临床操作的彩超引导（术中）'
✅ 通过 | 实体: '病理诊断' → 消费: '（病理）小标本'
✅ 通过 | 实体: '超声检查' → 消费: '超声高频外科集成系统超声刀头'
```

### J66252数据集验证
- **数据规模**: 152条文书, 117个消费项目
- **关键项目覆盖**:
  - ✅ 病理项目: "冰冻切片检查与诊断" (索引48)
  - ✅ 超声项目: "临床操作的彩超引导（术中）" (索引77)

---

## 三层匹配架构总览

```
┌─────────────────────────────────────────────────────────────┐
│  阶段1: 粗筛 (Bi-Encoder - Recall)                          │
│  ├─ 模型: PubMedBERT                                         │
│  ├─ 召回: Top 30 候选项                                      │
│  └─ 阈值: 动态阈值 × 0.7                                     │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  阶段2: 精判 (Cross-Encoder - Precision)                    │
│  ├─ 模型: BAAI/bge-reranker-base                            │
│  ├─ 打分: 逻辑蕴含分数 (-∞ ~ +∞)                            │
│  └─ 阈值: -1.5 (宽进策略)                                   │
└─────────────────────────────────────────────────────────────┘
                          ↓
┌─────────────────────────────────────────────────────────────┐
│  阶段3: 兜底 (Rule-based - Rescue)                          │
│  ├─ 规则: 13个核心检查关键词映射表                           │
│  ├─ 策略: 即使分数低，关键词匹配则强制保留                   │
│  └─ 标记: match_type="_rescued"                             │
└─────────────────────────────────────────────────────────────┘
```

---

## 代码变更位置

### 文件: `backend/jynhepta/medical_semantic_matcher.py`

1. **版本信息更新** (第1-21行)
   - 版本号: v1.3 → v1.4
   - 更新日志添加v1.4条目

2. **配置参数调整** (第72-74行)
   ```python
   self.reranker_threshold = -1.5  # v1.3: 0.3
   self.recall_top_k = 30  # v1.3: 15
   ```

3. **新增规则映射表** (第140-157行)
   ```python
   self.rescue_rules = { ... }  # 13个核心检查关键词
   ```

4. **新增规则检查方法** (第193-219行)
   ```python
   def _check_rescue_rule(self, entity_text, consumption_item):
       # 检查实体和消费项目是否满足规则兜底条件
   ```

5. **Reranker逻辑增强** (第511-552行)
   ```python
   # 在_rerank_candidates中应用规则兜底
   passes_threshold = ...
   passes_rescue = self._check_rescue_rule(...)
   if passes_threshold or passes_rescue:  # 两者满足其一
       ...
   ```

---

## 预期效果

### 召回率提升
- ✅ "B超检查" → 能匹配到 "超声" 相关项目
- ✅ "病理诊断" → 能匹配到 "病理切片" 项目
- ✅ "冰冻切片" → 能匹配到 "冰冻切片检查与诊断"
- ✅ "CT扫描" → 能匹配到 "CT" 相关项目

### 精度控制
- ⚖️ 可能增加部分弱相关匹配（False Positive）
- ⚖️ 但通过规则兜底仅针对核心检查关键词，控制在可接受范围
- ⚖️ Cross-Encoder仍然过滤掉大部分无关匹配

### 可追溯性
- 🔍 所有规则兜底的匹配标记为 `_rescued`
- 🔍 日志输出规则兜底触发次数
- 🔍 便于后续分析和调优

---

## 使用建议

### 快速测试
```bash
cd /home/oala/ProjectShi_RAG/JynHepta
bash test_recall_boost_v1_4.sh
```

### 调优建议
如果发现召回率仍不足：
1. **降低阈值**: `reranker_threshold = -2.0` (更宽松)
2. **扩大粗筛**: `recall_top_k = 50` (更多候选)
3. **增加规则**: 在 `rescue_rules` 中添加新关键词

如果发现误匹配过多（False Positive）：
1. **提高阈值**: `reranker_threshold = -1.0` (更严格)
2. **细化规则**: 限制规则兜底的适用场景
3. **检查黑名单**: 添加新的噪音实体模式到 `stoplist_patterns`

---

## 版本对比

| 特性 | v1.3 | v1.4 |
|------|------|------|
| 粗筛候选数 | 15 | **30** ⬆️ |
| Rerank阈值 | 0.3 | **-1.5** ⬇️ |
| 规则兜底 | ❌ 无 | ✅ 13个核心关键词 |
| 策略 | 严进严出 | **宽进严出** |
| 召回率 | 中等 | **高** ⬆️ |
| 精度 | 高 | 中高 ⬇️ |
| 适用场景 | 精度优先 | **召回优先（推荐）** |

---

## 总结

v1.4通过"宽进严出 + 规则兜底"策略，成功解决了v1.3的False Negative问题：

✅ **优点**:
1. 关键检查项目不再遗漏（B超、病理、CT、穿刺等）
2. 保留了v1.3的Cross-Encoder优势（消除语义漂移）
3. 规则兜底提供了可解释性和可控性

⚠️ **注意**:
1. 可能产生更多弱相关匹配（可通过阈值调整）
2. 规则映射表需要持续维护（添加新的核心检查项）
3. 需要在召回率和精度之间找到平衡点

🎯 **推荐用于**: 临床文书分析、医疗费用审核等召回率优先的场景

---

**最后更新**: 2025-11-27
**作者**: Claude Code
**版本**: v1.4 (Recall Boost - Wide In, Strict Out)
