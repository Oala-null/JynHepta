# JynHepta 修复记录

**修复日期**: 2025-11-14
**状态**: ✅ 已解决所有路径问题

---

## 🐛 遇到的问题

### 问题1: Shell脚本CRLF换行符

**错误信息**:
```bash
-bash: ./run_jynhepta_test.sh: cannot execute: required file not found
```

**原因**: 脚本文件包含Windows风格的CRLF换行符

**解决方案**:
```bash
sed -i 's/\r$//' /home/oala/ProjectShi_RAG/JynHepta/run_jynhepta_test.sh
chmod +x /home/oala/ProjectShi_RAG/JynHepta/run_jynhepta_test.sh
```

---

### 问题2: 虚拟环境路径错误

**错误信息**:
```bash
../../medgemma_linux_env/bin/activate: No such file or directory
```

**原因**: 使用了不存在的相对路径

**修复前**:
```bash
source ../../medgemma_linux_env/bin/activate
```

**修复后**:
```bash
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
```

---

### 问题3: 数据库路径错误

**错误信息**:
```bash
❌ 数据库不存在: ../../db_normalized/K03341
```

**修复前**:
```bash
DB_PATH="../../db_normalized/K03341"
```

**修复后**:
```bash
DB_PATH="/home/oala/Medgemma_Again/nightingale/shi/db_normalized/K03341"
```

---

### 问题4: Python模块导入失败

**错误信息**:
```python
ModuleNotFoundError: No module named 'models'
```

**原因**: v6.3组件路径配置错误

**修复前**:
```python
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent / "v6.3_latest"))
```

**问题**: `/home/oala/ProjectShi_RAG/v6.3_latest/` 目录不存在

**修复后**:
```python
SHI_PROJECT_PATH = "/home/oala/Medgemma_Again/nightingale/shi"
sys.path.insert(0, SHI_PROJECT_PATH)
```

**实际路径**: `/home/oala/Medgemma_Again/nightingale/shi/`

---

### 问题5: 工作目录依赖

**原因**: v6.3组件依赖特定的工作目录 (需要访问配置文件、指南文件等)

**解决方案**: 在原始项目目录下运行JynHepta脚本

**修复**:
```bash
# 切换到原始项目目录
cd /home/oala/Medgemma_Again/nightingale/shi

# 运行JynHepta脚本 (使用绝对路径)
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py ...
```

---

### 问题6: ClinicalNotesRAGRetriever参数名称错误

**错误信息**:
```python
TypeError: ClinicalNotesRAGRetriever.__init__() got an unexpected keyword argument 'embedder_name'
```

**原因**: 参数名称不匹配,实际应该使用 `model_name`

**修复前**:
```python
self.rag_retriever = ClinicalNotesRAGRetriever(embedder_name=embedder)
```

**修复后**:
```python
self.rag_retriever = ClinicalNotesRAGRetriever(model_name=embedder)
```

**实际签名** (从 `/home/oala/Medgemma_Again/nightingale/shi/utils/clinical_notes_rag_retriever_v6_1.py`):
```python
def __init__(
    self,
    model_name: str | None = None,
    cache_folder: Optional[str] = None,
) -> None:
```

---

### 问题7: GuidelineRequirementsExtractor方法名称错误

**错误信息**:
```python
AttributeError: 'GuidelineRequirementsExtractor' object has no attribute 'extract_requirements'
```

**原因**: `GuidelineRequirementsExtractor` 类没有 `extract_requirements()` 方法

**实际可用方法**:
```python
def get_requirements_for_stage(stage_name: str) -> List[Dict[str, Any]]
def get_all_stage_names() -> List[str]
def get_statistics() -> Dict[str, Any]
```

**修复前**:
```python
guideline_req_list = self.guideline_extractor.extract_requirements()
```

**修复后**:
```python
# 获取所有阶段的指南要求
guideline_req_list = []
for stage_name in self.guideline_extractor.get_all_stage_names():
    stage_reqs = self.guideline_extractor.get_requirements_for_stage(stage_name)
    guideline_req_list.extend(stage_reqs)
```

---

### 问题8: StandardListMatcher方法名称和调用方式错误

**错误信息**:
```python
AttributeError: 'StandardListMatcher' object has no attribute 'match_standard_list'
```

**原因**: `StandardListMatcher` 类没有 `match_standard_list()` 方法,实际方法是 `match_patient_fees_to_standard(stage_name, fees)`

**实际可用方法**:
```python
def match_patient_fees_to_standard(stage_name: str, patient_fees: List[Dict]) -> Dict
def get_all_standard_items() -> List[Dict[str, Any]]
def get_statistics() -> Dict[str, Any]
```

