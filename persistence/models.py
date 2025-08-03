"""
SQLAlchemy models for the multi-agent system.
"""

import json
from datetime import datetime
from typing import Dict, Any, List, Optional
import enum

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, Float,
    ForeignKey, JSON, Index, UniqueConstraint, Enum as SQLAlchemyEnum
)
from sqlalchemy.orm import declarative_base, relationship, Mapped, mapped_column
from sqlalchemy.sql import func

Base = declarative_base()

class ProjectStatus(enum.Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    ARCHIVED = "archived"
    CREATED = "created"

class AgentStatus(enum.Enum):
    IDLE = "idle"
    WORKING = "working"
    ERROR = "error"
    OFFLINE = "offline"

class TaskStatus(enum.Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class TaskPriority(enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Project(Base):
    """Project model with all required fields."""
    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    project_type: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    status: Mapped[ProjectStatus] = mapped_column(SQLAlchemyEnum(ProjectStatus), default=ProjectStatus.CREATED, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), onupdate=func.now())
    tech_stack: Mapped[List[str]] = mapped_column(JSON, default=list)
    requirements: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    user_inputs: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    current_phase: Mapped[Optional[str]] = mapped_column(String(100), default="initialization")
    completion_percentage: Mapped[float] = mapped_column(Float, default=0.0)
    agents_involved: Mapped[List[str]] = mapped_column(JSON, default=list)
    file_structure: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    dependencies: Mapped[List[str]] = mapped_column(JSON, default=list)
    
    # --- CORRECTION FINALE : Utiliser 'project_metadata' ---
    project_metadata: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)
    settings: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict)

    agents: Mapped[List["Agent"]] = relationship("Agent", back_populates="project", cascade="all, delete-orphan")
    tasks: Mapped[List["Task"]] = relationship("Task", back_populates="project", cascade="all, delete-orphan")
    contexts: Mapped[List["Context"]] = relationship("Context", back_populates="project", cascade="all, delete-orphan")
    snapshots: Mapped[List["Snapshot"]] = relationship("Snapshot", back_populates="project", cascade="all, delete-orphan")

    __table_args__ = (Index('idx_project_status_created', 'status', 'created_at'),)

    def to_dict(self) -> Dict[str, Any]:
        """Convertit l'objet Project SQLAlchemy en dictionnaire sérialisable."""
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'project_type': self.project_type,
            'status': self.status.value if self.status else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'tech_stack': self.tech_stack,
            'requirements': self.requirements,
            'user_inputs': self.user_inputs,
            'current_phase': self.current_phase,
            'completion_percentage': self.completion_percentage,
            'agents_involved': self.agents_involved,
            'file_structure': self.file_structure,
            'dependencies': self.dependencies,
            # --- CORRECTION FINALE : Utiliser la bonne clé ici ---
            'project_metadata': self.project_metadata,
            'settings': self.settings
        }


class Agent(Base):
    __tablename__ = "agents"
    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False, index=True)
    agent_type = Column(String(100), nullable=False, index=True)
    description = Column(Text)
    status = Column(SQLAlchemyEnum(AgentStatus), default=AgentStatus.IDLE, index=True)
    config = Column(JSON, default=dict)
    capabilities = Column(JSON, default=list)
    tools = Column(JSON, default=list)
    tasks_completed = Column(Integer, default=0)
    success_rate = Column(Float, default=0.0)
    average_response_time = Column(Float, default=0.0)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    last_active = Column(DateTime)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    project = relationship("Project", back_populates="agents")
    tasks = relationship("Task", back_populates="agent")
    memories = relationship("Memory", back_populates="agent", cascade="all, delete-orphan")
    interactions = relationship("AgentInteraction", foreign_keys="AgentInteraction.agent_id", back_populates="agent")
    performance_records = relationship("Performance", back_populates="agent", cascade="all, delete-orphan")
    __table_args__ = (
        Index('idx_agent_project_type', 'project_id', 'agent_type'),
        Index('idx_agent_status_active', 'status', 'last_active'),
    )

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'agent_type': self.agent_type,
            'description': self.description,
            'status': self.status.value if self.status else None,
            'config': self.config,
            'capabilities': self.capabilities,
            'tools': self.tools,
            'tasks_completed': self.tasks_completed,
            'success_rate': self.success_rate,
            'average_response_time': self.average_response_time,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'last_active': self.last_active.isoformat() if self.last_active else None,
            'project_id': self.project_id
        }

