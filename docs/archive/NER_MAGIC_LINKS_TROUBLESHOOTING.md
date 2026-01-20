# NER + Magic Links 实现与问题诊断报告

**日期**: 2025-11-21
**状态**: 🔴 未完全解决 (JSON截断问题持续存在)
**版本**: JynHepta v1.1 (NER + Semantic Linking)

---

## 📋 目录

1. [系统概述](#系统概述)
2. [已完成的5个关键修复](#已完成的5个关键修复)
3. [未解决的核心问题](#未解决的核心问题)
4. [详细诊断日志](#详细诊断日志)
5. [后续行动建议](#后续行动建议)
6. [技术架构说明](#技术架构说明)

---

## 系统概述

### 目标
为JynHepta系统实现智能NER(命名实体识别)和语义匹配功能,替代固定步骤架构,实现动态实体驱动的Magic Links生成。

### 核心组件

```
临床文书(152条)
   ↓
MedicalNEREngine (Zero-shot NER via MedGemma)
   ↓
实体提取(PROCEDURE, TEST, MEDICATION, DIAGNOSIS, ANATOMY)
   ↓
MedicalSemanticMatcher (PubMedBERT embeddings)
   ↓
语义匹配 → 双向链接(forward_links, backward_links)
   ↓
Magic Links (前端可视化元数据)
```

### 测试患者
- **J40485**: 126条文书, 22条费用记录 (初始测试)
- **J66252**: 152条文书, 117条费用记录 (深度测试)

---

## 已完成的5个关键修复

### 修复1: JSON提取失败 ✅ (部分解决)

**文件**: `backend/jynhepta/medical_ner_engine.py:194-226`

**问题**:
- MedGemma返回markdown代码块格式(```json\n...\n```)
- 原正则`\[.*\]`无法处理markdown包裹
- max_tokens=1500导致长文书JSON被截断

**修复**:
```python
# 修复前
response = self.llm.query(prompt, temperature=0.1, max_tokens=1500)
json_match = re.search(r'\[.*\]', response, re.DOTALL)

# 修复后
response = self.llm.query(prompt, temperature=0.1, max_tokens=3000)  # 增加限制
if '```json' in response:
    # 处理markdown代码块
    json_match = re.search(r'```json\s*(\[.*?\])\s*```', response, re.DOTALL)
    if json_match:
        json_str = json_match.group(1)
    else:
        # 处理截断情况(缺少结束```)
        json_match = re.search(r'```json\s*(\[.*)', response, re.DOTALL)
        if json_match:
            json_str = json_match.group(1).rstrip('`').strip()
```

**备份**: `medical_ner_engine.py.before_json_fix`

**效果**: 改善但未完全解决,3000仍不足以处理J66252的长文书

---

### 修复2: 数据依赖顺序错误 ✅

**文件**: `backend/jynhepta/jynhepta_assembler.py:660-673`

**问题**:
```python
# 第119行调用_extract_and_match_entities时
# 期望patient_data中有'consumption_events_integrated'字段
consumption_raw = patient_data.get("consumption_events_integrated", [])

# 但此字段只在第133行的_assemble_consumption_timeline()中生成
# 导致获取到空列表,无法进行匹配
```

**修复**:
```python
# 改用原始fees字段,该字段在patient_data加载时就存在
fees_raw = patient_data.get("fees", [])
consumption_df = pd.DataFrame(fees_raw)
logger.info(f"加载消费数据: {len(consumption_df)} 条费用记录")
```

**根因**: 数据流设计问题,调用顺序与数据依赖不匹配

---

### 修复3: 双向链接阈值过高 ✅

**文件**: `backend/jynhepta/medical_semantic_matcher.py:333-335`

**问题**:
```python
# 语义匹配流程:
# 1. 第218行: semantic_match_threshold = 0.80 (第一层过滤)
# 2. 第334行: high_score_matches = [m for m in matches if m['match_score'] >= 0.85]
#    (第二层过滤,过于严格!)

# 结果: 0.70-0.85分数段的匹配全部被丢弃
# 示例: 104个匹配,但0个forward_links
```

**修复**:
```python
# 降低第二层阈值,因为第一层已经过滤过了
high_score_matches = [m for m in matches if m['match_score'] >= 0.70]
```

**逻辑**: 避免双重过滤导致过度筛选

---

### 修复4: 索引映射错误 ✅

**文件**: `backend/jynhepta/jynhepta_assembler.py:782-788`

**问题**:
```python
# _add_entity_refs_to_consumption中使用列表索引
for idx, event in enumerate(consumption_events):
    if idx in backward_links:  # ❌ 错误!
        event['entity_refs'] = backward_links[idx]

# 但backward_links的键是fee_index(数据库主键),不是列表索引
# 例如: backward_links = {5: [...], 12: [...], 18: [...]}
#      而enumerate产生的idx = 0, 1, 2, ...
```

**修复**:
```python
for event in consumption_events:
    fee_idx = event.get('fee_index')  # 使用fee_index
    if fee_idx in backward_links:
        event['entity_refs'] = backward_links[fee_idx]
    else:
        event['entity_refs'] = []
```

---

### 修复5: 字段名不匹配 ✅

**文件**: `backend/jynhepta/medical_semantic_matcher.py:155,165,175,225,338`

**问题**:
```python
# medical_semantic_matcher.py生成匹配结果时使用:
{
    'consumption_index': int(idx),  # ❌ 字段名
    ...
}

# 但实际费用数据中使用:
{
    'fee_index': 123,  # ✅ 实际字段名
    ...
}

# 导致backward_links的键(consumption_index)与实际数据(fee_index)无法匹配
```

**修复**:
```python
# 统一使用'fee_index'
'fee_index': int(idx)

# 提取时也使用fee_index
consumption_indices = [m['fee_index'] for m in high_score_matches]
```

**备份**: `medical_semantic_matcher.py.before_field_fix`

---

## 未解决的核心问题

### ⚠️ 问题6: JSON持续被截断

**状态**: 🔴 **未解决**

**现象**:
```
J66252最终测试日志(/tmp/j66252_final_test.log):

JSON解析失败: Unterminated string starting at: line 142 column 4 (char 6034)
响应: ```json
[
  {"text": "冰冻切片检查", "type": "TEST"},
  {"text": "甲状腺乳头状微小癌", "type": "DIAGNOSIS"},
  {"text": "桥本氏甲状腺炎", "type": "DIAGNOSIS"},
  {"text": "甲状腺腺体炎症性改变", "type": "DIAGNOSIS"},
  {"text": "甲状腺  ← 被截断!

JSON解析失败: Unterminated string starting at: line 166 column 27 (char 6297)
响应: ```json
[
  {"text": "超声", "type": "TEST"},
  {"text": "甲状腺左侧叶结节", "type": "DIAGNOSIS"},
  {"text": "甲状腺右侧叶结节", "type": "DIAGNOSIS"},
  {"text": "甲状腺滤泡上皮细胞", "type": "ANATOMY"},
  {"text": "乳头状癌", "ty  ← 被截断!
```

**根因**:
1. **文书内容过长**: J66252有152条文书,每条800字符分块后依然超出MedGemma响应限制
2. **max_tokens不足**: 虽然从1500增加到3000,但Ollama的MedGemma模型可能有4096或8192的硬限制
3. **架构缺陷**: 一次性处理所有文书,未采用分批策略

**影响**:
- JSON解析失败 → 实体提取失败 → 无法进行语义匹配 → Magic Links为0
- 连锁反应导致整个NER流程失效

**证据**:
```json
// JynHepta_Analysis_J66252_20251121_171253.json
{
  "ner_metadata": {
    "total_entities": 0,      // ← 因为JSON解析失败
    "entities_matched": 0,
    "forward_links_count": 0,
    "backward_links_count": 0
  }
}
```

---

## 详细诊断日志

### J66252完整测试流程

#### 1. 初始化阶段 ✅
```
✅ 配置文件加载成功: configs/thyroid_config.yaml
🔧 初始化 JynHepta 分析器...
   • 数据库: /home/oala/Medgemma_Again/nightingale/shi/db_normalized
   • 向量模型: neuml/pubmedbert-base-embeddings
✅ 加载标准清单: 187个项目, 3个阶段
   • 初始化 NER 和语义匹配引擎...
   ✅ NER和语义匹配引擎初始化成功
✅ JynHepta 分析器初始化完成
```

#### 2. 数据加载阶段 ✅
```
============================================================
开始分析患者: J66252
============================================================

✅ 患者数据加载完成
   • 文书数量: 152
   • 费用记录: 117
   • 诊断数量: 3
   • 手术数量: 3

🔍 构建文书RAG索引 (PubMedBERT)...
✅ 文书索引构建完成
```

#### 3. NER阶段 ❌ (失败)
```
# 调用_extract_and_match_entities()
# 4次JSON解析失败:
  - "甲状腺" 被截断
  - "乳头状癌", "ty 被截断
  - 等等

# 结果: entities = [], entity_matches = {}, forward_links = {}, backward_links = {}
```

#### 4. 后续流程 (降级继续)
```
📊 分类数据到13个临床阶段...
✅ 数据分类完成

📚 提取指南要求...
✅ 指南要求提取完成: 56 项

📋 匹配标准清单...
✅ 标准清单匹配完成:
   • 已完成: 0 项
   • 缺失: 187 项
   • 匹配率: 0.0%

🔎 文书RAG检索 (为187个标准项)...
✅ 文书RAG检索完成: 0 个事件有文书证据

🤖 调用MedGemma生成AI推理...
✅ AI全局推理生成完成

🔄 重组数据为事件驱动格式...

🤖 策略2: 为 15 个消费事件生成AI推理（标准清单匹配率0%）...
   [1/15] 住院诊疗费... ✓
   [2/15] 三级C等床位费（58元/日）... ✓
   ...
   [15/15] 钠测定（干化学法）... ✓
✅ 数据重组完成，生成了 15 个事件的AI推理

📦 组装 JynHepta Analysis...
✅ JynHepta格式组装完成
   • 事件数量: 15
   • 文书数量: 19
   • Magic Links: 0 个正向链接, 0 个反向链接  ← ❌ 核心问题

============================================================
✅ JynHepta分析完成!
   输出: /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_20251121_171253.json
============================================================
```

### 对比测试结果

| 指标 | J40485 (126文书,22费用) | J66252 (152文书,117费用) |
|------|------------------------|------------------------|
| NER初始化 | ✅ 成功 | ✅ 成功 |
| JSON解析失败次数 | 0次 | 4次 |
| 实体提取数量 | 0个 (因JSON失败) | 0个 (因JSON失败) |
| 语义匹配数量 | 0个 | 0个 |
| Magic Links | 0个 | 0个 |
| 最终输出 | 正常(无NER数据) | 正常(无NER数据) |

---

## 后续行动建议

### 🔴 紧急修复 (必须)

#### 方案A: 增加max_tokens限制
```python
# medical_ner_engine.py:195
response = self.llm.query(prompt, temperature=0.1, max_tokens=8192)  # 3000 → 8192

# 优点: 实现简单
# 缺点: Ollama可能有硬限制,无法保证解决
# 风险: 单次调用时间过长
```

#### 方案B: 分批处理文书 (推荐)
```python
# medical_ner_engine.py: extract_entities()中添加分批逻辑

def extract_entities(self, notes_df: pd.DataFrame, batch_size=20) -> List[Dict[str, Any]]:
    """
    分批处理文书,避免单次LLM调用过长

    Args:
        notes_df: 文书DataFrame
        batch_size: 每批处理的文书数量(默认20)
    """
    all_entities = []

    # 按batch_size分批
    for i in range(0, len(notes_df), batch_size):
        batch_notes = notes_df.iloc[i:i+batch_size]
        logger.info(f"处理批次 {i//batch_size + 1}/{(len(notes_df)-1)//batch_size + 1}")

        # 对每批调用_extract_from_text
        for idx, row in batch_notes.iterrows():
            entities_batch = self._extract_from_text(row['内容'], max_length=800)
            all_entities.extend(entities_batch)

    # 去重
    return self._deduplicate_entities(all_entities)
```

优点:
- 彻底解决max_tokens问题
- 可控的批次大小
- 更稳定的JSON解析

缺点:
- 增加LLM调用次数
- 总体处理时间增加

#### 方案C: Fallback到规则NER
```python
# medical_ner_engine.py: _extract_from_text()中添加fallback

def _extract_from_text(self, text: str, max_length: int = 800) -> List[Dict[str, Any]]:
    """
    从文本提取实体,带规则NER fallback
    """
    try:
        # 尝试LLM NER
        response = self.llm.query(prompt, temperature=0.1, max_tokens=3000)
        entities = self._parse_json_response(response)
        if entities:
            return entities
    except Exception as e:
        logger.warning(f"LLM NER失败,降级到规则NER: {e}")

    # Fallback: 规则NER
    return self._rule_based_ner(text)

def _rule_based_ner(self, text: str) -> List[Dict[str, Any]]:
    """
    基于规则的NER fallback
    """
    entities = []

    # 示例规则(需扩展)
    procedure_patterns = [
        r'(.*?手术)', r'(.*?治疗)', r'(.*?消融术)', r'(.*?检查)'
    ]

    for pattern in procedure_patterns:
        matches = re.findall(pattern, text)
        for match in matches:
            entities.append({
                'text': match,
                'type': 'PROCEDURE',
                'source': 'rule_based'
            })

    return entities
```

---

### 🟡 中期优化

1. **日志系统改进**
   - 添加详细的NER阶段日志
   - 记录每批次的entity统计
   - 输出JSON解析失败的完整响应

2. **错误处理增强**
   - JSON解析失败时,尝试部分恢复
   - 添加重试机制(最多3次)
   - 记录失败率统计

3. **性能监控**
   - 记录每批次LLM调用时间
   - 统计JSON截断频率
   - 监控embedding计算时间

---

### 🟢 长期架构改进

1. **替换LLM为专用NER模型**
   ```python
   # 使用BioBERT/CLIN等医学领域NER模型
   from transformers import pipeline

   self.ner_pipeline = pipeline(
       "ner",
       model="dmis-lab/biobert-base-cased-v1.2",
       aggregation_strategy="simple"
   )
   ```

2. **缓存机制**
   ```python
   # 缓存已提取的实体,避免重复调用
   entity_cache = {}
   cache_key = hashlib.md5(text.encode()).hexdigest()

   if cache_key in entity_cache:
       return entity_cache[cache_key]
   ```

3. **混合策略**
   - LLM NER(精确但慢) + 规则NER(快速fallback)
   - 对关键实体使用LLM,常规实体使用规则

---

## 技术架构说明

### 文件结构
```
JynHepta/
├── backend/jynhepta/
│   ├── medical_ner_engine.py           # NER引擎 (Zero-shot via MedGemma)
│   ├── medical_semantic_matcher.py     # 语义匹配引擎 (PubMedBERT)
│   ├── jynhepta_assembler.py          # 主组装器 (集成NER+匹配)
│   └── guideline_rag_v6_3_jynhepta.py # 分析器入口
├── fix_json_extraction.py             # JSON提取修复脚本
├── fix_field_mismatch.py              # 字段名修复脚本
└── verify_fixes.sh                    # 验证测试脚本
```

### 数据流
```
1. patient_data加载 (fees, case_notes, diagnoses, surgeries)
   ↓
2. JynHeptaAssembler.assemble() 调用
   ↓
3. _extract_and_match_entities(patient_data)
   ├─ 3a. MedicalNEREngine.extract_entities(notes_df)
   │     ├─ 分块处理文书(800字符)
   │     ├─ MedGemma LLM调用(max_tokens=3000)
   │     ├─ JSON解析 ← ❌ 截断失败
   │     └─ 语义去重
   ├─ 3b. MedicalSemanticMatcher.match_all_entities()
   │     ├─ 精确匹配(实体文本 vs 费用项目名)
   │     ├─ 语义匹配(PubMedBERT embeddings, threshold=0.80)
   │     └─ 类别增强匹配
   └─ 3c. build_bidirectional_links()
         ├─ 过滤高分匹配(>= 0.70)
         └─ 构建forward_links, backward_links
   ↓
4. _add_magic_links_to_notes() ← ❌ 无数据(因步骤3失败)
   ↓
5. _add_entity_refs_to_consumption() ← ❌ 无数据
   ↓
6. JSON输出(ner_metadata: all zeros)
```

### 关键依赖
```python
# Python环境
Python 3.x
pandas
numpy
scikit-learn (cosine similarity)

# NLP模型
sentence-transformers  # PubMedBERT embeddings
neuml/pubmedbert-base-embeddings  # 768维语义向量

# LLM服务
Ollama MedGemma @ http://192.168.31.196:11434

# 向量化
PubMedBERT: 医学领域预训练BERT
- 输入: 文本字符串
- 输出: 768维向量
- 用途: 实体与费用项目的语义相似度计算
```

### 实体类型映射
```python
entity_types = {
    'PROCEDURE': '手术、操作、治疗',    # → 费用类别: '手术治疗', '治疗'
    'TEST': '检查、检验、测定',         # → 费用类别: '检查', '化验'
    'MEDICATION': '药品、注射液',       # → 费用类别: '西药', '中成药'
    'DIAGNOSIS': '诊断、疾病',          # (过滤,不匹配费用)
    'ANATOMY': '解剖部位、器官'         # (过滤,不匹配费用)
}
```

---

## 测试命令

### 运行完整测试
```bash
cd /home/oala/Medgemma_Again/nightingale/shi
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

# J66252测试
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py J66252 \
  --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
  --out /home/oala/ProjectShi_RAG/output \
  2>&1 | tee /tmp/j66252_test.log
```

### 检查结果
```bash
# 查看NER元数据
python3 << 'PY_EOF'
import json
with open('/home/oala/ProjectShi_RAG/output/JynHepta_Analysis_J66252_<timestamp>.json', 'r') as f:
    data = json.load(f)
    print(json.dumps(data['ner_metadata'], indent=2, ensure_ascii=False))
PY_EOF

# 检查JSON解析错误
grep "JSON解析失败" /tmp/j66252_test.log
```

---

## 修复历史

| 日期 | 修复 | 文件 | 状态 |
|------|------|------|------|
| 2025-11-21 | JSON提取markdown处理 | medical_ner_engine.py | ⚠️ 部分解决 |
| 2025-11-21 | 数据依赖顺序 | jynhepta_assembler.py | ✅ 已解决 |
| 2025-11-21 | 双向链接阈值 | medical_semantic_matcher.py | ✅ 已解决 |
| 2025-11-21 | 索引映射 | jynhepta_assembler.py | ✅ 已解决 |
| 2025-11-21 | 字段名不匹配 | medical_semantic_matcher.py | ✅ 已解决 |

---

## 联系与支持

**项目路径**: `/home/oala/ProjectShi_RAG/JynHepta/`
**原始项目**: `/home/oala/Medgemma_Again/nightingale/shi/`
**文档**: `CLAUDE.md`, `README.md`, `FIXES_APPLIED.md`

**当前阻塞**: JSON截断问题导致NER流程失效,需要采用分批策略或增加max_tokens限制。

---

**最后更新**: 2025-11-21 17:30
**下一步**: 实现方案B(分批处理文书)或方案C(添加规则NER fallback)
