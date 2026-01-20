"""
JynHepta - 工业级临床事件驱动分析系统
基于 RAG v6.3 重构

从"步骤驱动"到"事件驱动"的架构升级
"""

__version__ = "1.0.0"
__author__ = "Project Shi Team"
__based_on__ = "RAG v6.3"

from .jynhepta_assembler import JynHeptaAssembler

__all__ = ["JynHeptaAssembler"]
