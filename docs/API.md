# JynHepta REST API 文档

**版本**: 1.0.0
**协议**: REST/JSON
**OpenAPI**: 3.0.3

---

## 📋 目录

1. [简介](#简介)
2. [快速开始](#快速开始)
3. [认证](#认证)
4. [错误处理](#错误处理)
5. [端点](#端点)
6. [数据模型](#数据模型)

---

## 简介

JynHepta医疗AI系统提供了一套完整的REST API，支持患者数据分析、知识图谱查询、实体识别等功能。

**核心功能**:
- 患者临床分析
- 知识图谱操作
- NER实体识别
- 全文本搜索
- 14阶段临床路径可视化

---

## 快速开始

### 1. 获取API密钥

```bash
curl -X POST http://localhost:8000/api/v1/auth/api-key \
  -H "Content-Type: application/json" \
  -d '{
    "email": "your@email.com",
    "password": "your_password"
  }'
```

**响应**:
```json
{
  "api_key": "sk_1234567890abcdef",
  "expires_at": "2025-12-31T23:59:59Z"
}
```

### 2. 创建分析任务

```bash
curl -X POST http://localhost:8000/api/v1/analysis \
  -H "X-API-Key: sk_1234567890abcdef" \
  -H "Content-Type: application/json" \
  -d '{
    "patient_id": "J66252",
    "enable_ner": true,
    "enable_graphrag": true
  }'
```

**响应**:
```json
{
  "task_id": "task_abc123",
  "status": "queued",
  "estimated_time": 300,
  "links": {
    "status": "/api/v1/tasks/task_abc123",
    "result": "/api/v1/results/task_abc123"
  }
}
```

---

## 认证

### API密钥认证

所有API请求（除文档和Health端点外）都需要在请求头中包含API密钥：

**Header**: `X-API-Key: sk_your_api_key_here`

**示例**:
```bash
curl -X GET http://localhost:8000/api/v1/patients \
  -H "X-API-Key: sk_your_api_key_here"
```

---

## 错误处理

### 错误响应格式

所有错误响应都遵循以下格式：

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "错误描述",
    "details": {
      "field": "错误细节信息"
    }
  }
}
```

### HTTP状态码

| 状态码 | 描述 |
|--------|------|
| 200 | 成功 |
| 201 | 创建成功 |
| 400 | 请求参数错误 |
| 401 | 未认证/认证失败 |
| 403 | 权限不足 |
| 404 | 资源未找到 |
| 429 | 请求过于频繁 |
| 500 | 服务器内部错误 |
| 503 | 服务不可用 |

### 常见错误码

| 错误码 | HTTP状态 | 描述 |
|--------|----------|------|
| `PATIENT_NOT_FOUND` | 404 | 患者不存在 |
| `INVALID_INPUT` | 400 | 请求参数无效 |
| `NER_FAILED` | 500 | 实体识别失败 |
| `GRAPH_ERROR` | 500 | 知识图谱错误 |
| `ANALYSIS_TIMEOUT` | 504 | 分析超时 |
| `API_KEY_INVALID` | 401 | API密钥无效 |
| `RATE_LIMIT_EXCEEDED` | 429 | 超过速率限制 |

---

## 端点

### 1. 患者分析 API

#### 1.1 创建分析任务

创建一个新的患者分析任务。

**Endpoint**: `POST /api/v1/analysis`

**请求体**:

```json
{
  "patient_id": "J66252",
  "enable_ner": true,
  "enable_graphrag": true,
  "output_format": ["json", "html"]
}
```

**参数说明**:

| 参数 | 类型 | 是否必填 | 描述 |
|------|------|----------|------|
| `patient_id` | string | 是 | 患者ID |
| `enable_ner` | boolean | 否 | 是否启用NER (默认: true) |
| `enable_graphrag` | boolean | 否 | 是否启用GraphRAG (默认: true) |
| `output_format` | array | 否 | 输出格式 (默认: ["json"]) |

**响应**:

```json
{
  "task_id": "task_abc123",
  "status": "queued",
  "estimated_time": 300,
  "created_at": "2025-01-20T10:00:00Z",
  "links": {
    "status": "/api/v1/tasks/task_abc123",
    "result": "/api/v1/results/task_abc123"
  }
}
```

**状态码**: 202 (Accepted)

---

#### 1.2 查询任务状态

查询分析任务的状态和进度。

**Endpoint**: `GET /api/v1/tasks/{task_id}`

**路径参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `task_id` | string | 任务ID |

**响应**:

```json
{
  "task_id": "task_abc123",
  "status": "completed",
  "progress": 100,
  "created_at": "2025-01-20T10:00:00Z",
  "started_at": "2025-01-20T10:01:00Z",
  "completed_at": "2025-01-20T10:05:00Z",
  "result_url": "/api/v1/results/task_abc123"
}
```

**状态说明**:

| 状态 | 描述 |
|------|------|
| `queued` | 等待处理 |
| `running` | 正在处理 |
| `completed` | 处理完成 |
| `failed` | 处理失败 |

**状态码**: 200 (OK)

---

#### 1.3 获取分析结果

获取已完成分析任务的结果。

**Endpoint**: `GET /api/v1/results/{task_id}`

**路径参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `task_id` | string | 任务ID |

**响应**:

```json
{
  "patient_id": "J66252",
  "analysis_date": "2025-01-20T10:05:00Z",
  "metadata": {
    "total_notes": 152,
    "total_fees": 117,
    "total_amount": 18542.00,
    "processing_time": 300,
    "ner_entities_found": 45,
    "graphrag_expansions": 23
  },
  "clinical_pathway": {
    "completed_stages": 4,
    "total_stages": 14,
    "completion_rate": 0.28,
    "stages": [
      {
        "stage_id": 0,
        "stage_name": "病人入院登记",
        "status": "completed",
        "notes": [...],
        "fees": [...]
      },
      ...
    ]
  },
  "context_bundles": [...],
  "knowledge_graph": {
    "nodes": 171,
    "edges": 47,
    "graphml_url": "/api/v1/graphs/task_abc123.graphml"
  }
}
```

**状态码**: 200 (OK)

---

### 2. 知识图谱 API

#### 2.1 查询节点

获取知识图谱中指定节点的详细信息。

**Endpoint**: `GET /api/v1/knowledge-graph/nodes/{node_id}`

**路径参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `node_id` | string | 节点ID或名称 |

**查询参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `relation_types` | string | 关系类型过滤 (逗号分隔) |

**响应**:

```json
{
  "node_id": "切开",
  "label": "CONCEPT",
  "properties": {
    "description": "使用器械切开组织",
    "category": "手术动作",
    "created_at": "2025-01-20T08:00:00Z"
  },
  "relationships": [
    {
      "type": "USUALLY_USES",
      "target": {
        "id": "高频电刀",
        "label": "MATERIAL"
      },
      "properties": {
        "frequency": 0.85,
        "confidence": 0.92
      }
    },
    {
      "type": "REQUIRES",
      "target": {
        "id": "超声刀",
        "label": "MATERIAL"
      },
      "properties": {
        "strength": 0.8
      }
    }
  ],
  "degree_centrality": 8,
  "betweenness_centrality": 0.12
}
```

**状态码**: 200 (OK)

---

#### 2.2 查询路径

查找两个节点之间的所有路径。

**Endpoint**: `POST /api/v1/knowledge-graph/paths`

**请求体**:

```json
{
  "start_node": "甲状腺癌根治术",
  "end_node": "丙泊酚",
  "max_depth": 3,
  "relation_types": ["REQUIRES", "USUALLY_USES"],
  "max_paths": 10
}
```

**参数说明**:

| 参数 | 类型 | 是否必填 | 描述 |
|------|------|----------|------|
| `start_node` | string | 是 | 起始节点 |
| `end_node` | string | 是 | 目标节点 |
| `max_depth` | integer | 否 | 最大深度 (默认: 3) |
| `relation_types` | array | 否 | 关系类型过滤 |
| `max_paths` | integer | 否 | 最大路径数量 (默认: 10) |

**响应**:

```json
{
  "paths": [
    {
      "nodes": ["甲状腺癌根治术", "全身麻醉", "丙泊酚"],
      "relationships": [
        {
          "type": "REQUIRES",
          "from": "甲状腺癌根治术",
          "to": "全身麻醉"
        },
        {
          "type": "REQUIRES",
          "from": "全身麻醉",
          "to": "丙泊酚"
        }
      ],
      "confidence": 0.92,
      "path_length": 2
    }
  ],
  "total_paths": 1
}
```

**状态码**: 200 (OK)

---

#### 2.3 概念扩展

基于知识图谱扩展查询概念。

**Endpoint**: `POST /api/v1/knowledge-graph/expand`

**请求体**:

```json
{
  "query_text": "甲状腺手术需要哪些器械",
  "max_hops": 2,
  "relation_types": ["REQUIRES", "USUALLY_USES"],
  "target_labels": ["MATERIAL", "DRUG"],
  "concept_limit": 20
}
```

**参数说明**:

| 参数 | 类型 | 是否必填 | 描述 |
|------|------|----------|------|
| `query_text` | string | 是 | 查询文本 |
| `max_hops` | integer | 否 | 最大跳跃数 (默认: 2) |
| `relation_types` | array | 否 | 关系类型过滤 |
| `target_labels` | array | 否 | 目标节点类型 |
| `concept_limit` | integer | 否 | 返回概念数量 (默认: 20) |

**响应**:

```json
{
  "query": "甲状腺手术需要哪些器械",
  "expanded_concepts": [
    {
      "name": "高频电刀",
      "type": "MATERIAL",
      "relevance": 0.95,
      "path": ["甲状腺癌根治术", "切开", "高频电刀"],
      "reasoning": "通过"REQUIRES"关系链找到"
    },
    {
      "name": "超声刀",
      "type": "MATERIAL",
      "relevance": 0.88
    },
    {
      "name": "引流管",
      "type": "MATERIAL",
      "relevance": 0.82
    }
  ],
  "total_concepts": 3
}
```

**状态码**: 200 (OK)

---

### 3. 实体识别 API

#### 3.1 批量实体识别

对多个文本进行批量NER实体识别。

**Endpoint**: `POST /api/v1/ner/batch`

**请求体**:

```json
{
  "texts": [
    "患者行甲状腺癌根治术，术中使用超声刀",
    "病理检查结果显示甲状腺乳头状癌"
  ],
  "entity_types": ["PROCEDURE", "DIAGNOSIS", "MATERIAL"],
  "batch_size": 20,
  "confidence_threshold": 0.6
}
```

**参数说明**:

| 参数 | 类型 | 是否必填 | 描述 |
|------|------|----------|------|
| `texts` | array | 是 | 待识别文本列表 |
| `entity_types` | array | 否 | 实体类型过滤 |
| `batch_size` | integer | 否 | 批处理大小 (默认: 20) |
| `confidence_threshold` | float | 否 | 置信度阈值 (默认: 0.6) |

**响应**:

```json
{
  "results": [
    {
      "text": "患者行甲状腺癌根治术，术中使用超声刀",
      "entities": [
        {
          "text": "甲状腺癌根治术",
          "type": "PROCEDURE",
          "start": 3,
          "end": 10,
          "confidence": 0.95
        },
        {
          "text": "超声刀",
          "type": "MATERIAL",
          "start": 16,
          "end": 19,
          "confidence": 0.88
        }
      ]
    }
  ],
  "processing_time_ms": 1500,
  "total_entities": 2
}
```

**状态码**: 200 (OK)

---

### 4. 患者数据 API

#### 4.1 患者列表

获取患者列表，支持分页和过滤。

**Endpoint**: `GET /api/v1/patients`

**查询参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `page` | integer | 页码 (默认: 1) |
| `size` | integer | 每页数量 (默认: 20) |
| `status` | string | 状态过滤 |
| `created_after` | string | 创建时间过滤 |

**响应**:

```json
{
  "total": 150,
  "page": 1,
  "size": 20,
  "patients": [
    {
      "patient_id": "J66252",
      "status": "analyzed",
      "total_notes": 152,
      "total_fees": 117,
      "created_at": "2025-01-20T08:00:00Z",
      "last_analyzed": "2025-01-20T10:05:00Z",
      "metadata": {
        "total_amount": 18542.00,
        "completion_rate": 0.28
      }
    }
  ],
  "links": {
    "next": "/api/v1/patients?page=2",
    "prev": null
  }
}
```

**状态码**: 200 (OK)

---

#### 4.2 获取患者详情

获取指定患者的详细信息。

**Endpoint**: `GET /api/v1/patients/{patient_id}`

**路径参数**:

| 参数 | 类型 | 描述 |
|------|------|------|
| `patient_id` | string | 患者ID |

**响应**:

```json
{
  "patient_id": "J66252",
  "status": "analyzed",
  "created_at": "2025-01-20T08:00:00Z",
  "last_analyzed": "2025-01-20T10:05:00Z",
  "metadata": {
    "total_notes": 152,
    "total_fees": 117,
    "total_amount": 18542.00,
    "analysis_version": "4.0.2"
  },
  "summary": {
    "primary_diagnosis": "甲状腺癌",
    "primary_procedure": "甲状腺癌根治术"
  }
}
```

**状态码**: 200 (OK)

---

### 5. 全文搜索 API

#### 5.1 Gnosis搜索

执行全文搜索并返回相关匹配。

**Endpoint**: `POST /api/v1/search/gnosis`

**请求体**:

```json
{
  "query": "皮肤",
  "patient_id": "J66252",
  "search_type": "fulltext",
  "max_results": 50,
  "include_recommendations": true
}
```

**参数说明**:

| 参数 | 类型 | 是否必填 | 描述 |
|------|------|----------|------|
| `query` | string | 是 | 搜索关键词 |
| `patient_id` | string | 否 | 患者ID限制 |
| `search_type` | string | 否 | 搜索类型 (fulltext/entity/graph) |
| `max_results` | integer | 否 | 最大结果数 (默认: 50) |
| `include_recommendations` | boolean | 否 | 是否包含推荐 (默认: true) |

**响应**:

```json
{
  "query": "皮肤",
  "total_matches": 10,
  "matches": [
    {
      "type": "note",
      "id": "note_001",
      "title": "手术记录",
      "section": "手术过程",
      "context": "...甲状腺上极血管...",
      "highlight": "皮肤",
      "position": 156,
      "confidence": 0.95,
      "magic_link": "magiclink_123"
    }
  ],
  "recommendations": [
    {
      "type": "prev",
      "label": "消毒铺巾",
      "link": "magiclink_122"
    },
    {
      "type": "next",
      "label": "切开皮肤",
      "link": "magiclink_124"
    }
  ]
}
```

**状态码**: 200 (OK)

---

### 6. 系统监控 API

#### 6.1 健康检查

检查系统健康状况。

**Endpoint**: `GET /api/v1/health`

**响应**:

```json
{
  "status": "healthy",
  "timestamp": "2025-01-20T10:00:00Z",
  "services": {
    "api": "healthy",
    "database": "healthy",
    "cache": "healthy",
    "medgemma": "healthy"
  },
  "version": "4.0.2",
  "uptime": "2h 15m 30s"
}
```

**状态码**: 200 (OK)

---

## 数据模型

### PatientAnalysis Model

```typescript
interface PatientAnalysis {
  patient_id: string;
  analysis_date: string; // ISO 8601
  metadata: {
    total_notes: number;
    total_fees: number;
    total_amount: number;
    processing_time: number;
    ner_entities_found: number;
    graphrag_expansions: number;
  };
  clinical_pathway: {
    completed_stages: number;
    total_stages: number;
    completion_rate: number;
    stages: ClinicalStage[];
  };
  context_bundles: ContextBundle[];
  knowledge_graph: {
    nodes: number;
    edges: number;
    graphml_url: string;
  };
}
```

### KnowledgeGraphNode Model

```typescript
interface KnowledgeGraphNode {
  node_id: string;
  label: string; // CONCEPT, PROCEDURE, MATERIAL, DRUG, EXAM, ANATOMY
  properties: Record<string, any>;
  relationships: Relationship[];
  degree_centrality?: number;
  betweenness_centrality?: number;
}
```

### NerEntity Model

```typescript
interface NerEntity {
  text: string;
  type: 'PROCEDURE' | 'TEST' | 'MEDICATION' | 'ANATOMY' | 'DIAGNOSIS';
  start: number; // 字符起始位置
  end: number;   // 字符结束位置
  confidence: number; // 0-1
}
```

---

## 速率限制

| 端点 | 限制 | 窗口 |
|------|------|------|
| 所有API | 60请求/分钟 | 1分钟 |
| 知识图谱查询 | 100请求/分钟 | 1分钟 |
| NER批量识别 | 10请求/分钟 | 1分钟 |

**响应头**:
```
X-RateLimit-Limit: 60
X-RateLimit-Remaining: 59
X-RateLimit-Reset: 1640995200
```

---

## 常见示例

### 示例 1: 完整患者分析流程

```python
import requests
import time

API_KEY = "sk_your_api_key"
BASE_URL = "http://localhost:8000/api/v1"
headers = {"X-API-Key": API_KEY}

# 1. 创建分析任务
response = requests.post(
    f"{BASE_URL}/analysis",
    headers=headers,
    json={"patient_id": "J66252"}
)
task_id = response.json()["task_id"]

# 2. 等待完成
while True:
    status = requests.get(
        f"{BASE_URL}/tasks/{task_id}",
        headers=headers
    ).json()

    if status["status"] == "completed":
        break
    elif status["status"] == "failed":
        raise Exception("分析失败")

    print(f"进度: {status['progress']}%")
    time.sleep(5)

# 3. 获取结果
result = requests.get(
    f"{BASE_URL}/results/{task_id}",
    headers=headers
).json()

print(f"总金额: ¥{result['metadata']['total_amount']:,}")
```

### 示例 2: 知识图谱查询

```python
# 查询相关概念
response = requests.post(
    f"{BASE_URL}/knowledge-graph/expand",
    headers=headers,
    json={
        "query_text": "甲状腺手术器械",
        "max_hops": 2
    }
)

concepts = response.json()["expanded_concepts"]
for concept in concepts:
    print(f"{concept['name']}: {concept['relevance']}")
```

---

## 变更日志

| 版本 | 日期 | 变更内容 |
|------|------|----------|
| 1.0.0 | 2025-01-20 | 初始版本 |

---

## 支持与联系

**文档版本**: 1.0.0
**最后更新**: 2025-01-20

**技术支持**: support@your-org.com
**文档链接**: https://github.com/your-org/JynHepta/docs/API.md
**Swagger UI**: http://localhost:8000/docs (本地部署)