**修复前**:
```python
standard_match_results = self.standard_matcher.match_standard_list(all_fees)
```

**修复后** (使用简化匹配逻辑):
```python
# 获取所有标准清单项目
all_standard_items = self.standard_matcher.get_all_standard_items()

# 构建匹配结果
standard_match_results = {
    "completed_items": [],
    "missing_items": [],
    "match_rate": 0.0
}

# 简化匹配逻辑: 检查每个标准项目是否在患者费用中
fee_names = [f.get("项目名称", "").strip() for f in all_fees]

for item in all_standard_items:
    item_name = item.get("核心码名称", "").strip()
    # 检查是否匹配 (完全匹配或包含关系)
    matched = any(item_name and (item_name == fee_name or item_name in fee_name or fee_name in item_name)
                  for fee_name in fee_names)
    if matched:
        standard_match_results["completed_items"].append(item)
    else:
        standard_match_results["missing_items"].append(item)

# 计算匹配率
required_items = [i for i in all_standard_items if "【必做项目】" in i.get("必要性等级", "")]
completed_required = [i for i in standard_match_results["completed_items"]
                      if "【必做项目】" in i.get("必要性等级", "")]
if required_items:
    standard_match_results["match_rate"] = len(completed_required) / len(required_items)
```

---

### 问题9: 标准清单项目字段名称错误

**错误信息**:
```python
KeyError: 'item_name'
```

**原因**: 代码尝试访问 `item["item_name"]`，但标准清单项目实际使用的字段名是 `"核心码名称"`

**修复前**:
```python
standard_items = [item["item_name"] for item in standard_match_results.get("completed_items", [])]
standard_items.extend([item["item_name"] for item in standard_match_results.get("missing_items", [])])
```

**修复后**:
```python
standard_items = [item.get("核心码名称", "") for item in standard_match_results.get("completed_items", [])]
standard_items.extend([item.get("核心码名称", "") for item in standard_match_results.get("missing_items", [])])
# 过滤空字符串
standard_items = [name for name in standard_items if name.strip()]
```

---

### 问题10: JSON序列化NaN错误

**错误信息**:
```
JSON解析失败: Unexpected token 'N', ..."content": NaN,.... is not valid JSON
```

**原因**:
1. JynHeptaAssembler中访问 `item["item_name"]`，但实际字段名是 `"核心码名称"`
2. 数据中包含NaN值（Python float），NaN不是有效的JSON值

**修复方案**:

**1. 修复字段名访问** (jynhepta_assembler.py 第151、228-230行):
```python
# 修复前:
event_name = item.get("item_name", "")
completed = [item["item_name"] for item in ...]

# 修复后:
event_name = item.get("核心码名称", "") or item.get("item_name", "")
completed = [item.get("核心码名称", "") or item.get("item_name", "") for item in ...]
```

**2. 添加NaN清理函数** (jynhepta_assembler.py):
```python
def _clean_nan_values(self, obj: Any) -> Any:
    """递归清理数据中的NaN值"""
    import math

    if isinstance(obj, dict):
        return {k: self._clean_nan_values(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [self._clean_nan_values(item) for item in obj]
    elif isinstance(obj, float) and math.isnan(obj):
        return None  # 将NaN替换为None (JSON null)
    else:
        return obj

def save_to_file(self, data, output_dir):
    # 清理NaN值后再保存
    cleaned_data = self._clean_nan_values(data)
    json.dump(cleaned_data, f, ensure_ascii=False, indent=2)
```

---

### 问题11: 文书卡片字段映射错误

**问题描述**: 所有文书卡片显示"未命名文书"，未充分利用CSV的结构化字段

**原因**: `_assemble_clinical_notes()` 使用了错误的字段名，未正确映射case_notes.csv的列结构

**CSV实际结构**:
```
第1列: 住院号
第2列: 事件时间
第3列: 阶段 (主标题，如"首次病程记录")
第4列: 子阶段 (副标题，如"病例特点"、"现病史")
第5列: 内容 (正文)
第6列: 来源文件
```

**修复前** (jynhepta_assembler.py 第94-123行):
```python
note_item = {
    "note_id": f"N{idx+1:03d}",
    "subtitle": note.get("文书名称", "") or note.get("文档名称", "未命名文书"),
    "content": note.get("病历内容", "") or note.get("内容", ""),
    "signature_time": note.get("签名时间", "") or note.get("创建时间", ""),
    "author": note.get("医生姓名", ""),
    "department": note.get("科室", "")
}
```

