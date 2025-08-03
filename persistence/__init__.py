# Fichier: persistence/__init__.py
# CODE COMPLET ET CORRIGÉ

"""
Persistence module for database operations and data management.
"""

from .database import DatabaseManager, get_db_session
from .models import (
    Base,
    Project,
    Agent,
    Task,
    Context,
    Memory,
    Snapshot,
    Performance,
    AgentInteraction
)
# --- SECTION À SUPPRIMER OU COMMENTER ---
# from .repositories import (
#     BaseRepository,
#     ProjectRepository,
#     AgentRepository,
#     TaskRepository,
#     ContextRepository,
#     MemoryRepository,
#     SnapshotRepository,
#     PerformanceRepository
# )

__all__ = [
    'DatabaseManager',
    'get_database_session',
    'Base',
    'Project',
    'Agent',
    'Task',
    'Context',
    'Memory',
    'Snapshot',
    'Performance',
    'AgentInteraction',
    # --- SUPPRIMER LES REPOSITORIES DE __all__ ÉGALEMENT ---
    # 'BaseRepository',
    # 'ProjectRepository',
    # 'AgentRepository',
    # 'TaskRepository',
    # 'ContextRepository',
    # 'MemoryRepository',
    # 'SnapshotRepository',
    # 'PerformanceRepository'
]