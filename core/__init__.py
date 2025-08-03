"""
Module core - Composants principaux du système
"""
from core.project_manager import ProjectManager
from core.context_manager import ContextManager
from core.memory_system import MemorySystem
from core.diff_engine import DiffEngine
from core.cache_manager import CacheManager

__all__ = [
    'ProjectManager',
    'ContextManager', 
    'MemorySystem',
    'DiffEngine',
    'CacheManager'
]