class Task(Base):
    """Task model."""
    __tablename__ = "tasks"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    description = Column(Text)
    status = Column(SQLAlchemyEnum(TaskStatus), default=TaskStatus.PENDING, index=True)
    priority = Column(SQLAlchemyEnum(TaskPriority), default=TaskPriority.MEDIUM, index=True)
    task_type = Column(String(100), index=True)
    input_data = Column(JSON, default=dict)
    output_data = Column(JSON, default=dict)
    error_message = Column(Text)
    progress = Column(Float, default=0.0)
    estimated_duration = Column(Integer)
    actual_duration = Column(Integer)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), index=True)
    parent_task_id = Column(Integer, ForeignKey("tasks.id"), index=True)
    
    project = relationship("Project", back_populates="tasks")
    agent = relationship("Agent", back_populates="tasks")
    parent_task = relationship("Task", remote_side=[id], back_populates="subtasks")
    subtasks = relationship("Task", back_populates="parent_task", cascade="all, delete-orphan")

    __table_args__ = (
        Index('idx_task_project_status', 'project_id', 'status'),
        Index('idx_task_agent_status', 'agent_id', 'status'),
        Index('idx_task_priority_created', 'priority', 'created_at'),
    )
    
    # --- DÉBUT DE LA CORRECTION CRITIQUE ---
    # La méthode to_dict originale était un copier-coller de celle de Project.
    # Voici la version correcte qui reflète les attributs de la classe Task.
    def to_dict(self) -> Dict[str, Any]:
        """Convertit l'objet Task en dictionnaire sérialisable."""
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'status': self.status.value if self.status else None,
            'priority': self.priority.value if self.priority else None,
            'task_type': self.task_type,
            'input_data': self.input_data,
            'output_data': self.output_data,
            'error_message': self.error_message,
            'progress': self.progress,
            'estimated_duration': self.estimated_duration,
            'actual_duration': self.actual_duration,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'project_id': self.project_id,
            'agent_id': self.agent_id,
            'parent_task_id': self.parent_task_id
        }
    # --- FIN DE LA CORRECTION CRITIQUE ---

# ... (Le reste du fichier : Context, Memory, Snapshot, etc. peut rester tel quel car il semblait correct) ...

