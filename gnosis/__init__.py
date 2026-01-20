#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Gnosis 知识图谱引擎 - v4.0 Graph-Native Architecture

模块说明:
- knowledge_graph.py: 核心图谱管理器 (Neo4j-Ready)
- 未来扩展: 图谱构建器、推理引擎等

作者: Claude Code
版本: v4.0
日期: 2025-12-15
"""

from .knowledge_graph import (
    MedicalGraphManager,
    NodeLabel,
    RelType
)

__version__ = "4.0.0"
__all__ = [
    "MedicalGraphManager",
    "NodeLabel",
    "RelType"
]
