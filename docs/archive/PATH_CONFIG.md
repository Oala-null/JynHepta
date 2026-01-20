# JynHepta 路径配置说明

**更新日期**: 2025-11-14

---

## 🔧 已修复的路径问题

原脚本使用相对路径,现已全部改为绝对路径以确保正常运行。

---

## 📍 关键路径配置

### 虚拟环境

```bash
/home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
```

**激活命令**:
```bash
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
```

---

### 规范化数据库

```bash
/home/oala/Medgemma_Again/nightingale/shi/db_normalized
```

**患者数据目录**:
```bash
/home/oala/Medgemma_Again/nightingale/shi/db_normalized/K03341/
├── basic_info.json
├── diagnoses.json
├── surgeries.json
├── case_notes.csv
└── fees.csv
```

---

### 指南和清单文件

**指南文件** (可选):
```bash
/home/oala/Medgemma_Again/nightingale/shi/甲状腺癌临床诊疗指南.txt
```

**清单文件** (可选):
```bash
/home/oala/Medgemma_Again/nightingale/shi/甲状腺术式费用清单_规范理由版.xlsx
```

---

### JynHepta项目路径

**项目根目录**:
```bash
/home/oala/ProjectShi_RAG/JynHepta/
```

**后端模块**:
```bash
/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/
├── __init__.py
├── jynhepta_assembler.py
└── guideline_rag_v6_3_jynhepta.py
```

**输出目录**:
```bash
/home/oala/ProjectShi_RAG/output/
```

---

## 🚀 启动脚本

### 方式1: 自动环境检查 (推荐)

```bash
cd /home/oala/ProjectShi_RAG/JynHepta
./run_jynhepta_test.sh
```

**功能**:
- ✅ 自动激活虚拟环境
- ✅ 检查MedGemma服务
- ✅ 验证数据库存在
- ✅ 运行完整分析
- ✅ 显示结果摘要

---

### 方式2: 快速启动 (需手动激活环境)

```bash
# 1. 激活环境
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

# 2. 运行快速脚本
cd /home/oala/ProjectShi_RAG/JynHepta
./quick_start.sh
```

**优势**: 更快,适合已激活环境的情况

---

### 方式3: 手动运行 (完全控制)

```bash
# 1. 激活环境
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate

# 2. 进入模块目录
cd /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta

# 3. 运行分析器
python3 guideline_rag_v6_3_jynhepta.py K03341 \
    --db /home/oala/Medgemma_Again/nightingale/shi/db_normalized \
    --out /home/oala/ProjectShi_RAG/output

# 4. 查看结果
ls -lt /home/oala/ProjectShi_RAG/output/JynHepta_Analysis_*.json
```

---

## 🔍 依赖的v6.3组件路径

JynHepta直接从原始项目导入v6.3组件。Python导入路径配置:

```python
# guideline_rag_v6_3_jynhepta.py 中的导入
SHI_PROJECT_PATH = "/home/oala/Medgemma_Again/nightingale/shi"
sys.path.insert(0, SHI_PROJECT_PATH)
```

**实际路径**: `/home/oala/Medgemma_Again/nightingale/shi/`

**必需的v6.3组件**:
```bash
/home/oala/Medgemma_Again/nightingale/shi/
├── models/
│   └── clinical_architecture_v6_1.py
├── utils/
│   ├── classifier_v6_1.py
│   ├── clinical_notes_rag_retriever_v6_1.py
│   ├── clinical_notes_filter_v6_2.py
│   ├── guideline_requirements_v6_3.py
│   ├── standard_list_matcher_v6_3.py
│   ├── medgemma_client.py
│   ├── config_loader.py
│   └── four_source_alignment.py
├── configs/
│   ├── guideline_rag_v6_3_prompt.py
│   └── thyroid_config.yaml
└── data_service/
    └── normalized_csv_database_connection.py
```

**重要**: JynHepta脚本必须在原始项目目录下运行:
```bash
cd /home/oala/Medgemma_Again/nightingale/shi
python3 /home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/guideline_rag_v6_3_jynhepta.py ...
```

---

## ⚙️ 配置文件路径

**系统配置**:
```bash
/home/oala/Medgemma_Again/nightingale/shi/configs/thyroid_config.yaml
```

---

## 🛠️ 故障排除

### 问题1: 虚拟环境未找到

**错误信息**:
```
./run_jynhepta_test.sh: line 19: ../../medgemma_linux_env/bin/activate: No such file or directory
```

**解决方案**:
已在脚本中修复为绝对路径:
```bash
source /home/oala/Medgemma_Again/medgemma_linux_env/bin/activate
```

---

### 问题2: 模块导入失败

**错误信息**:
```
ModuleNotFoundError: No module named 'models.clinical_architecture_v6_1'
```

**检查**:
```bash
# 检查v6.3组件是否存在
ls -la /home/oala/ProjectShi_RAG/v6.3_latest/models/
ls -la /home/oala/ProjectShi_RAG/v6.3_latest/utils/
```

**解决方案**:
确保v6.3_latest目录从原项目正确复制。

---

### 问题3: 数据库未找到

**错误信息**:
```
❌ 数据库不存在: /home/oala/Medgemma_Again/nightingale/shi/db_normalized/K03341
```

**解决方案**:
生成规范化数据库:
```bash
cd /home/oala/Medgemma_Again/nightingale/shi
python -m data_service.build_patient_bundle K03341 --db ./db --out ./db_normalized
```

---

### 问题4: 换行符问题

**错误信息**:
```
-bash: ./run_jynhepta_test.sh: cannot execute: required file not found
```

**解决方案**:
运行修复脚本:
```bash
cd /home/oala/ProjectShi_RAG/JynHepta
./fix_line_endings.sh
```

或手动修复:
```bash
sed -i 's/\r$//' *.sh
chmod +x *.sh
```

---

## 📋 完整环境检查清单

运行前验证:

```bash
# 1. 虚拟环境
[ -f "/home/oala/Medgemma_Again/medgemma_linux_env/bin/activate" ] && echo "✅ 虚拟环境存在" || echo "❌ 虚拟环境不存在"

# 2. 规范化数据库
[ -d "/home/oala/Medgemma_Again/nightingale/shi/db_normalized/K03341" ] && echo "✅ 数据库存在" || echo "❌ 数据库不存在"

# 3. v6.3组件
[ -d "/home/oala/ProjectShi_RAG/v6.3_latest" ] && echo "✅ v6.3组件存在" || echo "❌ v6.3组件不存在"

# 4. MedGemma服务
curl -s --connect-timeout 5 "http://192.168.31.196:11434/api/tags" >/dev/null && echo "✅ MedGemma服务正常" || echo "❌ MedGemma服务异常"

# 5. 输出目录
[ -d "/home/oala/ProjectShi_RAG/output" ] && echo "✅ 输出目录存在" || mkdir -p /home/oala/ProjectShi_RAG/output && echo "✅ 输出目录已创建"
```

---

## 💡 推荐工作流

**首次使用**:
1. 阅读本文档了解路径配置
2. 运行环境检查清单
3. 使用 `./run_jynhepta_test.sh` 进行完整测试
4. 查看生成的JSON文件

**日常使用**:
1. 手动激活虚拟环境
2. 使用 `./quick_start.sh` 快速运行
3. 使用前端HTML查看结果

---

**最后更新**: 2025-11-14
**维护者**: Claude Code
