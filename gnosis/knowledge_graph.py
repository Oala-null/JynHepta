#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
医学知识图谱管理器 - Neo4j-Ready Architecture v3.0

功能:
1. 严格Schema定义 (NodeLabel + RelType Enums)
2. 类Neo4j接口设计 (Node/Relation/Property)
3. 图游走匹配 (Graph Walking for Query Expansion)
4. 种子数据初始化 (手术场景核心知识)

设计原则:
- 底层: NetworkX内存图 (开发阶段)
- 接口: 模拟图数据库操作，方便未来迁移Neo4j
- Schema: 强类型，禁止硬编码字符串

作者: Claude Code
日期: 2025-12-03
版本: v3.0
"""

from __future__ import annotations

import logging
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple
from collections import defaultdict

import networkx as nx

logger = logging.getLogger(__name__)


# ============================================================
# Schema 定义 (Ontology)
# ============================================================

class NodeLabel(Enum):
    """
    节点标签枚举 - 医学领域本体

    类Neo4j Label定义，强类型约束
    """
    CONCEPT = "Concept"       # 抽象医学概念 (如 "止血", "切开", "缝合")
    PROCEDURE = "Procedure"   # 具体手术/操作 (如 "甲状腺癌根治术")
    MATERIAL = "Material"     # 耗材/器械 (如 "超声刀头", "止血纱布")
    DRUG = "Drug"             # 药物 (如 "血凝酶", "丙泊酚")
    EXAM = "Exam"             # 检查/检验 (如 "B超", "病理检查")
    ANATOMY = "Anatomy"       # 解剖部位 (如 "甲状腺", "左叶")


class RelType(Enum):
    """
    关系类型枚举 - 医学领域关系本体

    类Neo4j Relationship定义，语义明确
    """
    IS_SYNONYM = "IS_SYNONYM"           # 同义词 (B超 <-> 彩超)
    REQUIRES = "REQUIRES"               # 强依赖/必需 (根治术 -> 全身麻醉)
    USUALLY_USES = "USUALLY_USES"       # 弱依赖/常用工具 (切开 -> 高频电刀)
    IS_A = "IS_A"                       # 上下位/分类 (左甲状腺切除 IS_A 甲状腺切除)
    HAS_ITEM = "HAS_ITEM"               # 概念 -> 实际收费项的映射
    PART_OF = "PART_OF"                 # 部分-整体 (左叶 PART_OF 甲状腺)
    TREATS = "TREATS"                   # 治疗关系 (药物 TREATS 症状)
    EXAMINES = "EXAMINES"               # 检查关系 (B超 EXAMINES 甲状腺)


# ============================================================
# 医学知识图谱管理器
# ============================================================

class MedicalGraphManager:
    """
    医学知识图谱管理器 - GraphRAG核心引擎

    设计模式:
    - Repository Pattern: 封装图谱存储和查询
    - Builder Pattern: 种子数据初始化
    - Strategy Pattern: 支持不同图游走策略

    未来迁移路径:
    1. 当前: NetworkX (内存图，快速原型)
    2. 未来: Neo4j (生产级图数据库)
    3. 迁移成本: 仅需替换底层存储，接口不变
    """

    def __init__(self, auto_initialize: bool = True):
        """
        初始化图谱管理器

        Args:
            auto_initialize: 是否自动加载种子数据
        """
        # 底层图存储 (NetworkX DiGraph)
        self.graph = nx.DiGraph()

        # 节点索引: {node_name: {label, props}}
        self._node_index: Dict[str, Dict[str, Any]] = {}

        # 关系索引: {(source, target, rel_type): {props}}
        self._edge_index: Dict[Tuple[str, str, str], Dict[str, Any]] = {}

        # 反向索引: {label: [node_names]}
        self._label_index: Dict[NodeLabel, Set[str]] = defaultdict(set)

        # 统计信息
        self.stats = {
            "node_count": 0,
            "edge_count": 0,
            "label_distribution": {},
            "relation_distribution": {},
        }

        logger.info("医学知识图谱管理器初始化完成 (后端: NetworkX)")

        if auto_initialize:
            self._initialize_seed_data()

    # --------------------------------------------------------
    # Node Operations (类Neo4j接口)
    # --------------------------------------------------------

    def add_medical_node(
        self,
        name: str,
        label: NodeLabel,
        **props
    ) -> bool:
        """
        添加医学节点 (类似 Neo4j CREATE)

        Args:
            name: 节点名称 (唯一标识)
            label: 节点标签 (NodeLabel枚举)
            **props: 节点属性 (如 category, description, synonyms等)

        Returns:
            bool: 是否成功添加 (重复节点返回False)

        Example:
            >>> graph.add_medical_node("超声刀头", NodeLabel.MATERIAL,
            ...                       category="手术器械", price_range="3000-5000")
        """
        if name in self._node_index:
            logger.debug(f"节点已存在: {name}")
            return False

        # 添加节点到图
        self.graph.add_node(name)

        # 更新索引
        node_data = {
            "label": label,
            "name": name,
            **props
        }
        self._node_index[name] = node_data
        self._label_index[label].add(name)

        # 更新统计
        self.stats["node_count"] += 1
        self.stats["label_distribution"][label.value] = \
            self.stats["label_distribution"].get(label.value, 0) + 1

        logger.debug(f"添加节点: {name} [{label.value}]")
        return True

    def get_node(self, name: str) -> Optional[Dict[str, Any]]:
        """
        获取节点信息 (类似 Neo4j MATCH)

        Args:
            name: 节点名称

        Returns:
            节点数据字典，不存在则返回None
        """
        return self._node_index.get(name)

    def get_nodes_by_label(self, label: NodeLabel) -> List[str]:
        """
        按标签获取所有节点 (类似 Neo4j MATCH (n:Label))

        Args:
            label: 节点标签

        Returns:
            节点名称列表
        """
        return list(self._label_index.get(label, set()))

    # --------------------------------------------------------
    # Relation Operations (类Neo4j接口)
    # --------------------------------------------------------

    def add_relation(
        self,
        source: str,
        target: str,
        rel_type: RelType,
        bidirectional: bool = False,
        **props
    ) -> bool:
        """
        添加关系边 (类似 Neo4j CREATE/MERGE)

        Args:
            source: 起始节点名称
            target: 目标节点名称
            rel_type: 关系类型 (RelType枚举)
            bidirectional: 是否双向关系 (如同义词)
            **props: 关系属性 (如 weight, confidence等)

        Returns:
            bool: 是否成功添加

        Example:
            >>> graph.add_relation("切开", "高频电刀", RelType.USUALLY_USES,
            ...                   weight=0.8, confidence="high")
        """
        # 确保源和目标节点存在
        if source not in self._node_index or target not in self._node_index:
            logger.warning(f"关系添加失败: 节点不存在 ({source} -> {target})")
            return False

        # 添加边到图
        edge_key = (source, target, rel_type.value)
        if edge_key in self._edge_index:
            logger.debug(f"关系已存在: {source} -[{rel_type.value}]-> {target}")
            return False

        self.graph.add_edge(source, target, rel_type=rel_type.value, **props)

        # 更新索引
        edge_data = {
            "rel_type": rel_type,
            **props
        }
        self._edge_index[edge_key] = edge_data

        # 更新统计
        self.stats["edge_count"] += 1
        self.stats["relation_distribution"][rel_type.value] = \
            self.stats["relation_distribution"].get(rel_type.value, 0) + 1

        logger.debug(f"添加关系: {source} -[{rel_type.value}]-> {target}")

        # 双向关系处理 (如同义词)
        if bidirectional:
            reverse_key = (target, source, rel_type.value)
            if reverse_key not in self._edge_index:
                self.graph.add_edge(target, source, rel_type=rel_type.value, **props)
                self._edge_index[reverse_key] = edge_data
                self.stats["edge_count"] += 1
                logger.debug(f"添加反向关系: {target} -[{rel_type.value}]-> {source}")

        return True

    # --------------------------------------------------------
    # Graph Walking & Query Expansion (核心方法)
    # --------------------------------------------------------

    def get_related_concepts(
        self,
        entity_text: str,
        relation_types: Optional[List[RelType]] = None,
        target_labels: Optional[List[NodeLabel]] = None,
        max_hops: int = 2,
        include_synonyms: bool = True
    ) -> List[Dict[str, Any]]:
        """
        图游走查询 - 核心方法 (GraphRAG Query Expansion)

        功能: 从给定实体出发，沿指定关系类型游走，获取相关概念

        Args:
            entity_text: 起始实体文本 (如 "切开", "止血")
            relation_types: 允许的关系类型列表 (None表示所有类型)
            target_labels: 目标节点标签过滤 (如只要MATERIAL, DRUG)
            max_hops: 最大跳数 (1-hop或2-hop)
            include_synonyms: 是否包含同义词扩展

        Returns:
            相关概念列表，每项包含:
            {
                "name": str,          # 节点名称
                "label": NodeLabel,   # 节点标签
                "distance": int,      # 距离(跳数)
                "path": List[str],    # 路径
                "rel_type": str,      # 关系类型
                "props": dict         # 节点属性
            }

        Example:
            >>> # 查询 "止血" 相关的材料和药物
            >>> results = graph.get_related_concepts(
            ...     "止血",
            ...     relation_types=[RelType.USUALLY_USES],
            ...     target_labels=[NodeLabel.MATERIAL, NodeLabel.DRUG],
            ...     max_hops=1
            ... )
            >>> # 预期结果: [{"name": "止血纱布", ...}, {"name": "血凝酶", ...}]
        """
        # Step 1: 同义词扩展
        start_nodes = [entity_text]
        if include_synonyms:
            synonyms = self._get_synonyms(entity_text)
            start_nodes.extend(synonyms)
            if synonyms:
                logger.debug(f"同义词扩展: {entity_text} -> {synonyms}")

        # Step 2: 图游走 (BFS多源最短路径)
        results = []
        visited = set()

        for start in start_nodes:
            if start not in self._node_index:
                continue

            # BFS队列: (current_node, distance, path)
            queue = [(start, 0, [start])]
            local_visited = {start}

            while queue:
                current, dist, path = queue.pop(0)

                # 超过最大跳数
                if dist >= max_hops:
                    continue

                # 遍历出边
                for neighbor in self.graph.successors(current):
                    if neighbor in visited or neighbor in local_visited:
                        continue

                    # 获取边数据
                    edge_data = self.graph[current][neighbor]
                    rel_type_str = edge_data.get("rel_type")

                    # 关系类型过滤
                    if relation_types:
                        if not any(rt.value == rel_type_str for rt in relation_types):
                            continue

                    # 目标节点标签过滤
                    neighbor_data = self._node_index.get(neighbor)
                    if not neighbor_data:
                        continue

                    neighbor_label = neighbor_data["label"]
                    if target_labels:
                        if neighbor_label not in target_labels:
                            # 不是目标类型，但可以继续游走
                            if dist + 1 < max_hops:
                                queue.append((neighbor, dist + 1, path + [neighbor]))
                                local_visited.add(neighbor)
                            continue

                    # 找到目标节点
                    if neighbor not in visited:
                        results.append({
                            "name": neighbor,
                            "label": neighbor_label,
                            "distance": dist + 1,
                            "path": path + [neighbor],
                            "rel_type": rel_type_str,
                            "props": {k: v for k, v in neighbor_data.items()
                                     if k not in ["label", "name"]}
                        })
                        visited.add(neighbor)

                    # 继续游走
                    if dist + 1 < max_hops:
                        queue.append((neighbor, dist + 1, path + [neighbor]))
                        local_visited.add(neighbor)

        logger.info(f"图游走查询: '{entity_text}' -> {len(results)} 个相关概念")
        return results

    def _get_synonyms(self, entity_text: str) -> List[str]:
        """
        获取同义词 (通过IS_SYNONYM关系)

        Args:
            entity_text: 实体文本

        Returns:
            同义词列表
        """
        if entity_text not in self._node_index:
            return []

        synonyms = []
        for neighbor in self.graph.successors(entity_text):
            edge_data = self.graph[entity_text][neighbor]
            if edge_data.get("rel_type") == RelType.IS_SYNONYM.value:
                synonyms.append(neighbor)

        # 反向同义词
        for predecessor in self.graph.predecessors(entity_text):
            edge_data = self.graph[predecessor][entity_text]
            if edge_data.get("rel_type") == RelType.IS_SYNONYM.value:
                synonyms.append(predecessor)

        return synonyms

    def get_expanded_concepts(
        self,
        keyword: str,
        hops: int = 2
    ) -> List[Dict[str, Any]]:
        """
        获取扩展概念 - 简化接口 (v4.0)

        功能: 从关键词出发，获取图谱中所有相关的概念（包括同义词、工具、子件）

        Args:
            keyword: 关键词 (如 "切开", "止血", "超声刀")
            hops: 跳数 (1或2)

        Returns:
            扩展概念列表，每项包含:
            {
                "name": str,          # 概念名称
                "type": str,          # 节点类型 (Concept/Material/Drug等)
                "distance": int,      # 距离(跳数)
                "relation": str,      # 关系类型
                "weight": float       # 权重 (如果有)
            }

        Example:
            >>> # 查询 "切开" 相关概念
            >>> graph.get_expanded_concepts("切开", hops=2)
            >>> # 返回: [
            >>> #   {"name": "高频电刀", "type": "Material", "distance": 1, ...},
            >>> #   {"name": "超声刀", "type": "Material", "distance": 1, ...},
            >>> #   {"name": "超声刀头", "type": "Material", "distance": 2, ...}
            >>> # ]
        """
        # 调用 get_related_concepts，无类型和关系限制
        results = self.get_related_concepts(
            entity_text=keyword,
            relation_types=None,  # 所有关系类型
            target_labels=None,   # 所有节点类型
            max_hops=hops,
            include_synonyms=True
        )

        # 简化输出格式
        expanded = []
        for r in results:
            # 提取权重（如果有）
            weight = r.get("props", {}).get("weight", 1.0)

            expanded.append({
                "name": r["name"],
                "type": r["label"].value,  # Enum转字符串
                "distance": r["distance"],
                "relation": r.get("rel_type", "RELATED"),
                "weight": weight
            })

        return expanded

    # --------------------------------------------------------
    # 种子数据初始化 (Seed Data Initialization)
    # --------------------------------------------------------

    def _initialize_seed_data(self):
        """
        初始化种子数据 - 手术场景核心知识图谱

        覆盖场景:
        1. 甲状腺手术核心流程 (切开、止血、缝合)
        2. 手术器械和耗材 (电刀、超声刀、缝线)
        3. 麻醉和药物 (丙泊酚、全麻)
        4. 检查检验 (B超、病理)
        """
        logger.info("开始初始化种子数据...")

        # ========== 1. 手术/操作节点 (PROCEDURE) ==========

        # 主手术
        self.add_medical_node(
            "甲状腺癌根治术", NodeLabel.PROCEDURE,
            category="手术", level="三级手术"
        )
        self.add_medical_node(
            "甲状腺癌扩大根治术", NodeLabel.PROCEDURE,
            category="手术", level="四级手术"
        )
        self.add_medical_node(
            "甲状腺部分切除术", NodeLabel.PROCEDURE,
            category="手术", level="二级手术"
        )
        self.add_medical_node(
            "甲状腺全切除术", NodeLabel.PROCEDURE,
            category="手术", level="三级手术"
        )

        # ========== 2. 抽象概念节点 (CONCEPT) ==========

        # 手术动作
        self.add_medical_node(
            "切开", NodeLabel.CONCEPT,
            category="手术动作", description="使用器械切开组织"
        )
        self.add_medical_node(
            "止血", NodeLabel.CONCEPT,
            category="手术动作", description="控制出血"
        )
        self.add_medical_node(
            "缝合", NodeLabel.CONCEPT,
            category="手术动作", description="缝合切口或组织"
        )
        self.add_medical_node(
            "分离", NodeLabel.CONCEPT,
            category="手术动作", description="分离组织层次"
        )
        self.add_medical_node(
            "暴露", NodeLabel.CONCEPT,
            category="手术动作", description="暴露手术视野"
        )

        # 麻醉概念
        self.add_medical_node(
            "全身麻醉", NodeLabel.CONCEPT,
            category="麻醉方式", description="全麻"
        )
        self.add_medical_node(
            "局部麻醉", NodeLabel.CONCEPT,
            category="麻醉方式", description="局麻"
        )

        # ========== 3. 器械/耗材节点 (MATERIAL) ==========

        self.add_medical_node(
            "高频电刀", NodeLabel.MATERIAL,
            category="手术器械", subcategory="电凝切割"
        )
        self.add_medical_node(
            "超声刀", NodeLabel.MATERIAL,
            category="手术器械", subcategory="超声切割"
        )
        self.add_medical_node(
            "超声刀头", NodeLabel.MATERIAL,
            category="耗材", subcategory="超声刀配件"
        )
        self.add_medical_node(
            "止血纱布", NodeLabel.MATERIAL,
            category="耗材", subcategory="止血材料"
        )
        self.add_medical_node(
            "可吸收缝线", NodeLabel.MATERIAL,
            category="耗材", subcategory="缝合材料"
        )
        self.add_medical_node(
            "丝线", NodeLabel.MATERIAL,
            category="耗材", subcategory="缝合材料"
        )
        self.add_medical_node(
            "引流管", NodeLabel.MATERIAL,
            category="耗材", subcategory="引流材料"
        )
        self.add_medical_node(
            "负压引流球", NodeLabel.MATERIAL,
            category="耗材", subcategory="引流材料"
        )

        # J66252特异性器械/耗材节点
        self.add_medical_node(
            "超声高频外科集成系统超声刀头", NodeLabel.MATERIAL,
            category="手术器械", subcategory="超声切割"
        )
        self.add_medical_node(
            "超声高频外科集成系统辅助技术", NodeLabel.MATERIAL,
            category="手术服务", subcategory="超声技术服务"
        )
        self.add_medical_node(
            "Quill可吸收自封缝合线", NodeLabel.MATERIAL,
            category="耗材", subcategory="缝合材料"
        )
        self.add_medical_node(
            "自粘性外科敷料", NodeLabel.MATERIAL,
            category="耗材", subcategory="敷料材料"
        )

        # ========== 4. 药物节点 (DRUG) ==========

        self.add_medical_node(
            "丙泊酚", NodeLabel.DRUG,
            category="麻醉药", indication="全麻诱导和维持"
        )
        self.add_medical_node(
            "血凝酶", NodeLabel.DRUG,
            category="止血药", indication="局部止血"
        )
        self.add_medical_node(
            "利多卡因", NodeLabel.DRUG,
            category="麻醉药", indication="局部麻醉"
        )
        self.add_medical_node(
            "肾上腺素", NodeLabel.DRUG,
            category="止血药", indication="收缩血管止血"
        )

        # ========== 5. 检查节点 (EXAM) ==========

        self.add_medical_node(
            "B超", NodeLabel.EXAM,
            category="影像检查", full_name="超声检查"
        )
        self.add_medical_node(
            "彩色多普勒超声", NodeLabel.EXAM,
            category="影像检查", full_name="彩超"
        )
        self.add_medical_node(
            "病理检查", NodeLabel.EXAM,
            category="病理检验", full_name="组织病理学检查"
        )
        self.add_medical_node(
            "冰冻切片", NodeLabel.EXAM,
            category="病理检验", full_name="术中快速冰冻病理"
        )

        # J66252特异性检查节点
        self.add_medical_node(
            "神经监测", NodeLabel.EXAM,
            category="术中监测", full_name="神经电生理监测"
        )
        self.add_medical_node(
            "肌电图监测", NodeLabel.EXAM,
            category="术中监测", full_name="肌电图监测"
        )

        # ========== 6. 解剖部位节点 (ANATOMY) ==========

        self.add_medical_node(
            "甲状腺", NodeLabel.ANATOMY,
            category="内分泌器官"
        )
        self.add_medical_node(
            "甲状腺左叶", NodeLabel.ANATOMY,
            category="内分泌器官"
        )
        self.add_medical_node(
            "甲状腺右叶", NodeLabel.ANATOMY,
            category="内分泌器官"
        )
        self.add_medical_node(
            "甲状腺峡部", NodeLabel.ANATOMY,
            category="内分泌器官"
        )

        logger.info(f"节点创建完成: {self.stats['node_count']} 个节点")

        # ========== 关系构建 ==========

        # --- 同义词关系 (IS_SYNONYM) ---

        self.add_relation("B超", "彩色多普勒超声", RelType.IS_SYNONYM, bidirectional=True)
        self.add_relation("超声刀", "超声刀头", RelType.IS_SYNONYM, bidirectional=True)

        # J66252特异性同义词映射
        self.add_relation("超声刀", "超声高频外科集成系统超声刀头", RelType.IS_SYNONYM, bidirectional=True)
        self.add_relation("超声刀", "超声高频外科集成系统辅助技术", RelType.IS_SYNONYM, bidirectional=True)
        self.add_relation("神经监测", "肌电图监测", RelType.IS_SYNONYM, bidirectional=True)

        # --- 手术强依赖关系 (REQUIRES) ---

        # 甲状腺手术必需麻醉
        self.add_relation("甲状腺癌根治术", "全身麻醉", RelType.REQUIRES, weight=1.0)
        self.add_relation("甲状腺癌扩大根治术", "全身麻醉", RelType.REQUIRES, weight=1.0)
        self.add_relation("甲状腺全切除术", "全身麻醉", RelType.REQUIRES, weight=1.0)

        # 全身麻醉需要丙泊酚
        self.add_relation("全身麻醉", "丙泊酚", RelType.REQUIRES, weight=0.9)

        # 手术必需病理检查
        self.add_relation("甲状腺癌根治术", "病理检查", RelType.REQUIRES, weight=1.0)
        self.add_relation("甲状腺癌根治术", "冰冻切片", RelType.REQUIRES, weight=0.8)

        # --- 常用工具关系 (USUALLY_USES) ---

        # 手术动作 -> 器械/耗材
        self.add_relation("切开", "高频电刀", RelType.USUALLY_USES, weight=0.8)
        self.add_relation("切开", "超声刀", RelType.USUALLY_USES, weight=0.7)
        self.add_relation("止血", "高频电刀", RelType.USUALLY_USES, weight=0.7)
        self.add_relation("止血", "止血纱布", RelType.USUALLY_USES, weight=0.9)
        self.add_relation("止血", "血凝酶", RelType.USUALLY_USES, weight=0.6)
        self.add_relation("止血", "肾上腺素", RelType.USUALLY_USES, weight=0.5)
        self.add_relation("缝合", "可吸收缝线", RelType.USUALLY_USES, weight=0.9)
        self.add_relation("缝合", "丝线", RelType.USUALLY_USES, weight=0.7)
        self.add_relation("分离", "超声刀", RelType.USUALLY_USES, weight=0.8)

        # J66252特异性动作→实物映射 (关键修复)
        self.add_relation("缝合", "Quill可吸收自封缝合线", RelType.USUALLY_USES, weight=0.95)
        self.add_relation("缝合", "自粘性外科敷料", RelType.USUALLY_USES, weight=0.85)

        # 手术 -> 器械/耗材
        self.add_relation("甲状腺癌根治术", "超声刀头", RelType.USUALLY_USES, weight=0.9)
        self.add_relation("甲状腺癌根治术", "高频电刀", RelType.USUALLY_USES, weight=0.8)
        self.add_relation("甲状腺癌根治术", "引流管", RelType.USUALLY_USES, weight=0.9)
        self.add_relation("甲状腺癌根治术", "负压引流球", RelType.USUALLY_USES, weight=0.8)
        self.add_relation("甲状腺癌根治术", "可吸收缝线", RelType.USUALLY_USES, weight=0.9)

        # --- 上下位关系 (IS_A) ---

        self.add_relation("甲状腺癌扩大根治术", "甲状腺癌根治术", RelType.IS_A)
        self.add_relation("甲状腺部分切除术", "甲状腺全切除术", RelType.IS_A)

        # --- 部分-整体关系 (PART_OF) ---

        self.add_relation("甲状腺左叶", "甲状腺", RelType.PART_OF)
        self.add_relation("甲状腺右叶", "甲状腺", RelType.PART_OF)
        self.add_relation("甲状腺峡部", "甲状腺", RelType.PART_OF)

        # --- 检查关系 (EXAMINES) ---

        self.add_relation("B超", "甲状腺", RelType.EXAMINES)
        self.add_relation("彩色多普勒超声", "甲状腺", RelType.EXAMINES)

        logger.info(f"关系创建完成: {self.stats['edge_count']} 条边")
        logger.info(f"种子数据初始化完成! 节点: {self.stats['node_count']}, 边: {self.stats['edge_count']}")

        # 打印统计信息
        self._print_stats()

    def _print_stats(self):
        """打印图谱统计信息"""
        logger.info("=" * 60)
        logger.info("医学知识图谱统计信息:")
        logger.info(f"  总节点数: {self.stats['node_count']}")
        logger.info(f"  总边数: {self.stats['edge_count']}")
        logger.info("")
        logger.info("  节点分布:")
        for label, count in self.stats["label_distribution"].items():
            logger.info(f"    - {label}: {count} 个")
        logger.info("")
        logger.info("  关系分布:")
        for rel, count in self.stats["relation_distribution"].items():
            logger.info(f"    - {rel}: {count} 条")
        logger.info("=" * 60)

    # --------------------------------------------------------
    # 工具方法
    # --------------------------------------------------------

    def export_to_cypher(self, output_file: str):
        """
        导出为Cypher语句 (用于未来迁移到Neo4j)

        Args:
            output_file: 输出文件路径
        """
        lines = ["// JynHepta 医学知识图谱 - Neo4j Cypher导出", ""]

        # 导出节点
        lines.append("// ========== 节点创建 ==========")
        for name, data in self._node_index.items():
            label = data["label"].value
            props = {k: v for k, v in data.items() if k not in ["label", "name"]}
            props_str = ", ".join([f"{k}: '{v}'" for k, v in props.items()])
            if props_str:
                cypher = f"CREATE (n:{label} {{name: '{name}', {props_str}}})"
            else:
                cypher = f"CREATE (n:{label} {{name: '{name}'}})"
            lines.append(cypher)

        lines.append("")
        lines.append("// ========== 关系创建 ==========")

        # 导出关系
        for (source, target, rel_type_str), edge_data in self._edge_index.items():
            props = {k: v for k, v in edge_data.items() if k != "rel_type"}
            props_str = ", ".join([f"{k}: {v}" for k, v in props.items()])
            if props_str:
                cypher = f"MATCH (a {{name: '{source}'}}), (b {{name: '{target}'}}) CREATE (a)-[r:{rel_type_str} {{{props_str}}}]->(b)"
            else:
                cypher = f"MATCH (a {{name: '{source}'}}), (b {{name: '{target}'}}) CREATE (a)-[r:{rel_type_str}]->(b)"
            lines.append(cypher)

        # 写入文件
        with open(output_file, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))

        logger.info(f"Cypher导出完成: {output_file}")

    def visualize_subgraph(
        self,
        center_node: str,
        max_hops: int = 2,
        output_file: Optional[str] = None
    ):
        """
        可视化子图 (用于调试)

        Args:
            center_node: 中心节点
            max_hops: 最大跳数
            output_file: 输出文件路径 (None则不保存)
        """
        try:
            import matplotlib.pyplot as plt
        except ImportError:
            logger.warning("matplotlib未安装，跳过可视化")
            return

        # 提取子图
        if center_node not in self.graph:
            logger.warning(f"节点不存在: {center_node}")
            return

        # BFS获取子图节点
        subgraph_nodes = {center_node}
        queue = [(center_node, 0)]
        while queue:
            node, dist = queue.pop(0)
            if dist >= max_hops:
                continue
            for neighbor in self.graph.successors(node):
                if neighbor not in subgraph_nodes:
                    subgraph_nodes.add(neighbor)
                    queue.append((neighbor, dist + 1))
            for predecessor in self.graph.predecessors(node):
                if predecessor not in subgraph_nodes:
                    subgraph_nodes.add(predecessor)
                    queue.append((predecessor, dist + 1))

        subgraph = self.graph.subgraph(subgraph_nodes)

        # 绘图
        plt.figure(figsize=(12, 8))
        pos = nx.spring_layout(subgraph, k=2, iterations=50)

        # 节点颜色映射
        color_map = {
            NodeLabel.CONCEPT: "#FF6B6B",
            NodeLabel.PROCEDURE: "#4ECDC4",
            NodeLabel.MATERIAL: "#FFE66D",
            NodeLabel.DRUG: "#95E1D3",
            NodeLabel.EXAM: "#C7CEEA",
            NodeLabel.ANATOMY: "#FFDAB9",
        }

        node_colors = [color_map.get(self._node_index[node]["label"], "#CCCCCC")
                      for node in subgraph.nodes()]

        nx.draw_networkx_nodes(subgraph, pos, node_color=node_colors,
                              node_size=3000, alpha=0.9)
        nx.draw_networkx_labels(subgraph, pos, font_size=8, font_family="sans-serif")

        # 边标签
        edge_labels = {}
        for u, v in subgraph.edges():
            edge_data = self.graph[u][v]
            edge_labels[(u, v)] = edge_data.get("rel_type", "")

        nx.draw_networkx_edges(subgraph, pos, alpha=0.5, arrows=True,
                              arrowsize=20, arrowstyle='->')
        nx.draw_networkx_edge_labels(subgraph, pos, edge_labels, font_size=6)

        plt.title(f"子图可视化: {center_node} ({max_hops}-hop)")
        plt.axis("off")
        plt.tight_layout()

        if output_file:
            plt.savefig(output_file, dpi=150, bbox_inches="tight")
            logger.info(f"子图保存至: {output_file}")
        else:
            plt.show()


# ============================================================
# 测试代码
# ============================================================

if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    # 初始化图谱
    graph = MedicalGraphManager(auto_initialize=True)

    # 测试查询1: "止血" 相关的材料和药物
    print("\n" + "=" * 60)
    print("测试1: 查询 '止血' 相关的材料和药物")
    print("=" * 60)
    results = graph.get_related_concepts(
        "止血",
        relation_types=[RelType.USUALLY_USES],
        target_labels=[NodeLabel.MATERIAL, NodeLabel.DRUG],
        max_hops=1
    )
    for r in results:
        print(f"  - {r['name']} [{r['label'].value}] (距离: {r['distance']}, 路径: {' -> '.join(r['path'])})")

    # 测试查询2: "甲状腺癌根治术" 需要的所有资源
    print("\n" + "=" * 60)
    print("测试2: 查询 '甲状腺癌根治术' 需要的所有资源")
    print("=" * 60)
    results = graph.get_related_concepts(
        "甲状腺癌根治术",
        relation_types=[RelType.REQUIRES, RelType.USUALLY_USES],
        max_hops=2
    )
    for r in results:
        print(f"  - {r['name']} [{r['label'].value}] (关系: {r['rel_type']}, 距离: {r['distance']})")

    # 测试查询3: "切开" 可能用到的器械
    print("\n" + "=" * 60)
    print("测试3: 查询 '切开' 可能用到的器械")
    print("=" * 60)
    results = graph.get_related_concepts(
        "切开",
        relation_types=[RelType.USUALLY_USES],
        target_labels=[NodeLabel.MATERIAL],
        max_hops=1
    )
    for r in results:
        print(f"  - {r['name']} [{r['label'].value}] (路径: {' -> '.join(r['path'])})")

    # 导出Cypher
    print("\n" + "=" * 60)
    print("导出Neo4j Cypher语句...")
    print("=" * 60)
    graph.export_to_cypher("/home/oala/ProjectShi_RAG/JynHepta/backend/jynhepta/core/knowledge_graph.cypher")
    print("✅ 导出完成!")