**修复后**:
```python
note_item = {
    "note_id": f"N{idx+1:03d}",
    "title": note.get("阶段", "未命名文书"),           # 第3列: 主标题
    "subtitle": note.get("子阶段", ""),               # 第4列: 副标题
    "content": note.get("内容", ""),                  # 第5列: 正文
    "event_time": note.get("事件时间", ""),           # 第2列: 时间
    "source_file": note.get("来源文件", "")           # 第6列: 来源
}
```

**改进效果** (初版):
- ✅ 文书主标题正确显示 (如"首次病程记录")
- ✅ 文书副标题正确显示 (如"病例特点"、"现病史")
- ✅ 时间信息完整保留
- ✅ 数据来源可追溯

**问题**: 每一行CSV都生成一张卡片，切分太碎（131行 → 131张卡片）

---

### 问题11改进: 按阶段分组生成文书卡片

**用户需求**: 按CSV第3列（阶段）分组，每个唯一阶段生成一张卡片，不要每行都生成

**实际情况**:
- K03341患者有131行CSV记录
- 但只有16个唯一的"阶段"值（如"首次病程记录"、"手术病程记录"等）
- 应该生成16张卡片，而非131张

**最终修复** (jynhepta_assembler.py):
```python
# 按"阶段"分组
stage_groups: Dict[str, List[Dict[str, Any]]] = {}
for note in notes_raw:
    stage = note.get("阶段", "未命名文书")
    if stage not in stage_groups:
        stage_groups[stage] = []
    stage_groups[stage].append(note)

# 为每个阶段生成一张卡片
for stage, notes_in_stage in sorted(stage_groups.items()):
    sections = []
    for note in notes_in_stage:
        sections.append({
            "subtitle": note.get("子阶段", ""),
            "content": note.get("内容", "")
        })

    note_card = {
        "note_id": f"N{idx+1:03d}",
        "title": stage,                    # 卡片标题：阶段名称
        "sections": sections,              # 卡片内容：多个章节
        "event_time": first_event_time,    # 该阶段首次出现时间
        "section_count": len(sections)     # 章节数量
    }
    all_notes.append(note_card)
```

**输出格式示例**:
```json
{
  "note_id": "N001",
  "title": "首次病程记录",
  "sections": [
    {"subtitle": "病例特点", "content": "黄莺，女，68岁..."},
    {"subtitle": "现病史", "content": "1.患者20年前..."},
    {"subtitle": "体格检查", "content": "2.专科情况..."},
    {"subtitle": "辅助检查", "content": "3. 暂无"}
  ],
  "event_time": "2025-04-03 00:00:00",
  "section_count": 4
}
```

**最终效果**:
- ✅ 131行CSV → 16张卡片 (按阶段分组)
- ✅ 每张卡片包含多个章节 (子阶段)
- ✅ 卡片标题清晰 ("首次病程记录"、"日常病程记录"等)
- ✅ 结构化展示，便于前端渲染

---

### 问题12: 前端JavaScript与新JSON结构不匹配

**错误信息**:
```
JSON解析失败: Cannot read properties of undefined (reading 'includes')
```

**原因**: 前端HTML期望旧的扁平结构，但后端改为了新的分组结构

**旧结构 (前端期望)**:
```json
{
  "note_id": "N001",
  "subtitle": "首次病程记录",
  "content": "完整内容...",
  "signature_time": "...",
  "author": "...",
  "department": "..."
}
```

**新结构 (后端输出)**:
```json
{
  "note_id": "N001",
  "title": "首次病程记录",
  "sections": [
    {"subtitle": "病例特点", "content": "..."},
    {"subtitle": "现病史", "content": "..."}
  ],
  "event_time": "...",
  "section_count": 4
}
```

**修复** (JynHepta_Viewer.html 第442-490行):

**关键改动**:
1. 排序逻辑: `a.subtitle` → `a.title`
2. 内容渲染: 遍历 `note.sections` 数组
3. 元数据显示: 调整为 `event_time` 和 `section_count`
4. 章节展示: 为每个section添加副标题（h4）和内容

**修复代码**:
```javascript
// 排序: 使用title字段
const sortedNotes = notes.sort((a, b) => {
    const title = a.title || '';
    const bTitle = b.title || '';
    const aIndex = order.findIndex(o => title.includes(o));
    const bIndex = order.findIndex(o => bTitle.includes(o));
    return (aIndex !== -1 ? aIndex : 999) - (bIndex !== -1 ? bIndex : 999);
});

// 渲染: 遍历sections
sortedNotes.forEach(note => {
    const sections = note.sections || [];
    let sectionsHtml = '';

    sections.forEach(section => {
        const sectionContent = createMagicLinks(section.content || '', data.event_map);
        sectionsHtml += `
            ${section.subtitle ? `<h4>${section.subtitle}</h4>` : ''}
            <div>${sectionContent}</div>
        `;
    });

    html += `
        <div class="note-item">
            <div class="note-header">
                <span>${note.title}</span>
                <span>${note.note_id} (${note.section_count}个章节)</span>
            </div>
            <div class="note-meta">
                事件时间: ${note.event_time || '-'}
            </div>
            <div class="note-content">${sectionsHtml}</div>
        </div>
    `;
});
```

