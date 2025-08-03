"""
Module de gestion du contexte pour le système multi-agents.

Ce module fournit les outils pour gérer le contexte des projets,
fichiers, dépendances et construire des prompts dynamiques.
"""

from .project_context import ProjectContextManager
from .file_context import FileContextManager
from .dependency_tracker import DependencyTracker
from .snapshot_manager import SnapshotManager
from .prompt_builder import PromptBuilder

__all__ = [
    'ProjectContextManager',
    'FileContextManager', 
    'DependencyTracker',
    'SnapshotManager',
    'PromptBuilder'
]

# Version du module
__version__ = '1.0.0'
