# JynHepta 医疗AI临床分析系统

**版本**: v4.0.2 (Production-Ready)
**架构**: GraphRAG + 临床路径可视化

---

## 项目概述

JynHepta是事件驱动的医疗AI系统，通过GraphRAG知识图谱增强检索和14阶段临床路径可视化，实现临床数据分析与医疗决策支持。

**系统特性**:
- 🚀 GraphRAG知识图谱增强检索 (171节点, 47边)
- 📊 14阶段临床路径可视化 (入院→随访)
- 🤖 NER实体识别 (5类实体自动提取)
- 🔍 Gnosis全局搜索 (Ctrl+F风格全文检索)
- 🔗 Magic Links双向跳转 (3条导航路径)

---

## 快速开始

### Docker部署 (推荐)

```bash
# 1. 配置环境
cp .env.example .env
# 编辑 .env 配置数据库和API密钥

# 2. 启动服务
docker-compose -f scripts/docker/docker-compose.yml up -d

# 3. 验证部署
curl http://localhost:8000/api/v1/health

# 访问服务
# 前端: http://localhost:8080
# API文档: http://localhost:8000/docs
```

### 手动部署

```bash
# 1. 安装依赖
pip install -r requirements/production.txt

# 2. 启动后端
python backend/jynhepta/jynhepta_api.py

# 3. 启动前端 (新终端)
cd frontend && python -m http.server 8000
```

更多部署选项见 [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)

---

## 项目结构

```
JynHepta/
├── .env.example              # 环境变量模板
├── README.md                 # 项目说明 (本文件)
├── LICENSE                   # 许可证
│
├── backend/                  # 后端代码
│   └── jynhepta/
│       ├── guideline_rag_v6_3_jynhepta.py    # 主入口
│       ├── jynhepta_api.py                   # REST API
│       ├── core/
│       │   └── knowledge_graph.py            # 知识图谱
│       └── models/ & utils/                  # 模型和工具
│
├── frontend/                 # 前端
│   ├── JynHepta_Viewer.html   # 14阶段可视化
│   └── static/               # 静态资源
│
├── gnosis/                   # 知识图谱构建器
│   ├── Gnosis_KG_Builder.ipynb
│   └── output/               # 图谱数据
│
├── scripts/                  # 脚本
│   ├── install.sh            # 一键安装
│   └── docker/               # Docker配置
│
├── docs/                     # 文档
│   ├── API.md                # API文档
│   ├── DEPLOYMENT.md         # 部署指南
│   └── CHANGELOG.md          # 版本历史
│
├── tests/                    # 测试
│   ├── unit/                 # 单元测试
│   └── integration/          # 集成测试
│
└── requirements/             # 依赖管理
    ├── base.txt
    └── production.txt
```

---

## API使用示例

### 患者分析

```python
import requests

API_KEY = "sk_your_api_key"
BASE_URL = "http://localhost:8000/api/v1"

# 创建分析任务
response = requests.post(
    f"{BASE_URL}/analysis",
    headers={"X-API-Key": API_KEY},
    json={"patient_id": "J66252"}
)
task_id = response.json()["task_id"]

# 轮询结果 (简化，实际使用WebSocket或回调)
result = requests.get(
    f"{BASE_URL}/results/{task_id}",
    headers={"X-API-Key": API_KEY}
).json()

print(f"总金额: ¥{result['metadata']['total_amount']:,}")
print(f"完成阶段: {result['clinical_pathway']['completed_stages']}/14")
```

### 知识图谱查询

```python
# 扩展概念
response = requests.post(
    f"{BASE_URL}/knowledge-graph/expand",
    headers={"X-API-Key": API_KEY},
    json={
        "query_text": "甲状腺手术需要哪些器械",
        "max_hops": 2
    }
)

for concept in response.json()["expanded_concepts"]:
    print(f"{concept['name']}: {concept['relevance']:.2f}")
```

完整API文档见 [docs/API.md](docs/API.md)

---

## 技术栈

| 组件 | 技术 | 版本 |
|------|------|------|
| **后端** | Python + FastAPI | 3.9+ |
| **知识图谱** | NetworkX → Neo4j | 3.2+ |
| **LLM** | MedGemma 27B | Ollama |
| **向量检索** | PubMedBERT + BGE | - |
| **前端** | Pure HTML/CSS/JS | ES6+ |
| **数据库** | Neo4j + Redis | 5.14+ |
| **部署** | Docker + Docker Compose | - |

---

## 文档索引

| 文档 | 位置 | 说明 |
|------|------|------|
| API文档 | [docs/API.md](docs/API.md) | REST API说明 |
| 部署指南 | [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | 生产部署 |
| 版本历史 | [docs/CHANGELOG.md](docs/CHANGELOG.md) | v1.0 → v4.0.2 |
| 知识图谱 | [gnosis/README.md](gnosis/README.md) | Gnosis构建器 |
| 技术架构 | [TECHNICAL.md](TECHNICAL.md) | 详细技术说明 |

---

## 系统要求

- **CPU**: 4核心 (推荐8核心)
- **内存**: 8GB (推荐16GB)
- **磁盘**: 50GB (推荐100GB)
- **网络**: 访问 MedGemma (http://192.168.31.196:11434)
- **系统**: Ubuntu 20.04+ / CentOS 8+

---

## 配置说明

核心配置在 `.env` 文件:

```bash
# MedGemma
MEDGEMMA_ENDPOINT=http://192.168.31.196:11434/v1
MEDGEMMA_MODEL=alibayram/medgemma:27b

# Neo4j
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password

# 性能调优
BATCH_SIZE=20
SEMANTIC_MATCH_THRESHOLD=0.35
MAX_WORKERS=4
```

完整配置说明见 [.env.example](.env.example)

---

## 测试

```bash
# 运行全量测试
bash scripts/test_all.sh

# 单元测试
pytest tests/unit/

# 集成测试
pytest tests/integration/
```

---

## 故障排查

| 问题 | 解决方案 |
|------|----------|
| ModuleNotFoundError | 工作目录错误: `cd /home/oala/.../shi` |
| MedGemma Timeout | 检查服务: `curl http://192.168.31.196:11434/api/tags` |
| Neo4j连接失败 | 检查端口: `ss -tuln \| grep 7687` |
| 内存不足 | 减小 BATCH_SIZE (20 → 10) |

完整故障排查见 [docs/DEPLOYMENT.md#故障排查](docs/DEPLOYMENT.md)

---

## 许可证

Apache License 2.0 - 详见 [LICENSE](LICENSE) 文件

---

## 版本历史

**最新版本**: v4.0.2 (2025-01-20)
- 🎉 Gnosis全局搜索满血复活 (Ctrl+F风格)
- ✨ 精准跳转到Magic Link元素
- 🚀 14阶段临床路径可视化

完整版本历史见 [docs/CHANGELOG.md](docs/CHANGELOG.md)

---

<div align="center">

**🏥 JynHepta医疗AI临床分析系统 v4.0.2**

*让医疗数据分析更智能、更高效、更透明*

</div>