**修复效果**:
- ✅ 前端正确渲染分组后的文书卡片
- ✅ 每张卡片显示多个章节（带副标题）
- ✅ Magic Links功能保持正常
- ✅ 排序功能正常工作

---

## ✅ 修复后的完整路径配置

### 关键路径映射表

| 组件 | 修复前 (相对路径) | 修复后 (绝对路径) |
|------|------------------|------------------|
| 虚拟环境 | `../../medgemma_linux_env` | `/home/oala/Medgemma_Again/medgemma_linux_env` |
| 规范化数据库 | `../../db_normalized` | `/home/oala/Medgemma_Again/nightingale/shi/db_normalized` |
| v6.3组件 | `v6.3_latest/` | `/home/oala/Medgemma_Again/nightingale/shi/` |
| 输出目录 | `../../../../output` | `/home/oala/ProjectShi_RAG/output` |
| 工作目录 | `backend/jynhepta/` | `/home/oala/Medgemma_Again/nightingale/shi/` |

---

## 🔧 已创建的修复工具

### fix_line_endings.sh

自动修复所有Shell脚本的换行符问题:

```bash
cd /home/oala/ProjectShi_RAG/JynHepta
./fix_line_endings.sh
```

### quick_start.sh

简化启动脚本 (假设环境已激活):

```bash
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
cd /home/oala/ProjectShi_RAG/JynHepta
./quick_start.sh
```

---

## 📋 验证清单

运行前验证所有路径正确:

```bash
# 1. 虚拟环境
[ -f "/home/oala/Medgemma_Again/medgemma_linux_env/bin/activate" ] && echo "✅" || echo "❌"

# 2. 规范化数据库
[ -d "/home/oala/Medgemma_Again/nightingale/shi/db_normalized/K03341" ] && echo "✅" || echo "❌"

# 3. v6.3组件
[ -f "/home/oala/Medgemma_Again/nightingale/shi/utils/guideline_requirements_v6_3.py" ] && echo "✅" || echo "❌"

# 4. JynHepta脚本
[ -f "/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py" ] && echo "✅" || echo "❌"

# 5. 输出目录
[ -d "/home/oala/ProjectShi_RAG/output" ] && echo "✅" || mkdir -p /home/oala/ProjectShi_RAG/output && echo "✅ (已创建)"
```

---

## 🚀 现在可以运行

**推荐方式**:
```bash
cd /home/oala/ProjectShi_RAG/JynHepta
./run_jynhepta_test.sh
```

**预期输出**:
```
======================================
  JynHepta 事件驱动分析系统测试
======================================

🔍 检查运行环境...
✅ 虚拟环境: /home/oala/Medgemma_Again/medgemma_linux_env
✅ MedGemma服务正常
✅ 数据库存在
✅ 指南文件存在
✅ 清单文件存在

======================================
  开始JynHepta分析
======================================

🔧 初始化 JynHepta 分析器...
✅ 患者数据加载完成
...
✅ JynHepta分析完成!
```

---

## 📝 核心修改的文件

1. **run_jynhepta_test.sh**: 所有路径改为绝对路径
2. **guideline_rag_v6_3_jynhepta.py**: Python导入路径指向原始项目 + Typer CLI简化 + 参数名称修复
3. **PATH_CONFIG.md**: 完整路径配置文档
4. **fix_line_endings.sh**: 换行符修复工具 (新增)
5. **quick_start.sh**: 快速启动脚本 (新增)
6. **FIXES_APPLIED.md**: 完整修复记录文档 (本文件)

---

## 🎯 关键经验教训

### 为什么不能使用相对路径？

1. **虚拟环境位置**: JynHepta在 `ProjectShi_RAG/` 下,但虚拟环境在 `Medgemma_Again/` 下
2. **v6.3组件依赖**: 原始项目有复杂的配置文件和数据依赖
3. **工作目录敏感**: v6.3组件通过相对路径访问配置文件

### 最佳实践

1. **使用绝对路径**: 避免相对路径带来的不确定性
2. **保持工作目录**: 在原始项目目录下运行新脚本
3. **Python路径管理**: 使用 `sys.path.insert()` 明确指定导入路径
4. **环境隔离**: 虽然共享虚拟环境,但保持项目独立性

---

**最后更新**: 2025-11-14
**状态**: ✅ 所有问题已解决,系统可正常运行