class Context(Base):
    """Context model for storing project and file context."""
    __tablename__ = "contexts"
    
    id = Column(String, primary_key=True, index=True)
    context_type = Column(String(50), nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    data = Column(JSON, default=dict)
    project_metadata = Column(JSON, default=dict)
    file_path = Column(String(500), index=True)
    file_hash = Column(String(64))
    file_size = Column(Integer)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    
    project = relationship("Project", back_populates="contexts")
    
    __table_args__ = (
        Index('idx_context_project_type', 'project_id', 'context_type'),
        Index('idx_context_file_path', 'file_path'),
        UniqueConstraint('project_id', 'context_type', 'name', name='uq_context_project_type_name'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'context_type': self.context_type,
            'name': self.name,
            'data': self.data,
            'project_metadata': self.project_metadata,
            'file_path': self.file_path,
            'file_hash': self.file_hash,
            'file_size': self.file_size,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'project_id': self.project_id
        }

class Memory(Base):
    """Memory model for agent memory system."""
    __tablename__ = "memories"
    
    id = Column(Integer, primary_key=True, index=True)
    memory_type = Column(String(50), nullable=False, index=True)
    content = Column(Text, nullable=False)
    importance = Column(Float, default=0.5)
    access_count = Column(Integer, default=0)
    last_accessed = Column(DateTime)
    context_data = Column(JSON, default=dict)
    tags = Column(JSON, default=list)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False, index=True)
    
    agent = relationship("Agent", back_populates="memories")
    
    __table_args__ = (
        Index('idx_memory_agent_type', 'agent_id', 'memory_type'),
        Index('idx_memory_importance', 'importance'),
        Index('idx_memory_accessed', 'last_accessed'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'memory_type': self.memory_type,
            'content': self.content,
            'importance': self.importance,
            'access_count': self.access_count,
            'last_accessed': self.last_accessed.isoformat() if self.last_accessed else None,
            'context_data': self.context_data,
            'tags': self.tags,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'agent_id': self.agent_id
        }

class Snapshot(Base):
    """Snapshot model for project state snapshots."""
    __tablename__ = "snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text)
    snapshot_data = Column(JSON, nullable=False)
    file_checksums = Column(JSON, default=dict)
    size_bytes = Column(Integer)
    file_count = Column(Integer)
    created_at = Column(DateTime, default=func.now())
    project_id = Column(String, ForeignKey("projects.id"), nullable=False, index=True)
    
    project = relationship("Project", back_populates="snapshots")
    
    __table_args__ = (
        Index('idx_snapshot_project_created', 'project_id', 'created_at'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'snapshot_data': self.snapshot_data,
            'file_checksums': self.file_checksums,
            'size_bytes': self.size_bytes,
            'file_count': self.file_count,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'project_id': self.project_id
        }

class Performance(Base):
    """Performance tracking model."""
    __tablename__ = "performance"
    
    id = Column(Integer, primary_key=True, index=True)
    metric_name = Column(String(100), nullable=False, index=True)
    metric_value = Column(Float, nullable=False)
    context = Column(JSON, default=dict)
    tags = Column(JSON, default=list)
    recorded_at = Column(DateTime, default=func.now(), index=True)
    agent_id = Column(Integer, ForeignKey("agents.id"), index=True)
    
    agent = relationship("Agent", back_populates="performance_records")
    
    __table_args__ = (
        Index('idx_performance_agent_metric', 'agent_id', 'metric_name'),
        Index('idx_performance_metric_time', 'metric_name', 'recorded_at'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'metric_name': self.metric_name,
            'metric_value': self.metric_value,
            'context': self.context,
            'tags': self.tags,
            'recorded_at': self.recorded_at.isoformat() if self.recorded_at else None,
            'agent_id': self.agent_id
        }

class AgentInteraction(Base):
    """Agent interaction tracking model."""
    __tablename__ = "agent_interactions"
    
    id = Column(Integer, primary_key=True, index=True)
    interaction_type = Column(String(50), nullable=False, index=True)
    input_data = Column(JSON, default=dict)
    output_data = Column(JSON, default=dict)
    project_metadata = Column(JSON, default=dict)
    duration_ms = Column(Integer)
    success = Column(Boolean, default=True, index=True)
    error_message = Column(Text)
    started_at = Column(DateTime, default=func.now())
    completed_at = Column(DateTime)
    agent_id = Column(Integer, ForeignKey("agents.id"), nullable=False, index=True)
    target_agent_id = Column(Integer, ForeignKey("agents.id"), index=True)
    
    agent = relationship("Agent", foreign_keys=[agent_id], back_populates="interactions")
    target_agent = relationship("Agent", foreign_keys=[target_agent_id])
    
    __table_args__ = (
        Index('idx_interaction_agent_type', 'agent_id', 'interaction_type'),
        Index('idx_interaction_success_time', 'success', 'started_at'),
    )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'interaction_type': self.interaction_type,
            'input_data': self.input_data,
            'output_data': self.output_data,
            'project_metadata': self.project_metadata,
            'duration_ms': self.duration_ms,
            'success': self.success,
            'error_message': self.error_message,
            'started_at': self.started_at.isoformat() if self.started_at else None,
            'completed_at': self.completed_at.isoformat() if self.completed_at else None,
            'agent_id': self.agent_id,
            'target_agent_id': self.target_agent_id
        }